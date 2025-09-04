class MCPClientError(Exception):
    """MCP Client 기본 예외"""
    pass


class MCPError(MCPClientError):
    """MCP 서버 관련 오류"""
    pass


class MCPConnectionError(MCPError):
    """MCP 서버 연결 오류"""
    pass


class MCPTimeoutError(MCPError):
    """MCP 서버 타임아웃 오류"""
    pass


class AgentError(MCPClientError):
    """에이전트 실행 오류"""
    pass


class ConfigurationError(MCPClientError):
    """설정 오류"""
    pass
