# -*- coding: utf-8 -*-
"""
bible_engine.py - 성경 데이터 조회 엔진
SQLite3 DB에서 성경 구절을 검색하고 조회하는 핵심 모듈
"""

import sqlite3
from pathlib import Path
from dataclasses import dataclass

from book_names import resolve_book_name


BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "LogosMate.db"


@dataclass
class VerseResult:
    """검색 결과 구절 데이터 클래스"""
    book: str        # 한글 책 이름
    chapter: int     # 장
    verse: int       # 절
    text: str        # 본문

    def __str__(self):
        return f"[{self.book} {self.chapter}:{self.verse}] {self.text}"

    def reference(self):
        """구절 참조 문자열 (예: '창세기 1:1')"""
        return f"{self.book} {self.chapter}:{self.verse}"


class BibleEngine:
    """성경 데이터 조회 엔진"""

    def __init__(self, db_path: str = None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"DB 파일이 없습니다: {self.db_path}\n"
                "먼저 'python db_migrator.py'를 실행하세요."
            )
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row

    def close(self):
        """DB 연결 종료"""
        if self._conn:
            self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    # ── 구절 조회 ──

    def get_verse(self, book: str, chapter: int, verse: int) -> VerseResult | None:
        """
        특정 구절 조회.
        book: 한글 이름 또는 약어 (예: '창세기', '창')
        """
        book_name = resolve_book_name(book)
        if not book_name:
            return None

        row = self._conn.execute(
            """
            SELECT b.name_ko, v.chapter, v.verse, v.text
            FROM verses v
            JOIN books b ON v.book_id = b.id
            WHERE b.name_ko = ? AND v.chapter = ? AND v.verse = ?
            """,
            (book_name, chapter, verse),
        ).fetchone()

        if row:
            return VerseResult(
                book=row["name_ko"],
                chapter=row["chapter"],
                verse=row["verse"],
                text=row["text"],
            )
        return None

    def get_chapter(self, book: str, chapter: int) -> list[VerseResult]:
        """장 전체 조회"""
        book_name = resolve_book_name(book)
        if not book_name:
            return []

        rows = self._conn.execute(
            """
            SELECT b.name_ko, v.chapter, v.verse, v.text
            FROM verses v
            JOIN books b ON v.book_id = b.id
            WHERE b.name_ko = ? AND v.chapter = ?
            ORDER BY v.verse
            """,
            (book_name, chapter),
        ).fetchall()

        return [
            VerseResult(
                book=r["name_ko"], chapter=r["chapter"],
                verse=r["verse"], text=r["text"],
            )
            for r in rows
        ]

    # ── 검색 ──

    def search_keyword(self, keyword: str, limit: int = 20) -> list[VerseResult]:
        """
        FTS5 키워드 검색.
        한글 키워드로 성경 전체를 검색합니다.
        """
        rows = self._conn.execute(
            """
            SELECT b.name_ko, v.chapter, v.verse, v.text
            FROM verses_fts fts
            JOIN verses v ON fts.rowid = v.id
            JOIN books b ON v.book_id = b.id
            WHERE verses_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (keyword, limit),
        ).fetchall()

        return [
            VerseResult(
                book=r["name_ko"], chapter=r["chapter"],
                verse=r["verse"], text=r["text"],
            )
            for r in rows
        ]

    # ── 메타 정보 ──

    def get_book_list(self) -> list[dict]:
        """성경 책 목록 반환"""
        rows = self._conn.execute(
            "SELECT name_ko, testament FROM books ORDER BY id"
        ).fetchall()
        return [{"name": r["name_ko"], "testament": r["testament"]} for r in rows]

    def get_chapter_count(self, book: str) -> int:
        """특정 책의 총 장 수 반환"""
        book_name = resolve_book_name(book)
        if not book_name:
            return 0
        row = self._conn.execute(
            """
            SELECT MAX(v.chapter) as max_ch
            FROM verses v
            JOIN books b ON v.book_id = b.id
            WHERE b.name_ko = ?
            """,
            (book_name,),
        ).fetchone()
        return row["max_ch"] if row and row["max_ch"] else 0

    def get_all_verses_with_ids(self) -> list[dict]:
        """
        벡터 인덱싱용: 모든 구절을 ID와 함께 반환.
        Returns: [{'id': int, 'book': str, 'chapter': int, 'verse': int, 'text': str}, ...]
        """
        rows = self._conn.execute(
            """
            SELECT v.id, b.name_ko as book, v.chapter, v.verse, v.text
            FROM verses v
            JOIN books b ON v.book_id = b.id
            ORDER BY v.id
            """
        ).fetchall()
        return [dict(r) for r in rows]
