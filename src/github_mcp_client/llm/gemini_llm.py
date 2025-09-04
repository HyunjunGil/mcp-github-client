import google.generativeai as genai
from typing import List, AsyncIterator
from .base import BaseLLM, LLMMessage, LLMResponse
from ..config import get_settings
from loguru import logger


class GeminiLLM(BaseLLM):
    """Google Gemini LLM 구현"""
    
    def __init__(self):
        settings = get_settings()
        
        # Gemini 설정
        genai.configure(api_key=settings.GOOGLE_API_KEY)
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        
        self.model_name = settings.GEMINI_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        
        logger.info(f"Gemini LLM 초기화: {self.model_name}")
    
    async def generate(self, messages: List[LLMMessage], **kwargs) -> LLMResponse:
        """Gemini API를 사용한 텍스트 생성"""
        try:
            # Gemini 형식으로 대화 내용 구성
            prompt_parts = []
            for msg in messages:
                if msg.role == "system":
                    prompt_parts.append(f"System: {msg.content}")
                elif msg.role == "user":
                    prompt_parts.append(f"User: {msg.content}")
                elif msg.role == "assistant":
                    prompt_parts.append(f"Assistant: {msg.content}")
            
            prompt = "\n\n".join(prompt_parts)
            
            generation_config = genai.types.GenerationConfig(
                temperature=kwargs.get("temperature", self.temperature),
                max_output_tokens=kwargs.get("max_tokens", self.max_tokens),
            )
            
            response = await self.model.generate_content_async(
                prompt,
                generation_config=generation_config
            )
            
            return LLMResponse(
                content=response.text,
                usage={"prompt_tokens": response.usage_metadata.prompt_token_count, 
                      "completion_tokens": response.usage_metadata.candidates_token_count},
                model=self.model_name
            )
            
        except Exception as e:
            logger.error(f"Gemini API 호출 실패: {e}")
            raise
    
    async def generate_stream(self, messages: List[LLMMessage], **kwargs) -> AsyncIterator[str]:
        """스트리밍 텍스트 생성"""
        prompt_parts = []
        for msg in messages:
            if msg.role == "system":
                prompt_parts.append(f"System: {msg.content}")
            elif msg.role == "user":
                prompt_parts.append(f"User: {msg.content}")
            elif msg.role == "assistant":
                prompt_parts.append(f"Assistant: {msg.content}")
        
        prompt = "\n\n".join(prompt_parts)
        
        generation_config = genai.types.GenerationConfig(
            temperature=kwargs.get("temperature", self.temperature),
            max_output_tokens=kwargs.get("max_tokens", self.max_tokens),
        )
        
        response = await self.model.generate_content_async(
            prompt,
            generation_config=generation_config,
            stream=True
        )
        
        async for chunk in response:
            if chunk.text:
                yield chunk.text
    
    @property
    def name(self) -> str:
        return f"Gemini-{self.model_name}"
