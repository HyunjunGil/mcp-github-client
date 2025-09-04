# GitHub MCP Client 구현 계획서

## 프로젝트 개요
LangGraph와 FastAPI를 활용한 HTTP 기반 MCP Client 구현
- **목적**: 사용자 HTTP 요청을 받아 MCP Server와 통신하여 GitHub 작업을 수행하는 AI 에이전트
- **아키텍처**: 사용자 → FastAPI → LangGraph Agent → MCP Server (HTTP) → GitHub API
- **LLM**: 환경변수로 쉽게 교체 가능 (OpenAI, Claude, Gemini 등)
- **언어**: Python 3.8+

## 시스템 아키텍처

### 통신 플로우
```
사용자 HTTP 요청 (POST /chat)
    ↓ JSON Request
FastAPI Server (MCP Client)
    ↓ Python 함수 호출
LangGraph ReAct Agent (AI 추론 및 도구 선택)
    ↓ HTTP JSON-RPC 2.0
MCP Server (로컬 HTTP 서버: localhost:8080)
    ↓ GitHub API 호출
GitHub API (실제 작업 수행)
    ↓ 결과 반환
사용자에게 최종 응답 (JSON Response)
```

### 핵심 특징
- **HTTP 기반 MCP 통신**: MCP Server와 JSON-RPC over HTTP 통신
- **LLM 교체 가능**: 환경변수로 OpenAI/Claude/Gemini 등 선택
- **RESTful API**: 사용자 친화적인 HTTP API 제공
- **비동기 처리**: 모든 I/O 작업 비동기 처리

## 기술 스택
```
Python 3.8+
├── fastapi (웹 API 프레임워크)
├── uvicorn (ASGI 서버)
├── langgraph (AI 에이전트 오케스트레이션)
├── httpx (비동기 HTTP 클라이언트, MCP 통신용)
├── openai (OpenAI API - 기본값)
├── anthropic (Claude API - 선택사항)
├── google-generativeai (Gemini API - 선택사항)
├── pydantic (데이터 검증)
├── python-dotenv (환경변수 관리)
└── loguru (고급 로깅)
```

## 프로젝트 구조
```
github-mcp-client/
├── src/
│   └── github_mcp_client/
│       ├── __init__.py
│       ├── main.py              # FastAPI 애플리케이션
│       ├── mcp_client.py        # HTTP 기반 MCP Client
│       ├── llm/                 # LLM 제공자들
│       │   ├── __init__.py
│       │   ├── base.py          # 추상 LLM 인터페이스
│       │   ├── openai_llm.py    # OpenAI GPT 구현
│       │   ├── claude_llm.py    # Anthropic Claude 구현
│       │   ├── gemini_llm.py    # Google Gemini 구현
│       │   └── factory.py       # LLM 팩토리
│       ├── agent/               # LangGraph 에이전트
│       │   ├── __init__.py
│       │   ├── react_agent.py   # ReAct 패턴 에이전트
│       │   └── state.py         # 에이전트 상태 정의
│       ├── api/                 # FastAPI 라우터
│       │   ├── __init__.py
│       │   ├── chat.py          # 채팅 API
│       │   ├── tools.py         # 도구 관리 API
│       │   └── health.py        # 헬스체크 API
│       ├── models/              # Pydantic 모델
│       │   ├── __init__.py
│       │   ├── request.py       # 요청 모델
│       │   ├── response.py      # 응답 모델
│       │   └── mcp.py           # MCP 관련 모델
│       ├── config.py            # 설정 관리
│       ├── exceptions.py        # 커스텀 예외
│       └── utils.py             # 유틸리티 함수
├── .env                         # 환경변수 (Git 제외)
├── .env.example                 # 환경변수 템플릿
├── .gitignore
├── requirements.txt
├── README.md
└── docker-compose.yml           # 개발환경 (선택사항)
```

## 핵심 구현 요소

### 1. 환경변수 기반 설정 (config.py)
```python
from pydantic_settings import BaseSettings
from typing import Optional, Literal

class Settings(BaseSettings):
    # 애플리케이션 설정
    APP_NAME: str = "GitHub MCP Client"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # 서버 설정
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # MCP 서버 설정
    MCP_SERVER_URL: str = "http://localhost:8080"
    MCP_SERVER_TIMEOUT: int = 30
    
    # LLM 설정 (환경변수로 쉽게 교체 가능)
    LLM_PROVIDER: Literal["openai", "claude", "gemini"] = "openai"
    
    # OpenAI 설정
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_BASE_URL: Optional[str] = None  # Azure OpenAI 등 사용 시
    
    # Anthropic Claude 설정
    ANTHROPIC_API_KEY: Optional[str] = None
    CLAUDE_MODEL: str = "claude-3-sonnet-20240229"
    
    # Google Gemini 설정
    GOOGLE_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-pro"
    
    # LLM 공통 설정
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 2000
    LLM_TIMEOUT: int = 30
    
    # 로깅 설정
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/github_mcp_client.log"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

def get_settings() -> Settings:
    return Settings()
```

### 2. HTTP 기반 MCP Client (mcp_client.py)
```python
import httpx
import json
from typing import Dict, Any, List, Optional
from loguru import logger
from .config import get_settings
from .exceptions import MCPError, MCPTimeoutError, MCPConnectionError

class HTTPMCPClient:
    """HTTP를 통해 MCP Server와 통신하는 클라이언트"""
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.MCP_SERVER_URL.rstrip('/')
        self.timeout = self.settings.MCP_SERVER_TIMEOUT
        self.request_id = 0
        
        # HTTP 클라이언트 설정
        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            headers={
                "Content-Type": "application/json",
                "User-Agent": f"{self.settings.APP_NAME}/{self.settings.APP_VERSION}"
            }
        )
        
        logger.info(f"MCP Client 초기화: {self.base_url}")
    
    async def send_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """MCP Server에 JSON-RPC 2.0 요청 전송"""
        self.request_id += 1
        
        # JSON-RPC 2.0 요청 구성
        request_data = {
            "jsonrpc": "2.0",
            "method": method,
            "id": self.request_id
        }
        
        if params is not None:
            request_data["params"] = params
        
        try:
            logger.debug(f"MCP 요청: {method} -> {self.base_url}")
            
            # HTTP POST로 JSON-RPC 요청 전송
            response = await self.client.post(
                f"{self.base_url}/mcp",  # MCP Server의 HTTP 엔드포인트
                json=request_data
            )
            
            # HTTP 상태 코드 확인
            if response.status_code == 404:
                raise MCPConnectionError(f"MCP Server에 연결할 수 없습니다: {self.base_url}")
            
            response.raise_for_status()
            
            # JSON-RPC 응답 파싱
            response_data = response.json()
            
            # JSON-RPC 에러 확인
            if "error" in response_data:
                error = response_data["error"]
                raise MCPError(f"MCP 서버 오류 [{error.get('code', 'UNKNOWN')}]: {error.get('message', '알 수 없는 오류')}")
            
            logger.debug(f"MCP 응답 성공: {method}")
            return response_data
            
        except httpx.TimeoutException:
            raise MCPTimeoutError(f"MCP Server 응답 타임아웃 ({self.timeout}초)")
        except httpx.ConnectError:
            raise MCPConnectionError(f"MCP Server에 연결할 수 없습니다: {self.base_url}")
        except json.JSONDecodeError as e:
            raise MCPError(f"MCP Server 응답 파싱 오류: {e}")
        except Exception as e:
            logger.error(f"MCP 요청 실패: {e}")
            raise MCPError(f"MCP 통신 오류: {str(e)}")
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """사용 가능한 MCP 도구 목록 조회"""
        response = await self.send_request("tools/list")
        return response.get("result", {}).get("tools", [])
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """MCP 도구 호출"""
        params = {
            "name": tool_name,
            "arguments": arguments
        }
        
        response = await self.send_request("tools/call", params)
        return response.get("result", {})
    
    async def get_server_status(self) -> Dict[str, Any]:
        """MCP Server 상태 확인"""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"MCP Server 상태 확인 실패: {e}")
            return {"status": "unavailable", "error": str(e)}
    
    async def close(self):
        """클라이언트 종료"""
        await self.client.aclose()
        logger.info("MCP Client 종료")

# 전역 MCP 클라이언트 인스턴스
_mcp_client: Optional[HTTPMCPClient] = None

async def get_mcp_client() -> HTTPMCPClient:
    """MCP 클라이언트 싱글톤 인스턴스"""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = HTTPMCPClient()
    return _mcp_client
```

### 3. LLM 추상화 계층 (llm/base.py)
```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class LLMMessage(BaseModel):
    role: str  # "system", "user", "assistant"
    content: str

class LLMResponse(BaseModel):
    content: str
    usage: Optional[Dict[str, Any]] = None
    model: Optional[str] = None

class BaseLLM(ABC):
    """LLM 제공자를 위한 추상 베이스 클래스"""
    
    def __init__(self, **kwargs):
        self.config = kwargs
    
    @abstractmethod
    async def generate(self, messages: List[LLMMessage], **kwargs) -> LLMResponse:
        """메시지 기반 텍스트 생성"""
        pass
    
    @abstractmethod
    async def generate_stream(self, messages: List[LLMMessage], **kwargs):
        """스트리밍 텍스트 생성 (선택사항)"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """LLM 제공자 이름"""
        pass
```

### 4. OpenAI LLM 구현 (llm/openai_llm.py)
```python
import openai
from typing import List, AsyncIterator
from .base import BaseLLM, LLMMessage, LLMResponse
from ..config import get_settings
from loguru import logger

class OpenAILLM(BaseLLM):
    """OpenAI GPT LLM 구현"""
    
    def __init__(self):
        settings = get_settings()
        
        # OpenAI 클라이언트 초기화
        self.client = openai.AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,  # Azure OpenAI 등 사용 시
            timeout=settings.LLM_TIMEOUT
        )
        
        self.model = settings.OPENAI_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        
        logger.info(f"OpenAI LLM 초기화: {self.model}")
    
    async def generate(self, messages: List[LLMMessage], **kwargs) -> LLMResponse:
        """OpenAI API를 사용한 텍스트 생성"""
        try:
            # LLMMessage를 OpenAI 형식으로 변환
            openai_messages = [
                {"role": msg.role, "content": msg.content} 
                for msg in messages
            ]
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                **kwargs
            )
            
            return LLMResponse(
                content=response.choices[0].message.content,
                usage=response.usage.dict() if response.usage else None,
                model=response.model
            )
            
        except Exception as e:
            logger.error(f"OpenAI API 호출 실패: {e}")
            raise
    
    async def generate_stream(self, messages: List[LLMMessage], **kwargs) -> AsyncIterator[str]:
        """스트리밍 텍스트 생성"""
        openai_messages = [
            {"role": msg.role, "content": msg.content} 
            for msg in messages
        ]
        
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=openai_messages,
            temperature=kwargs.get("temperature", self.temperature),
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            stream=True,
            **kwargs
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    
    @property
    def name(self) -> str:
        return f"OpenAI-{self.model}"
```

### 5. LLM 팩토리 (llm/factory.py)
```python
from typing import TYPE_CHECKING
from .base import BaseLLM
from .openai_llm import OpenAILLM
from ..config import get_settings
from ..exceptions import ConfigurationError

if TYPE_CHECKING:
    # 타입 힌팅을 위한 지연 import
    from .claude_llm import ClaudeLLM
    from .gemini_llm import GeminiLLM

def create_llm() -> BaseLLM:
    """환경변수 기반으로 LLM 인스턴스 생성"""
    settings = get_settings()
    provider = settings.LLM_PROVIDER.lower()
    
    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise ConfigurationError("OPENAI_API_KEY가 설정되지 않았습니다")
        return OpenAILLM()
    
    elif provider == "claude":
        if not settings.ANTHROPIC_API_KEY:
            raise ConfigurationError("ANTHROPIC_API_KEY가 설정되지 않았습니다")
        
        from .claude_llm import ClaudeLLM
        return ClaudeLLM()
    
    elif provider == "gemini":
        if not settings.GOOGLE_API_KEY:
            raise ConfigurationError("GOOGLE_API_KEY가 설정되지 않았습니다")
        
        from .gemini_llm import GeminiLLM
        return GeminiLLM()
    
    else:
        raise ConfigurationError(f"지원하지 않는 LLM 제공자: {provider}")

# 전역 LLM 인스턴스
_llm_instance: Optional[BaseLLM] = None

def get_llm() -> BaseLLM:
    """LLM 싱글톤 인스턴스"""
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = create_llm()
    return _llm_instance
```

### 6. LangGraph ReAct Agent (agent/react_agent.py)
```python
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
```

### 7. 에이전트 상태 정의 (agent/state.py)
```python
from typing import TypedDict, List, Dict, Any, Optional
from ..llm.base import LLMMessage

class AgentState(TypedDict):
    """ReAct 에이전트의 상태 정의"""
    # 대화 관련
    messages: List[LLMMessage]
    user_request: str
    
    # MCP 도구 관련
    available_tools: List[Dict[str, Any]]
    
    # ReAct 패턴 관련
    current_thought: str
    current_action: Dict[str, Any]  # {"name": "tool_name", "arguments": {...}}
    current_observation: str
    
    # 실행 제어
    iteration: int
    max_iterations: int
    
    # 결과
    final_answer: str
    error: str
```

### 8. FastAPI 라우터 (api/chat.py)
```python
from fastapi import APIRouter, HTTPException, Depends
from loguru import logger

from ..models.request import ChatRequest, ChatStreamRequest
from ..models.response import ChatResponse, ErrorResponse
from ..agent.react_agent import GitHubReActAgent
from ..exceptions import AgentError, MCPError, MCPConnectionError
from ..mcp_client import get_mcp_client

router = APIRouter(prefix="/chat", tags=["Chat"])

# 전역 에이전트 인스턴스 (싱글톤)
_agent_instance: Optional[GitHubReActAgent] = None

def get_agent() -> GitHubReActAgent:
    """에이전트 싱글톤 인스턴스"""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = GitHubReActAgent()
    return _agent_instance

@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest, agent: GitHubReActAgent = Depends(get_agent)):
    """사용자 메시지를 처리하여 GitHub 작업 수행"""
    try:
        logger.info(f"채팅 요청 수신: {request.message[:100]}...")
        
        # ReAct 에이전트 실행
        response = await agent.run(request.message)
        
        logger.info("채팅 요청 처리 완료")
        
        return ChatResponse(
            response=response,
            status="success"
        )
        
    except MCPConnectionError as e:
        logger.error(f"MCP 서버 연결 오류: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"GitHub MCP 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인해주세요."
        )
    
    except (AgentError, MCPError) as e:
        logger.error(f"에이전트/MCP 오류: {e}")
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
    
    except Exception as e:
        logger.error(f"예상치 못한 오류: {e}")
        raise HTTPException(
            status_code=500,
            detail="내부 서버 오류가 발생했습니다."
        )

@router.post("/stream", response_class=StreamingResponse)
async def chat_stream(request: ChatStreamRequest, agent: GitHubReActAgent = Depends(get_agent)):
    """스트리밍 채팅 (향후 구현)"""
    # 스트리밍 응답 구현 (선택사항)
    raise HTTPException(status_code=501, detail="스트리밍은 아직 구현되지 않았습니다")
```

### 9. 도구 관리 API (api/tools.py)
```python
from fastapi import APIRouter, HTTPException
from typing import List
from loguru import logger

from ..models.response import ToolsResponse, MCPStatusResponse
from ..mcp_client import get_mcp_client
from ..exceptions import MCPConnectionError, MCPError

router = APIRouter(prefix="/tools", tags=["Tools"])

@router.get("/", response_model=ToolsResponse)
async def list_tools():
    """사용 가능한 MCP 도구 목록 조회"""
    try:
        mcp_client = await get_mcp_client()
        tools = await mcp_client.list_tools()
        
        return ToolsResponse(
            tools=tools,
            count=len(tools)
        )
        
    except MCPConnectionError as e:
        logger.error(f"MCP 서버 연결 오류: {e}")
        raise HTTPException(
            status_code=503,
            detail="MCP 서버에 연결할 수 없습니다"
        )
    
    except MCPError as e:
        logger.error(f"MCP 오류: {e}")
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

@router.get("/status", response_model=MCPStatusResponse)
async def get_mcp_status():
    """MCP 서버 상태 확인"""
    try:
        mcp_client = await get_mcp_client()
        status = await mcp_client.get_server_status()
        
        return MCPStatusResponse(
            server_url=mcp_client.base_url,
            status=status.get("status", "unknown"),
            **status
        )
        
    except Exception as e:
        logger.warning(f"MCP 서버 상태 확인 실패: {e}")
        return MCPStatusResponse(
            server_url="unknown",
            status="unavailable",
            error=str(e)
        )
```

### 10. 헬스체크 API (api/health.py)
```python
from fastapi import APIRouter
from ..models.response import HealthResponse
from ..config import get_settings
from ..mcp_client import get_mcp_client
from ..llm.factory import get_llm

router = APIRouter(prefix="/health", tags=["Health"])

@router.get("/", response_model=HealthResponse)
async def health_check():
    """애플리케이션 헬스체크"""
    settings = get_settings()
    
    # 각 컴포넌트 상태 확인
    components = {}
    
    # LLM 상태
    try:
        llm = get_llm()
        components["llm"] = {
            "status": "healthy",
            "provider": settings.LLM_PROVIDER,
            "model": llm.name
        }
    except Exception as e:
        components["llm"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # MCP 서버 상태
    try:
        mcp_client = await get_mcp_client()
        mcp_status = await mcp_client.get_server_status()
        components["mcp_server"] = {
            "status": "healthy" if mcp_status.get("status") == "running" else "unhealthy",
            "url": mcp_client.base_url,
            **mcp_status
        }
    except Exception as e:
        components["mcp_server"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # 전체 상태 결정
    overall_status = "healthy" if all(
        comp.get("status") == "healthy" 
        for comp in components.values()
    ) else "unhealthy"
    
    return HealthResponse(
        status=overall_status,
        version=settings.APP_VERSION,
        components=components
    )
```

### 11. 요청/응답 모델 (models/request.py, response.py)
```python
# models/request.py
from pydantic import BaseModel, Field
from typing import Optional

class ChatRequest(BaseModel):
    message: str = Field(..., description="사용자 메시지", min_length=1, max_length=2000)
    session_id: Optional[str] = Field(None, description="세션 ID (향후 사용)")

class ChatStreamRequest(ChatRequest):
    stream: bool = Field(True, description="스트리밍 여부")

# models/response.py
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ChatResponse(BaseModel):
    response: str = Field(..., description="AI 응답")
    status: str = Field(..., description="처리 상태")
    session_id: Optional[str] = Field(None, description="세션 ID")

class ToolsResponse(BaseModel):
    tools: List[Dict[str, Any]] = Field(..., description="사용 가능한 도구 목록")
    count: int = Field(..., description="도구 개수")

class MCPStatusResponse(BaseModel):
    server_url: str = Field(..., description="MCP 서버 URL")
    status: str = Field(..., description="서버 상태")
    error: Optional[str] = Field(None, description="오류 메시지")

class HealthResponse(BaseModel):
    status: str = Field(..., description="전체 상태")
    version: str = Field(..., description="애플리케이션 버전")
    components: Dict[str, Dict[str, Any]] = Field(..., description="컴포넌트 상태")

class ErrorResponse(BaseModel):
    error: str = Field(..., description="오류 메시지")
    detail: Optional[str] = Field(None, description="상세 오류 정보")
```

### 12. 커스텀 예외 (exceptions.py)
```python
class MCPClientError(Exception):
    """MCP Client 기본 예외"""
    pass

class MCPError(MCPClientError):
    """MCP 서버 관련 오류"""
    pass

class MCPConnectionError(MCPError):
    """MCP 서버 연결 오류"""
    pass

class MCPTimeoutError(MCPError):
    """MCP 서버 타임아웃 오류"""
    pass

class AgentError(MCPClientError):
    """에이전트 실행 오류"""
    pass

class ConfigurationError(MCPClientError):
    """설정 오류"""
    pass
```

### 13. FastAPI 메인 애플리케이션 (main.py)
```python
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from loguru import logger
import sys

from .config import get_settings
from .api import chat, tools, health
from .exceptions import MCPClientError
from .mcp_client import get_mcp_client

# 설정 로드
settings = get_settings()

# 로깅 설정
logger.remove()
logger.add(
    sys.stdout,
    level=settings.LOG_LEVEL,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
)

if settings.LOG_FILE:
    logger.add(
        settings.LOG_FILE,
        level=settings.LOG_LEVEL,
        rotation="10 MB",
        retention="7 days"
    )

# FastAPI 애플리케이션 생성
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="GitHub 작업을 위한 MCP Client API",
    debug=settings.DEBUG
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 제한 필요
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(chat.router)
app.include_router(tools.router)
app.include_router(health.router)

# 전역 예외 처리
@app.exception_handler(MCPClientError)
async def mcp_client_exception_handler(request: Request, exc: MCPClientError):
    logger.error(f"MCP Client 오류: {exc}")
    return JSONResponse(
        status_code=400,
        content={"error": "MCP Client 오류", "detail": str(exc)}
    )

# 시작/종료 이벤트
@app.on_event("startup")
async def startup_event():
    logger.info(f"{settings.APP_NAME} v{settings.APP_VERSION} 시작")
    logger.info(f"LLM 제공자: {settings.LLM_PROVIDER}")
    logger.info(f"MCP 서버: {settings.MCP_SERVER_URL}")
    
    # MCP 서버 연결 테스트
    try:
        mcp_client = await get_mcp_client()
        status = await mcp_client.get_server_status()
        if status.get("status") == "running":
            logger.info("MCP 서버 연결 성공")
        else:
            logger.warning(f"MCP 서버 상태 확인 필요: {status}")
    except Exception as e:
        logger.error(f"MCP 서버 연결 실패: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info(f"{settings.APP_NAME} 종료")
    
    # 리소스 정리
    try:
        mcp_client = await get_mcp_client()
        await mcp_client.close()
    except:
        pass

# 루트 엔드포인트
@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "GitHub 작업을 위한 MCP Client",
        "docs_url": "/docs"
    }

# 서버 실행 함수
def run_server():
    uvicorn.run(
        "src.github_mcp_client.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )

if __name__ == "__main__":
    run_server()
```

## 환경변수 설정 (.env.example)
```bash
# 애플리케이션 설정
APP_NAME=GitHub MCP Client
APP_VERSION=1.0.0
DEBUG=false

# 서버 설정
HOST=0.0.0.0
PORT=8000

# MCP 서버 설정 (로컬에서 실행 중인 MCP Server)
MCP_SERVER_URL=http://localhost:8080
MCP_SERVER_TIMEOUT=30

# LLM 설정 - 사용할 제공자 선택
LLM_PROVIDER=openai  # openai, claude, gemini 중 선택

# OpenAI 설정 (LLM_PROVIDER=openai일 때)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o
# OPENAI_BASE_URL=https://api.openai.com/v1  # Azure OpenAI 등 사용 시

# Anthropic Claude 설정 (LLM_PROVIDER=claude일 때)
# ANTHROPIC_API_KEY=your_anthropic_api_key_here
# CLAUDE_MODEL=claude-3-sonnet-20240229

# Google Gemini 설정 (LLM_PROVIDER=gemini일 때)
# GOOGLE_API_KEY=your_google_api_key_here
# GEMINI_MODEL=gemini-pro

# LLM 공통 설정
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=30

# 로깅 설정
LOG_LEVEL=INFO
LOG_FILE=logs/github_mcp_client.log
```

## 구현 단계별 가이드

### Phase 1: 환경 설정
1. **프로젝트 초기화**
   ```bash
   mkdir github-mcp-client
   cd github-mcp-client
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```

2. **의존성 설치**
   ```bash
   pip install fastapi uvicorn langgraph httpx openai anthropic google-generativeai pydantic python-dotenv loguru
   pip freeze > requirements.txt
   ```

3. **환경변수 설정**
   ```bash
   # .env 파일 생성 (.env.example 복사)
   cp .env.example .env
   # .env 파일에서 실제 API 키 설정
   ```

4. **프로젝트 구조 생성**
   ```bash
   mkdir -p src/github_mcp_client/{api,agent,llm,models}
   mkdir -p logs
   touch src/github_mcp_client/{__init__.py,api/__init__.py,agent/__init__.py,llm/__init__.py,models/__init__.py}
   ```

### Phase 2: 기본 설정 및 유틸리티
1. **설정 관리** (config.py)
2. **커스텀 예외** (exceptions.py) 
3. **Pydantic 모델** (models/)

### Phase 3: LLM 추상화 계층 구현
1. **기본 LLM 인터페이스** (llm/base.py)
2. **OpenAI 구현** (llm/openai_llm.py)
3. **Claude 구현** (llm/claude_llm.py) - 선택사항
4. **LLM 팩토리** (llm/factory.py)

### Phase 4: MCP 클라이언트 구현
1. **HTTP MCP 클라이언트** (mcp_client.py)
2. **연결 테스트 및 에러 처리**

### Phase 5: LangGraph 에이전트 구현
1. **에이전트 상태 정의** (agent/state.py)
2. **ReAct 에이전트** (agent/react_agent.py)
3. **워크플로우 테스트**

### Phase 6: FastAPI 구현
1. **API 라우터** (api/)
2. **메인 애플리케이션** (main.py)
3. **에러 처리 및 로깅**

### Phase 7: 테스트 및 통합
1. **로컬 테스트**
2. **MCP 서버와 연동 테스트**
3. **각종 LLM 제공자 테스트**

### Phase 8: Vue 프론트엔드 구현
1. **프로젝트 초기화 및 설정**
2. **기본 컴포넌트 구현**
3. **API 통신 구현**
4. **UI/UX 완성**
5. **테스트 및 최적화**

## 사용 방법

### 1. MCP Server 실행 (터미널 1)
```bash
cd github-mcp-server
python run_http.py
# MCP Server가 http://localhost:8080에서 실행됨
```

### 2. MCP Client 실행 (터미널 2)
```bash
cd github-mcp-client
python -m src.github_mcp_client.main
# MCP Client가 http://localhost:8000에서 실행됨
```

### 3. API 호출 예시
```bash
# 기본 채팅
curl -X POST "http://localhost:8000/chat/" \
     -H "Content-Type: application/json" \
     -d '{
       "message": "GitHub에 새로운 리포지토리를 만들어주세요. 이름은 awesome-project이고 설명은 My awesome project입니다."
     }'

# 도구 목록 확인
curl "http://localhost:8000/tools/"

# 헬스체크
curl "http://localhost:8000/health/"

# MCP 서버 상태 확인  
curl "http://localhost:8000/tools/status"
```

## 중요 구현 포인트

### 1. LLM 제공자 쉬운 교체
```bash
# OpenAI 사용
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key

# Claude 사용
LLM_PROVIDER=claude  
ANTHROPIC_API_KEY=your_key

# Gemini 사용
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_key
```

### 2. HTTP 기반 MCP 통신
```python
# JSON-RPC 2.0 over HTTP
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "create_repository",
    "arguments": {"name": "test-repo"}
  },
  "id": 1
}
```

### 3. ReAct 패턴으로 지능적 작업 수행
- Think: 상황 분석
- Act: MCP 도구 호출  
- Observe: 결과 확인
- 반복하여 복잡한 작업도 단계별 수행

### 4. 강력한 에러 처리
- MCP 서버 연결 실패
- LLM API 오류
- JSON 파싱 오류
- 사용자 친화적 에러 메시지

## 보안 고려사항
1. **API 키 보안**: 모든 민감정보를 환경변수로 관리
2. **CORS 설정**: 프로덕션에서는 허용 도메인 제한
3. **입력 검증**: Pydantic으로 모든 입력 검증
4. **로깅**: API 키 등 민감정보 로그 제외
5. **Rate Limiting**: 필요시 FastAPI middleware로 요청 제한

## 확장 가능성
- **스트리밍 응답**: 실시간 진행상황 표시
- **세션 관리**: 대화 기록 저장
- **웹 UI**: React/Vue 프론트엔드 추가
- **Docker 배포**: 컨테이너화
- **다중 MCP 서버**: 여러 MCP 서버 동시 연동
- **웹소켓**: 실시간 양방향 통신