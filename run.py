#!/usr/bin/env python3
"""
GitHub MCP Client 실행 스크립트
"""

import os
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def main():
    """MCP Client 실행"""
    try:
        from src.github_mcp_client.main import run_server
        
        print("🚀 GitHub MCP Client 시작...")
        print("📝 웹 UI: http://localhost:8000")
        print("📚 API 문서: http://localhost:8000/docs")
        print("❌ 종료하려면 Ctrl+C를 누르세요")
        print()
        
        run_server()
        
    except KeyboardInterrupt:
        print("\n\n✅ GitHub MCP Client가 종료되었습니다.")
    except ImportError as e:
        print(f"❌ 의존성 설치가 필요합니다: {e}")
        print("💡 다음 명령어를 실행해주세요:")
        print("   pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 실행 중 오류 발생: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
