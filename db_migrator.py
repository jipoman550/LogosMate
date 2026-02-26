# -*- coding: utf-8 -*-
"""
db_migrator.py - KRV JSON → SQLite3 마이그레이션
krv.json 데이터를 LogosMate.db로 변환하고 FTS5 인덱스를 생성합니다.
"""

import json
import sqlite3
import os
from pathlib import Path

from book_names import EN_TO_KO, get_testament


# 프로젝트 루트 경로
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "LogosMate.db"
JSON_PATH = BASE_DIR / "data" / "kor" / "krv.json"


def create_tables(conn: sqlite3.Connection):
    """데이터베이스 테이블 생성"""
    cursor = conn.cursor()

    # 성경 책 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name_en TEXT NOT NULL UNIQUE,
            name_ko TEXT NOT NULL UNIQUE,
            testament TEXT NOT NULL
        )
    """)

    # 구절 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS verses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            chapter INTEGER NOT NULL,
            verse INTEGER NOT NULL,
            text TEXT NOT NULL,
            FOREIGN KEY (book_id) REFERENCES books(id),
            UNIQUE(book_id, chapter, verse)
        )
    """)

    # 대화 기록 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            user_message TEXT NOT NULL,
            ai_response TEXT NOT NULL
        )
    """)

    # FTS5 전문 검색 인덱스
    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS verses_fts
        USING fts5(text, content='verses', content_rowid='id')
    """)

    conn.commit()


def migrate(json_path: str = None, db_path: str = None):
    """
    JSON 데이터를 SQLite DB로 마이그레이션합니다.

    Args:
        json_path: krv.json 파일 경로 (기본값: data/kor/krv.json)
        db_path: 생성할 DB 파일 경로 (기본값: LogosMate.db)
    """
    json_path = Path(json_path) if json_path else JSON_PATH
    db_path = Path(db_path) if db_path else DB_PATH

    if not json_path.exists():
        raise FileNotFoundError(f"JSON 파일을 찾을 수 없습니다: {json_path}")

    print(f"📖 성경 데이터 로딩: {json_path}")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"📦 데이터베이스 생성: {db_path}")
    conn = sqlite3.connect(str(db_path))
    create_tables(conn)
    cursor = conn.cursor()

    total_verses = 0
    books = data.get("books", [])

    for book in books:
        name_en = book["name"]
        name_ko = EN_TO_KO.get(name_en, name_en)
        testament = get_testament(name_ko)

        # 책 삽입
        cursor.execute(
            "INSERT OR IGNORE INTO books (name_en, name_ko, testament) VALUES (?, ?, ?)",
            (name_en, name_ko, testament),
        )
        book_id = cursor.execute(
            "SELECT id FROM books WHERE name_en = ?", (name_en,)
        ).fetchone()[0]

        # 구절 삽입
        for chapter_data in book.get("chapters", []):
            chapter_num = chapter_data["chapter"]
            for verse_data in chapter_data.get("verses", []):
                verse_num = verse_data["verse"]
                text = verse_data["text"].strip()
                cursor.execute(
                    "INSERT OR IGNORE INTO verses (book_id, chapter, verse, text) VALUES (?, ?, ?, ?)",
                    (book_id, chapter_num, verse_num, text),
                )
                total_verses += 1

    conn.commit()

    # FTS5 인덱스 동기화
    print("🔍 전문 검색 인덱스 생성 중...")
    cursor.execute("INSERT INTO verses_fts(verses_fts) VALUES('rebuild')")
    conn.commit()

    # 통계 출력
    book_count = cursor.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    verse_count = cursor.execute("SELECT COUNT(*) FROM verses").fetchone()[0]
    fts_count = cursor.execute("SELECT COUNT(*) FROM verses_fts").fetchone()[0]

    print(f"\n✅ 마이그레이션 완료!")
    print(f"   📚 총 {book_count}권")
    print(f"   📜 총 {verse_count}절")
    print(f"   🔍 FTS 인덱스: {fts_count}건")

    conn.close()
    return db_path


if __name__ == "__main__":
    if DB_PATH.exists():
        print(f"⚠️  기존 DB 삭제: {DB_PATH}")
        os.remove(DB_PATH)
    migrate()
