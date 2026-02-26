# -*- coding: utf-8 -*-
"""
cli.py - LogosMate CLI 인터페이스
rich 기반 터미널 UI로 성경 검색과 AI 상담을 제공합니다.
"""

import re
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.text import Text
from rich import box

from bible_engine import BibleEngine
from rag_engine import RAGEngine
from vector_store import VectorStore
from conversation_store import ConversationStore

console = Console()


# ── 상수 ──
APP_TITLE = "📜 LogosMate"
APP_SUBTITLE = "일상의 무게를 말씀의 중력으로 이겨내다"
VERSION = "1.0.0"

HELP_TEXT = """
## 📖 명령어 안내

| 명령어 | 설명 | 예시 |
|--------|------|------|
| `/찾기 [키워드]` | 키워드로 성경 검색 | `/찾기 사랑` |
| `/구절 [책] [장]:[절]` | 특정 구절 조회 | `/구절 창세기 1:1` |
| `/장 [책] [장]` | 장 전체 보기 | `/장 요한복음 3` |
| `/목록` | 성경 책 목록 | `/목록` |
| `/초기화` | 대화 기록 초기화 | `/초기화` |
| `/도움` | 이 도움말 표시 | `/도움` |
| `/종료` | 프로그램 종료 | `/종료` |

> 💬 명령어 없이 **자유롭게 대화**하면 AI 성경 상담사가 응답합니다.
> 예: "요즘 너무 힘들고 지쳐요", "감사하는 마음을 갖고 싶어"
"""


class LogosMateCLI:
    """LogosMate 터미널 인터페이스"""

    def __init__(
        self,
        engine: BibleEngine,
        rag: RAGEngine,
        conv_store: ConversationStore,
    ):
        self.engine = engine
        self.rag = rag
        self.conv_store = conv_store

    def show_welcome(self):
        """시작 화면 표시"""
        welcome = Text()
        welcome.append(f"\n{APP_TITLE}", style="bold bright_cyan")
        welcome.append(f"  v{VERSION}\n", style="dim")
        welcome.append(f"  {APP_SUBTITLE}\n", style="italic bright_yellow")
        welcome.append("  /도움 을 입력하면 명령어 안내를 볼 수 있습니다.\n", style="dim")

        console.print(Panel(welcome, border_style="bright_cyan", box=box.DOUBLE))

    def show_help(self):
        """도움말 표시"""
        console.print(Markdown(HELP_TEXT))

    def show_verse(self, book: str, chapter: int, verse: int):
        """특정 구절 표시"""
        result = self.engine.get_verse(book, chapter, verse)
        if result:
            console.print(
                Panel(
                    f"[bright_yellow]{result.text}[/bright_yellow]",
                    title=f"📖 {result.reference()}",
                    border_style="bright_cyan",
                )
            )
        else:
            console.print(f"[red]❌ 구절을 찾을 수 없습니다: {book} {chapter}:{verse}[/red]")

    def show_chapter(self, book: str, chapter: int):
        """장 전체 표시"""
        results = self.engine.get_chapter(book, chapter)
        if not results:
            console.print(f"[red]❌ 장을 찾을 수 없습니다: {book} {chapter}장[/red]")
            return

        lines = []
        for v in results:
            lines.append(f"[dim]{v.verse:>3}[/dim]  {v.text}")

        content = "\n".join(lines)
        console.print(
            Panel(
                content,
                title=f"📖 {results[0].book} {chapter}장",
                border_style="bright_cyan",
                padding=(1, 2),
            )
        )

    def search_keyword(self, keyword: str):
        """키워드 검색 결과 표시"""
        results = self.engine.search_keyword(keyword)
        if not results:
            console.print(f"[yellow]🔍 '{keyword}'에 대한 검색 결과가 없습니다.[/yellow]")
            return

        table = Table(
            title=f"🔍 '{keyword}' 검색 결과 ({len(results)}건)",
            box=box.ROUNDED,
            border_style="bright_cyan",
            show_lines=True,
        )
        table.add_column("구절", style="bright_yellow", width=18)
        table.add_column("본문", style="white")

        for v in results:
            # 키워드 하이라이트
            highlighted = v.text.replace(keyword, f"[bold bright_green]{keyword}[/bold bright_green]")
            table.add_row(v.reference(), highlighted)

        console.print(table)

    def show_book_list(self):
        """성경 책 목록 표시"""
        books = self.engine.get_book_list()

        table = Table(
            title="📚 성경 목록 (66권)",
            box=box.ROUNDED,
            border_style="bright_cyan",
        )
        table.add_column("구약 (39권)", style="bright_yellow")
        table.add_column("신약 (27권)", style="bright_green")

        old = [b["name"] for b in books if b["testament"] == "구약"]
        new = [b["name"] for b in books if b["testament"] == "신약"]

        max_len = max(len(old), len(new))
        for i in range(max_len):
            o = old[i] if i < len(old) else ""
            n = new[i] if i < len(new) else ""
            table.add_row(o, n)

        console.print(table)

    def chat(self, message: str):
        """RAG 기반 상담 대화"""
        if self.rag is None:
            console.print(
                "[yellow]⚠️ RAG 상담 기능이 비활성화 상태입니다.[/yellow]\n"
                "[dim]  .env 파일에 GEMINI_API_KEY를 설정하면 AI 상담을 사용할 수 있습니다.[/dim]\n"
                "[dim]  성경 검색 명령어(/찾기, /구절, /장)는 사용 가능합니다.[/dim]"
            )
            return

        with console.status("[bright_cyan]🙏 말씀을 찾고 있습니다...[/bright_cyan]"):
            response = self.rag.generate_response(message)

        console.print()
        console.print(
            Panel(
                Markdown(response),
                title="🕊️ LogosMate",
                border_style="bright_yellow",
                padding=(1, 2),
            )
        )

    def clear_history(self):
        """대화 기록 초기화"""
        count = self.conv_store.count()
        self.conv_store.clear()
        console.print(f"[green]✅ 대화 기록 {count}건이 초기화되었습니다.[/green]")

    def parse_and_execute(self, user_input: str):
        """사용자 입력을 파싱하고 적절한 명령을 실행합니다."""
        user_input = user_input.strip()
        if not user_input:
            return

        # ── 명령어 처리 ──
        if user_input == "/종료":
            console.print("[bright_cyan]🙏 하나님의 은혜가 함께 하시길 바랍니다. 샬롬![/bright_cyan]")
            sys.exit(0)

        if user_input == "/도움":
            self.show_help()
            return

        if user_input == "/초기화":
            self.clear_history()
            return

        if user_input == "/목록":
            self.show_book_list()
            return

        # /구절 [책] [장]:[절]
        match = re.match(r"/구절\s+(\S+)\s+(\d+):(\d+)", user_input)
        if match:
            book, chapter, verse = match.group(1), int(match.group(2)), int(match.group(3))
            self.show_verse(book, chapter, verse)
            return

        # /장 [책] [장]
        match = re.match(r"/장\s+(\S+)\s+(\d+)", user_input)
        if match:
            book, chapter = match.group(1), int(match.group(2))
            self.show_chapter(book, chapter)
            return

        # /찾기 [키워드]
        match = re.match(r"/찾기\s+(.+)", user_input)
        if match:
            keyword = match.group(1).strip()
            self.search_keyword(keyword)
            return

        # 알 수 없는 명령어
        if user_input.startswith("/"):
            console.print(f"[red]❌ 알 수 없는 명령어입니다: {user_input}[/red]")
            console.print("[dim]  /도움 을 입력하면 명령어 안내를 볼 수 있습니다.[/dim]")
            return

        # ── 일반 대화 (RAG 상담) ──
        self.chat(user_input)

    def run(self):
        """CLI 메인 루프"""
        self.show_welcome()

        while True:
            try:
                console.print()
                user_input = console.input("[bold bright_green]🙏 > [/bold bright_green]")
                self.parse_and_execute(user_input)
            except KeyboardInterrupt:
                console.print("\n[bright_cyan]🙏 샬롬! 다음에 또 만나요.[/bright_cyan]")
                break
            except EOFError:
                break
            except Exception as e:
                console.print(f"[red]⚠️ 오류가 발생했습니다: {e}[/red]")
