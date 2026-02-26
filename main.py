# -*- coding: utf-8 -*-
"""
main.py - LogosMate 앱 진입점
DB 초기화, 벡터 인덱스 확인, CLI 실행을 담당합니다.
"""

import sys
from pathlib import Path

from rich.console import Console

console = Console()
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "LogosMate.db"


def ensure_database():
    """DB 파일이 없으면 자동으로 마이그레이션을 실행합니다."""
    if DB_PATH.exists():
        return True

    console.print("[bright_yellow]⚙️  데이터베이스가 없습니다. 초기 설정을 시작합니다...[/bright_yellow]")
    console.print()

    try:
        from db_migrator import migrate
        migrate()
        console.print()
        return True
    except Exception as e:
        console.print(f"[red]❌ DB 마이그레이션 실패: {e}[/red]")
        return False


def ensure_vector_index():
    """벡터 인덱스가 없으면 빌드합니다."""
    try:
        from vector_store import VectorStore
        from bible_engine import BibleEngine

        vs = VectorStore()
        if vs.is_built():
            return True

        console.print()
        console.print("[bright_yellow]⚙️  벡터 인덱스를 빌드합니다. (최초 1회, 수 분 소요)[/bright_yellow]")
        console.print()

        engine = BibleEngine()
        vs.build_index(engine)
        engine.close()
        console.print()
        return True

    except ValueError as e:
        # API 키 없는 경우
        console.print(f"[yellow]⚠️  {e}[/yellow]")
        console.print("[yellow]   RAG 상담 기능은 사용할 수 없지만, 성경 검색은 가능합니다.[/yellow]")
        return False
    except Exception as e:
        console.print(f"[red]❌ 벡터 인덱스 빌드 실패: {e}[/red]")
        return False


def main():
    """앱 실행"""
    # 1. DB 확인 / 마이그레이션
    if not ensure_database():
        console.print("[red]앱을 시작할 수 없습니다. DB 설정을 확인해주세요.[/red]")
        sys.exit(1)

    # 2. 벡터 인덱스 확인 / 빌드
    rag_available = ensure_vector_index()

    # 3. 모듈 로드
    from bible_engine import BibleEngine
    from conversation_store import ConversationStore

    engine = BibleEngine()
    conv_store = ConversationStore()

    rag = None
    if rag_available:
        try:
            from rag_engine import RAGEngine
            from vector_store import VectorStore
            rag = RAGEngine(
                vector_store=VectorStore(),
                conversation_store=conv_store,
            )
        except Exception as e:
            console.print(f"[yellow]⚠️  RAG 엔진 초기화 실패: {e}[/yellow]")

    # 4. CLI 실행
    from cli import LogosMateCLI
    cli = LogosMateCLI(engine=engine, rag=rag, conv_store=conv_store)
    cli.run()

    # 정리
    engine.close()
    conv_store.close()


if __name__ == "__main__":
    main()
