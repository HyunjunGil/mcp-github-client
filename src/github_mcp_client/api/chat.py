from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from loguru import logger
from typing import Optional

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
