from langgraph import StateGraph, END
from typing import Literal, List, Dict, Any
import json
import re
from loguru import logger

from .state import AgentState
from ..llm.factory import get_llm
from ..llm.base import LLMMessage
from ..mcp_client import get_mcp_client
from ..exceptions import AgentError


class GitHubReActAgent:
    """GitHub 작업을 위한 ReAct (Reasoning + Acting) 에이전트"""
    
    def __init__(self):
        self.llm = get_llm()
        self.graph = self._build_graph()
        logger.info(f"ReAct Agent 초기화: {self.llm.name}")
    
    def _build_graph(self) -> StateGraph:
        """ReAct 패턴 기반 워크플로우 구성"""
        workflow = StateGraph(AgentState)
        
        # 노드 정의
        workflow.add_node("initialize", self._initialize)
        workflow.add_node("think", self._think)
        workflow.add_node("act", self._act)
        workflow.add_node("observe", self._observe)
        workflow.add_node("finish", self._finish)
        
        # 워크플로우 연결
        workflow.set_entry_point("initialize")
        workflow.add_edge("initialize", "think")
        
        # 조건부 분기
        workflow.add_conditional_edges(
            "think",
            self._should_continue,
            {
                "continue": "act",
                "finish": "finish"
            }
        )
        
        workflow.add_edge("act", "observe")
        workflow.add_edge("observe", "think")  # ReAct 사이클
        workflow.add_edge("finish", END)
        
        return workflow.compile()
    
    async def _initialize(self, state: AgentState) -> AgentState:
        """초기화: MCP 도구 목록 조회 및 시스템 프롬프트 설정"""
        try:
            mcp_client = await get_mcp_client()
            tools = await mcp_client.list_tools()
            
            state["available_tools"] = tools
            state["iteration"] = 0
            state["max_iterations"] = 5
            
            # 시스템 프롬프트 생성
            tools_desc = "\n".join([
                f"- {tool['name']}: {tool['description']}"
                for tool in tools
            ])
            
            system_prompt = f"""당신은 GitHub 작업을 도와주는 AI 어시스턴트입니다.
ReAct (Reasoning + Acting) 패턴을 사용하여 작업을 수행하세요.

사용 가능한 GitHub 도구들:
{tools_desc}

다음 형식을 정확히 따라주세요:

Thought: [현재 상황 분석과 다음 행동에 대한 추론]
Action: [도구명]
Action Input: {{"param1": "value1", "param2": "value2"}}

또는 작업이 완료되었다면:

Thought: [최종 분석]
Final Answer: [사용자에게 전달할 최종 답변]

중요사항:
- 각 단계마다 반드시 Thought를 먼저 작성하세요
- Action Input은 정확한 JSON 형식으로 작성하세요
- 오류 발생 시 다른 방법을 시도해보세요
- 최대 {state["max_iterations"]}번 시도 후 결과를 정리하세요"""
            
            state["messages"] = [
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=state["user_request"])
            ]
            
            logger.info(f"에이전트 초기화 완료: {len(tools)}개 도구 사용 가능")
            return state
            
        except Exception as e:
            logger.error(f"에이전트 초기화 실패: {e}")
            state["error"] = f"초기화 실패: {str(e)}"
            return state
    
    async def _think(self, state: AgentState) -> AgentState:
        """Think 단계: 현재 상황 분석 및 다음 행동 결정"""
        try:
            response = await self.llm.generate(state["messages"])
            
            # 응답 파싱
            content = response.content
            
            # Thought 추출
            thought_match = re.search(r'Thought:\s*(.*?)(?=Action:|Final Answer:|$)', 
                                    content, re.DOTALL | re.IGNORECASE)
            if thought_match:
                state["current_thought"] = thought_match.group(1).strip()
            
            # Action 추출
            action_match = re.search(r'Action:\s*(.*?)(?=\n|$)', content, re.IGNORECASE)
            action_input_match = re.search(r'Action Input:\s*(\{.*?\})', 
                                         content, re.DOTALL | re.IGNORECASE)
            
            if action_match and action_input_match:
                try:
                    action_input = json.loads(action_input_match.group(1))
                    state["current_action"] = {
                        "name": action_match.group(1).strip(),
                        "arguments": action_input
                    }
                except json.JSONDecodeError:
                    state["current_action"] = {"error": "잘못된 JSON 형식"}
            
            # Final Answer 추출
            final_answer_match = re.search(r'Final Answer:\s*(.*)', 
                                         content, re.DOTALL | re.IGNORECASE)
            if final_answer_match:
                state["final_answer"] = final_answer_match.group(1).strip()
            
            # 메시지에 LLM 응답 추가
            state["messages"].append(LLMMessage(role="assistant", content=content))
            state["iteration"] += 1
            
            return state
            
        except Exception as e:
            logger.error(f"Think 단계 실패: {e}")
            state["error"] = f"추론 실패: {str(e)}"
            return state
    
    def _should_continue(self, state: AgentState) -> Literal["continue", "finish"]:
        """계속 진행할지 종료할지 결정"""
        # 에러가 있거나 최대 반복 횟수에 도달하거나 Final Answer가 있으면 종료
        if (state.get("error") or 
            state.get("final_answer") or 
            state["iteration"] >= state["max_iterations"]):
            return "finish"
        
        # 현재 액션이 있으면 계속 진행
        if state.get("current_action") and not state["current_action"].get("error"):
            return "continue"
        
        return "finish"
    
    async def _act(self, state: AgentState) -> AgentState:
        """Act 단계: 결정된 행동 실행"""
        action = state.get("current_action", {})
        
        if "error" in action:
            state["current_observation"] = f"액션 오류: {action['error']}"
            return state
        
        try:
            mcp_client = await get_mcp_client()
            
            # MCP 도구 호출
            result = await mcp_client.call_tool(
                tool_name=action["name"],
                arguments=action["arguments"]
            )
            
            # 결과를 문자열로 변환 (MCP 서버 응답에 따라 조정 필요)
            if isinstance(result, dict) and "content" in result:
                # MCP 표준 응답 형식
                if isinstance(result["content"], list) and result["content"]:
                    observation = result["content"][0].get("text", str(result))
                else:
                    observation = str(result["content"])
            else:
                observation = str(result)
            
            state["current_observation"] = f"도구 실행 성공: {observation}"
            
        except Exception as e:
            error_msg = str(e)
            logger.warning(f"도구 실행 실패: {error_msg}")
            state["current_observation"] = f"도구 실행 실패: {error_msg}"
        
        return state
    
    async def _observe(self, state: AgentState) -> AgentState:
        """Observe 단계: 행동 결과 관찰 및 메시지에 추가"""
        observation_msg = f"Observation: {state['current_observation']}"
        
        state["messages"].append(LLMMessage(role="user", content=observation_msg))
        
        # 다음 사이클을 위해 현재 액션 초기화
        state["current_action"] = {}
        
        return state
    
    async def _finish(self, state: AgentState) -> AgentState:
        """마무리: 최종 답변 생성 또는 정리"""
        if not state.get("final_answer"):
            # Final Answer가 없다면 지금까지의 결과를 바탕으로 생성
            summary_prompt = f"""
지금까지의 작업 과정을 요약해서 사용자에게 최종 답변을 제공해주세요.

사용자 요청: {state["user_request"]}
수행한 반복 횟수: {state["iteration"]}

위 정보를 바탕으로 친근하고 이해하기 쉬운 최종 답변을 작성해주세요.
"""
            
            state["messages"].append(LLMMessage(role="user", content=summary_prompt))
            
            try:
                final_response = await self.llm.generate(state["messages"])
                state["final_answer"] = final_response.content
            except Exception as e:
                logger.error(f"최종 답변 생성 실패: {e}")
                state["final_answer"] = f"작업을 수행했지만 최종 답변 생성 중 오류가 발생했습니다: {str(e)}"
        
        return state
    
    async def run(self, user_request: str) -> str:
        """ReAct 에이전트 실행"""
        initial_state = AgentState(
            messages=[],
            user_request=user_request,
            available_tools=[],
            current_thought="",
            current_action={},
            current_observation="",
            iteration=0,
            max_iterations=5,
            final_answer="",
            error=""
        )
        
        try:
            result = await self.graph.ainvoke(initial_state)
            
            if result.get("error"):
                raise AgentError(result["error"])
            
            return result.get("final_answer", "작업을 완료했지만 결과를 생성할 수 없습니다.")
            
        except Exception as e:
            logger.error(f"ReAct 에이전트 실행 실패: {e}")
            raise AgentError(f"에이전트 실행 오류: {str(e)}")
