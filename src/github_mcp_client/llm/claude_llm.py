import anthropic
from typing import List, AsyncIterator
from .base import BaseLLM, LLMMessage, LLMResponse
from ..config import get_settings
from loguru import logger


class ClaudeLLM(BaseLLM):
    """Anthropic Claude LLM 구현"""
    
    def __init__(self):
        settings = get_settings()
        
        # Anthropic 클라이언트 초기화
        self.client = anthropic.AsyncAnthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            timeout=settings.LLM_TIMEOUT
        )
        
        self.model = settings.CLAUDE_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        
        logger.info(f"Claude LLM 초기화: {self.model}")
    
    async def generate(self, messages: List[LLMMessage], **kwargs) -> LLMResponse:
        """Claude API를 사용한 텍스트 생성"""
        try:
            # Claude 형식으로 메시지 변환 (시스템 메시지 분리)
            system_message = ""
            claude_messages = []
            
            for msg in messages:
                if msg.role == "system":
                    system_message = msg.content
                else:
                    claude_messages.append({"role": msg.role, "content": msg.content})
            
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                temperature=kwargs.get("temperature", self.temperature),
                system=system_message if system_message else None,
                messages=claude_messages
            )
            
            return LLMResponse(
                content=response.content[0].text,
                usage={"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens},
                model=response.model
            )
            
        except Exception as e:
            logger.error(f"Claude API 호출 실패: {e}")
            raise
    
    async def generate_stream(self, messages: List[LLMMessage], **kwargs) -> AsyncIterator[str]:
        """스트리밍 텍스트 생성"""
        system_message = ""
        claude_messages = []
        
        for msg in messages:
            if msg.role == "system":
                system_message = msg.content
            else:
                claude_messages.append({"role": msg.role, "content": msg.content})
        
        async with self.client.messages.stream(
            model=self.model,
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            temperature=kwargs.get("temperature", self.temperature),
            system=system_message if system_message else None,
            messages=claude_messages
        ) as stream:
            async for text in stream.text_stream:
                yield text
    
    @property
    def name(self) -> str:
        return f"Claude-{self.model}"
