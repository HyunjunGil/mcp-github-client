# GitHub MCP Client

LangGraph와 FastAPI를 활용한 HTTP 기반 MCP Client 구현

## 개요

사용자 HTTP 요청을 받아 MCP Server와 통신하여 GitHub 작업을 수행하는 AI 에이전트입니다.

**아키텍처**: 사용자 → FastAPI → LangGraph Agent → MCP Server (HTTP) → GitHub API

## 주요 특징

- **HTTP 기반 MCP 통신**: JSON-RPC over HTTP로 MCP Server와 통신
- **LLM 교체 가능**: 환경변수로 OpenAI/Claude/Gemini 등 선택
- **ReAct 패턴**: LangGraph를 사용한 지능적 추론과 행동 순환
- **웹 UI**: 사용자 친화적인 웹 인터페이스 제공
- **RESTful API**: 프로그래매틱 접근 가능

## 설치 및 실행

### 1. 환경 설정

```bash
# 가상환경 생성
python -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate

# 의존성 설치
pip install -r requirements.txt

# 환경변수 설정
cp env.example .env
# .env 파일에서 API 키 설정
```

### 2. 환경변수 설정 (.env)

```bash
# LLM 제공자 선택
LLM_PROVIDER=openai  # openai, claude, gemini 중 선택

# OpenAI 설정 (LLM_PROVIDER=openai일 때)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o

# MCP 서버 설정
MCP_SERVER_URL=http://localhost:8080
```

### 3. 실행

```bash
# MCP Server 실행 (별도 터미널)
# GitHub MCP Server가 http://localhost:8080에서 실행되어야 함

# MCP Client 실행
python -m src.github_mcp_client.main
```

웹 브라우저에서 `http://localhost:8000`으로 접속하여 사용하세요.

## API 사용법

### 채팅 API

```bash
curl -X POST "http://localhost:8000/chat/" \\
     -H "Content-Type: application/json" \\
     -d '{
       "message": "GitHub에 새로운 리포지토리를 만들어주세요. 이름은 awesome-project이고 설명은 My awesome project입니다."
     }'
```

### 도구 목록 조회

```bash
curl "http://localhost:8000/tools/"
```

### 헬스체크

```bash
curl "http://localhost:8000/health/"
```

## 프로젝트 구조

```
src/github_mcp_client/
├── main.py              # FastAPI 애플리케이션
├── config.py            # 설정 관리
├── exceptions.py        # 커스텀 예외
├── mcp_client.py        # HTTP 기반 MCP Client
├── llm/                 # LLM 제공자들
│   ├── base.py          # 추상 LLM 인터페이스
│   ├── openai_llm.py    # OpenAI GPT 구현
│   ├── claude_llm.py    # Anthropic Claude 구현
│   ├── gemini_llm.py    # Google Gemini 구현
│   └── factory.py       # LLM 팩토리
├── agent/               # LangGraph 에이전트
│   ├── react_agent.py   # ReAct 패턴 에이전트
│   └── state.py         # 에이전트 상태 정의
├── api/                 # FastAPI 라우터
│   ├── chat.py          # 채팅 API
│   ├── tools.py         # 도구 관리 API
│   └── health.py        # 헬스체크 API
└── models/              # Pydantic 모델
    ├── request.py       # 요청 모델
    ├── response.py      # 응답 모델
    └── mcp.py           # MCP 관련 모델
```

## LLM 제공자 교체

환경변수로 쉽게 LLM 제공자를 변경할 수 있습니다:

```bash
# OpenAI 사용
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key

# Claude 사용
LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_key

# Gemini 사용
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_key
```

## 주요 기능

### ReAct 패턴
- **Think**: 상황 분석 및 다음 행동 계획
- **Act**: MCP 도구를 통한 GitHub API 호출
- **Observe**: 결과 확인 및 다음 단계 결정
- 복잡한 작업도 단계별로 지능적 수행

### 강력한 에러 처리
- MCP 서버 연결 실패 처리
- LLM API 오류 처리
- 사용자 친화적 에러 메시지

### 확장 가능한 아키텍처
- 새로운 LLM 제공자 쉽게 추가
- MCP 도구 자동 인식 및 활용
- 모듈화된 컴포넌트 구조

## 라이선스

MIT License

## 기여

이슈 보고나 기능 제안은 GitHub Issues를 통해 해주세요.
