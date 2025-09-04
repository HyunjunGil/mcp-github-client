from pydantic import BaseModel, Field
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
