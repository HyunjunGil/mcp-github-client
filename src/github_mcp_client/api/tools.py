from fastapi import APIRouter, HTTPException
from typing import List
from loguru import logger

from ..models.response import ToolsResponse, MCPStatusResponse
from ..mcp_client import get_mcp_client
from ..exceptions import MCPConnectionError, MCPError

router = APIRouter(prefix="/tools", tags=["Tools"])


@router.get("/", response_model=ToolsResponse)
async def list_tools():
    """사용 가능한 MCP 도구 목록 조회"""
    try:
        mcp_client = await get_mcp_client()
        tools = await mcp_client.list_tools()
        
        return ToolsResponse(
            tools=tools,
            count=len(tools)
        )
        
    except MCPConnectionError as e:
        logger.error(f"MCP 서버 연결 오류: {e}")
        raise HTTPException(
            status_code=503,
            detail="MCP 서버에 연결할 수 없습니다"
        )
    
    except MCPError as e:
        logger.error(f"MCP 오류: {e}")
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@router.get("/status", response_model=MCPStatusResponse)
async def get_mcp_status():
    """MCP 서버 상태 확인"""
    try:
        mcp_client = await get_mcp_client()
        status = await mcp_client.get_server_status()
        
        return MCPStatusResponse(
            server_url=mcp_client.base_url,
            status=status.get("status", "unknown"),
            **status
        )
        
    except Exception as e:
        logger.warning(f"MCP 서버 상태 확인 실패: {e}")
        return MCPStatusResponse(
            server_url="unknown",
            status="unavailable",
            error=str(e)
        )
