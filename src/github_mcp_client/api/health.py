from fastapi import APIRouter
from ..models.response import HealthResponse
from ..config import get_settings
from ..mcp_client import get_mcp_client
from ..llm.factory import get_llm

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/", response_model=HealthResponse)
async def health_check():
    """애플리케이션 헬스체크"""
    settings = get_settings()
    
    # 각 컴포넌트 상태 확인
    components = {}
    
    # LLM 상태
    try:
        llm = get_llm()
        components["llm"] = {
            "status": "healthy",
            "provider": settings.LLM_PROVIDER,
            "model": llm.name
        }
    except Exception as e:
        components["llm"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # MCP 서버 상태
    try:
        mcp_client = await get_mcp_client()
        mcp_status = await mcp_client.get_server_status()
        components["mcp_server"] = {
            "status": "healthy" if mcp_status.get("status") == "running" else "unhealthy",
            "url": mcp_client.base_url,
            **mcp_status
        }
    except Exception as e:
        components["mcp_server"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # 전체 상태 결정
    overall_status = "healthy" if all(
        comp.get("status") == "healthy" 
        for comp in components.values()
    ) else "unhealthy"
    
    return HealthResponse(
        status=overall_status,
        version=settings.APP_VERSION,
        components=components
    )
