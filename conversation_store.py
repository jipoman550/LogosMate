# -*- coding: utf-8 -*-
"""
conversation_store.py - 대화 기록 관리
사용자 대화 내용을 로컬 DB에 저장하여 맥락을 유지합니다.
"""

import sqlite3
from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "LogosMate.db"


class ConversationStore:
    """대화 기록 저장 및 조회"""

    def __init__(self, db_path: str = None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row

    def close(self):
        if self._conn:
            self._conn.close()

    def save(self, user_message: str, ai_response: str):
        """대화 한 턴을 저장합니다."""
        self._conn.execute(
            "INSERT INTO conversations (user_message, ai_response) VALUES (?, ?)",
            (user_message, ai_response),
        )
        self._conn.commit()

    def get_recent(self, n: int = 5) -> list[dict]:
        """
        최근 N개 대화를 시간순으로 반환합니다.
        RAG 프롬프트에 컨텍스트로 포함하기 위함입니다.
        """
        rows = self._conn.execute(
            """
            SELECT user_message, ai_response, timestamp
            FROM conversations
            ORDER BY id DESC
            LIMIT ?
            """,
            (n,),
        ).fetchall()

        # 시간순 정렬 (오래된 순)
        results = [
            {
                "user": r["user_message"],
                "assistant": r["ai_response"],
                "timestamp": r["timestamp"],
            }
            for r in reversed(rows)
        ]
        return results

    def get_history_text(self, n: int = 5) -> str:
        """최근 대화를 텍스트 형식으로 반환 (프롬프트 삽입용)"""
        recent = self.get_recent(n)
        if not recent:
            return ""

        lines = []
        for turn in recent:
            lines.append(f"사용자: {turn['user']}")
            lines.append(f"상담사: {turn['assistant']}")
        return "\n".join(lines)

    def clear(self):
        """전체 대화 기록을 삭제합니다."""
        self._conn.execute("DELETE FROM conversations")
        self._conn.commit()

    def count(self) -> int:
        """저장된 대화 수 반환"""
        row = self._conn.execute("SELECT COUNT(*) as cnt FROM conversations").fetchone()
        return row["cnt"]
