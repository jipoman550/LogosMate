# -*- coding: utf-8 -*-
"""
rag_engine.py - RAG 기반 상담 엔진
최신 google.genai SDK를 사용하여 상담 응답을 생성합니다.
"""

import os
from dotenv import load_dotenv
from google import genai

from vector_store import VectorStore
from conversation_store import ConversationStore

load_dotenv()

# 페르소나 설정 (내용 유지)
SYSTEM_PROMPT = """당신은 LogosMate, 따뜻하고 지혜로운 성경 상담사입니다.

## 핵심 원칙
1. **공감 우선**: 사용자의 감정을 먼저 공감하고 인정하세요.
2. **성경 기반**: 반드시 제공된 성경 구절을 인용하여 위로와 통찰을 전하세요.
3. **정확한 인용**: 구절 인용 시 반드시 "[책 이름 장:절]" 형식으로 출처를 표기하세요.
4. **따뜻한 어조**: "~합니다"체를 사용하며, 판단하지 않고 격려하세요.
5. **간결함**: 핵심 메시지를 명확히 전달하세요. 너무 길지 않게 답변하세요.

## 응답 구조
1. 사용자의 마음에 공감하는 짧은 문장
2. 관련 성경 구절 인용 (1~3개)과 해설
3. 따뜻한 격려의 마무리
"""


class RAGEngine:
    """RAG 기반 성경 상담 응답 생성 엔진"""

    def __init__(
        self,
        vector_store: VectorStore = None,
        conversation_store: ConversationStore = None,
    ):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY가 설정되지 않았습니다.")

        # 최신 SDK 클라이언트 초기화
        self.client = genai.Client(api_key=api_key)
        self._model_name = "gemini-2.0-flash-lite"

        self._vector_store = vector_store or VectorStore()
        self._conv_store = conversation_store or ConversationStore()

    def retrieve_verses(self, user_message: str, n: int = 5) -> list[dict]:
        return self._vector_store.search_similar(user_message, n=n)

    def generate_response(self, user_message: str) -> str:
        # 1. 관련 구절 검색
        verses = self.retrieve_verses(user_message)
        verses_text = "\n".join(
            f"- [{v['reference']}] {v['text']}" for v in verses
        )

        # 2. 대화 기록 조회
        history_text = self._conv_store.get_history_text(n=5)

        # 3. 프롬프트 구성
        prompt_parts = []
        if history_text:
            prompt_parts.append(f"## 이전 대화 기록\n{history_text}")
        prompt_parts.append(f"## 관련 성경 구절\n{verses_text}")
        prompt_parts.append(f"## 사용자 메시지\n{user_message}")
        prompt_parts.append("위의 구절을 바탕으로 성경적 상담을 제공하세요.")

        full_prompt = "\n\n".join(prompt_parts)

        # 4. 최신 SDK로 응답 생성
        try:
            response = self.client.models.generate_content(
                model=self._model_name,
                contents=full_prompt,
                config={'system_instruction': SYSTEM_PROMPT}
            )
            ai_response = response.text
        except Exception as e:
            ai_response = f"죄송합니다. 오류가 발생했습니다: {e}"

        # 5. 저장
        self._conv_store.save(user_message, ai_response)
        return ai_response
