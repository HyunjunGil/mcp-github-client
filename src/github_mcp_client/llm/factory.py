from typing import TYPE_CHECKING, Optional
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
