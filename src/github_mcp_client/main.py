from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
from loguru import logger
import sys

from .config import get_settings
from .api import chat, tools, health
from .exceptions import MCPClientError
from .mcp_client import get_mcp_client

# 설정 로드
settings = get_settings()

# 로깅 설정
logger.remove()
logger.add(
    sys.stdout,
    level=settings.LOG_LEVEL,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
)

if settings.LOG_FILE:
    logger.add(
        settings.LOG_FILE,
        level=settings.LOG_LEVEL,
        rotation="10 MB",
        retention="7 days"
    )

# FastAPI 애플리케이션 생성
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="GitHub 작업을 위한 MCP Client API",
    debug=settings.DEBUG
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 제한 필요
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 및 템플릿 설정
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# 라우터 등록
app.include_router(chat.router)
app.include_router(tools.router)
app.include_router(health.router)


# 전역 예외 처리
@app.exception_handler(MCPClientError)
async def mcp_client_exception_handler(request: Request, exc: MCPClientError):
    logger.error(f"MCP Client 오류: {exc}")
    return JSONResponse(
        status_code=400,
        content={"error": "MCP Client 오류", "detail": str(exc)}
    )


# 시작/종료 이벤트
@app.on_event("startup")
async def startup_event():
    logger.info(f"{settings.APP_NAME} v{settings.APP_VERSION} 시작")
    logger.info(f"LLM 제공자: {settings.LLM_PROVIDER}")
    logger.info(f"MCP 서버: {settings.MCP_SERVER_URL}")
    
    # MCP 서버 연결 테스트
    try:
        mcp_client = await get_mcp_client()
        status = await mcp_client.get_server_status()
        if status.get("status") == "running":
            logger.info("MCP 서버 연결 성공")
        else:
            logger.warning(f"MCP 서버 상태 확인 필요: {status}")
    except Exception as e:
        logger.error(f"MCP 서버 연결 실패: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info(f"{settings.APP_NAME} 종료")
    
    # 리소스 정리
    try:
        mcp_client = await get_mcp_client()
        await mcp_client.close()
    except:
        pass


# 루트 엔드포인트 - 웹 UI 제공
@app.get("/")
async def root(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION
    })


# API 정보 엔드포인트
@app.get("/api")
async def api_info():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "GitHub 작업을 위한 MCP Client",
        "docs_url": "/docs"
    }


# 서버 실행 함수
def run_server():
    uvicorn.run(
        "src.github_mcp_client.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )


if __name__ == "__main__":
    run_server()
