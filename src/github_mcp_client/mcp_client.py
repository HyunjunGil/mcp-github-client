import httpx
import json
from typing import Dict, Any, List, Optional
from loguru import logger
from .config import get_settings
from .exceptions import MCPError, MCPTimeoutError, MCPConnectionError


class HTTPMCPClient:
    """HTTP를 통해 MCP Server와 통신하는 클라이언트"""
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.MCP_SERVER_URL.rstrip('/')
        self.timeout = self.settings.MCP_SERVER_TIMEOUT
        self.request_id = 0
        
        # HTTP 클라이언트 설정
        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            headers={
                "Content-Type": "application/json",
                "User-Agent": f"{self.settings.APP_NAME}/{self.settings.APP_VERSION}"
            }
        )
        
        logger.info(f"MCP Client 초기화: {self.base_url}")
    
    async def send_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """MCP Server에 JSON-RPC 2.0 요청 전송"""
        self.request_id += 1
        
        # JSON-RPC 2.0 요청 구성
        request_data = {
            "jsonrpc": "2.0",
            "method": method,
            "id": self.request_id
        }
        
        if params is not None:
            request_data["params"] = params
        
        try:
            logger.debug(f"MCP 요청: {method} -> {self.base_url}")
            
            # HTTP POST로 JSON-RPC 요청 전송
            response = await self.client.post(
                f"{self.base_url}/mcp",  # MCP Server의 HTTP 엔드포인트
                json=request_data
            )
            
            # HTTP 상태 코드 확인
            if response.status_code == 404:
                raise MCPConnectionError(f"MCP Server에 연결할 수 없습니다: {self.base_url}")
            
            response.raise_for_status()
            
            # JSON-RPC 응답 파싱
            response_data = response.json()
            
            # JSON-RPC 에러 확인
            if "error" in response_data:
                error = response_data["error"]
                raise MCPError(f"MCP 서버 오류 [{error.get('code', 'UNKNOWN')}]: {error.get('message', '알 수 없는 오류')}")
            
            logger.debug(f"MCP 응답 성공: {method}")
            return response_data
            
        except httpx.TimeoutException:
            raise MCPTimeoutError(f"MCP Server 응답 타임아웃 ({self.timeout}초)")
        except httpx.ConnectError:
            raise MCPConnectionError(f"MCP Server에 연결할 수 없습니다: {self.base_url}")
        except json.JSONDecodeError as e:
            raise MCPError(f"MCP Server 응답 파싱 오류: {e}")
        except Exception as e:
            logger.error(f"MCP 요청 실패: {e}")
            raise MCPError(f"MCP 통신 오류: {str(e)}")
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """사용 가능한 MCP 도구 목록 조회"""
        response = await self.send_request("tools/list")
        return response.get("result", {}).get("tools", [])
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """MCP 도구 호출"""
        params = {
            "name": tool_name,
            "arguments": arguments
        }
        
        response = await self.send_request("tools/call", params)
        return response.get("result", {})
    
    async def get_server_status(self) -> Dict[str, Any]:
        """MCP Server 상태 확인"""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"MCP Server 상태 확인 실패: {e}")
            return {"status": "unavailable", "error": str(e)}
    
    async def close(self):
        """클라이언트 종료"""
        await self.client.aclose()
        logger.info("MCP Client 종료")


# 전역 MCP 클라이언트 인스턴스
_mcp_client: Optional[HTTPMCPClient] = None


async def get_mcp_client() -> HTTPMCPClient:
    """MCP 클라이언트 싱글톤 인스턴스"""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = HTTPMCPClient()
    return _mcp_client
