from pydantic import BaseModel, Field
from typing import Optional


class ChatRequest(BaseModel):
    message: str = Field(..., description="사용자 메시지", min_length=1, max_length=2000)
    session_id: Optional[str] = Field(None, description="세션 ID (향후 사용)")


class ChatStreamRequest(ChatRequest):
    stream: bool = Field(True, description="스트리밍 여부")
