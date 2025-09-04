from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncIterator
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
    async def generate_stream(self, messages: List[LLMMessage], **kwargs) -> AsyncIterator[str]:
        """스트리밍 텍스트 생성 (선택사항)"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """LLM 제공자 이름"""
        pass
