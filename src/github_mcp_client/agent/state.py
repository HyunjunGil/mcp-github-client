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
