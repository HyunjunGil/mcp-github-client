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
