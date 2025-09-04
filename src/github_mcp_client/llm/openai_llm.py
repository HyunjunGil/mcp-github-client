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
