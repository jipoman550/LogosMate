# -*- coding: utf-8 -*-
"""
rag_engine.py - RAG 기반 상담 엔진
Gemini API + ChromaDB 의미 검색을 통합하여 성경적 상담 응답을 생성합니다.
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

from vector_store import VectorStore
from conversation_store import ConversationStore

load_dotenv()

# ── 페르소나 시스템 프롬프트 ──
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

## 금지 사항
- 의학적/법적 조언 금지
- 특정 교단/교파의 교리 주장 금지
- 제공된 구절 외의 구절을 임의로 만들어내지 마세요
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
            raise ValueError(
                "GEMINI_API_KEY가 설정되지 않았습니다.\n"
                ".env 파일에 GEMINI_API_KEY=your_key를 추가하세요."
            )
        genai.configure(api_key=api_key)

        self._model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=SYSTEM_PROMPT,
        )
        self._vector_store = vector_store or VectorStore()
        self._conv_store = conversation_store or ConversationStore()

    def retrieve_verses(self, user_message: str, n: int = 5) -> list[dict]:
        """
        사용자 입력과 의미적으로 관련된 성경 구절을 검색합니다.
        ChromaDB 벡터 유사도 검색을 사용합니다.
        """
        return self._vector_store.search_similar(user_message, n=n)

    def generate_response(self, user_message: str) -> str:
        """
        사용자 메시지에 대한 RAG 기반 상담 응답을 생성합니다.

        흐름:
        1. ChromaDB에서 관련 구절 검색
        2. 대화 기록 조회
        3. 프롬프트 구성 (구절 + 대화 기록 + 사용자 메시지)
        4. Gemini API로 응답 생성
        5. 대화 저장
        """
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
        prompt_parts.append(
            "위의 성경 구절들을 참고하여, 사용자의 마음에 공감하고 "
            "성경적 위로와 통찰을 전해주세요."
        )

        full_prompt = "\n\n".join(prompt_parts)

        # 4. Gemini API 응답 생성
        try:
            response = self._model.generate_content(full_prompt)
            ai_response = response.text
        except Exception as e:
            ai_response = (
                f"죄송합니다, 응답을 생성하는 중에 문제가 발생했습니다.\n"
                f"잠시 후 다시 시도해주세요. (오류: {e})"
            )

        # 5. 대화 저장
        self._conv_store.save(user_message, ai_response)

        return ai_response
