# -*- coding: utf-8 -*-
"""
vector_store.py - ChromaDB 벡터 저장소
성경 구절을 Gemini 임베딩으로 벡터화하여 의미 검색을 지원합니다.
최신 google.genai SDK를 사용합니다.
"""

import os
import time
from pathlib import Path

import chromadb
from google import genai
from google.genai import types
from chromadb import Documents, EmbeddingFunction, Embeddings
from dotenv import load_dotenv

from bible_engine import BibleEngine

load_dotenv()

BASE_DIR = Path(__file__).parent
CHROMA_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "bible_verses"
GEMINI_EMBEDDING_MODEL = "text-embedding-004"


class GeminiEmbeddingFunction(EmbeddingFunction):
    """Gemini GenAI SDK 기반 임베딩 함수 (ChromaDB 호환)"""

    def __init__(self, task_type: str = "RETRIEVAL_DOCUMENT"):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY가 설정되지 않았습니다.\n"
                ".env 파일에 GEMINI_API_KEY=your_key를 추가하세요."
            )
        self.client = genai.Client(api_key=api_key)
        self._task_type = task_type

    def __call__(self, input: Documents) -> Embeddings:
        """텍스트 리스트를 임베딩 벡터 리스트로 변환"""
        retry_count = 0
        max_retries = 5

        while retry_count < max_retries:
            try:
                # 최신 SDK의 embed 방식
                response = self.client.models.embed_content(
                    model=GEMINI_EMBEDDING_MODEL,
                    contents=input,
                    config=types.EmbedContentConfig(
                        task_type=self._task_type
                    )
                )
                # 응답에서 임베딩 리스트 추출
                return [e.values for e in response.embeddings]
            except Exception as e:
                retry_count += 1
                if retry_count >= max_retries:
                    raise RuntimeError(f"Gemini 임베딩 API 호출 실패 (재시도 {max_retries}회 초과): {e}")

                # 지수 백오프
                wait = 2 ** retry_count
                print(f"\n   ⏳ API 접속 지연, {wait}초 후 재시도... ({retry_count}/{max_retries}) | 오류: {e}")
                time.sleep(wait)


class VectorStore:
    """ChromaDB 기반 성경 구절 벡터 저장소 (Gemini 임베딩)"""

    def __init__(self):
        # 문서 저장용 (RETRIEVAL_DOCUMENT)
        self._doc_embed_fn = GeminiEmbeddingFunction(task_type="RETRIEVAL_DOCUMENT")
        # 쿼리 검색용 (RETRIEVAL_QUERY)
        self._query_embed_fn = GeminiEmbeddingFunction(task_type="RETRIEVAL_QUERY")

        # ChromaDB 클라이언트 초기화 (로컬 영구 저장)
        self._client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self._doc_embed_fn,
        )

    def is_built(self) -> bool:
        """인덱스가 이미 완전히 빌드되었는지 확인"""
        # 개역한글 성경의 총 구절 수는 약 31,102절입니다.
        return self._collection.count() > 31000

    def build_index(self, engine: BibleEngine = None):
        """
        전체 성경 구절 임베딩을 생성하고 ChromaDB에 저장합니다.
        가장 최신 방식을 사용하여 빌드합니다.
        """
        if engine is None:
            engine = BibleEngine()

        all_verses = engine.get_all_verses_with_ids()
        total = len(all_verses)

        if self._collection.count() >= total:
            print("ℹ️  벡터 인덱스가 이미 존재합니다. 스킵합니다.")
            return

        print("🧠 벡터 인덱스 빌드를 시작합니다. (Google GenAI SDK 사용)")
        print(f"   📜 총 {total}개 구절을 임베딩합니다. 최초 1회만 진행되며, 완료 후 영구 유지됩니다.")

        # 이미 추가된 데이터 수 확인하여 이어서 진행
        start_idx = self._collection.count()
        if start_idx > 0:
            print(f"   🔄 중단된 지점({start_idx})부터 이어서 빌드를 진행합니다.")

        # 한 번에 200개씩 대량으로 보내서 초고속 처리 (유료 API 한도)
        BATCH_SIZE = 200
        start_time = time.time()

        # 배치 처리 (200개씩)
        for i in range(start_idx, total, BATCH_SIZE):
            batch = all_verses[i : i + BATCH_SIZE]
            batch_num = (i - start_idx) // BATCH_SIZE + 1
            total_batches = (total - start_idx + BATCH_SIZE - 1) // BATCH_SIZE

            texts = [v["text"] for v in batch]
            ids = [str(v["id"]) for v in batch]
            metadatas = [
                {
                    "book": v["book"],
                    "chapter": v["chapter"],
                    "verse": v["verse"],
                    "reference": f"{v['book']} {v['chapter']}:{v['verse']}",
                }
                for v in batch
            ]

            # 임베딩 작업 실행 및 저장 (내부적으로 지수 백오프 재시도)
            self._collection.add(
                ids=ids,
                documents=texts,
                metadatas=metadatas,
            )

            progress = min(i + BATCH_SIZE, total)
            pct = progress / total * 100
            elapsed = time.time() - start_time
            rate = (progress - start_idx) / elapsed if elapsed > 0 else 0
            eta = (total - progress) / rate if rate > 0 else 0

            print(
                f"   [배치 {batch_num}/{total_batches}] 누적 {progress}/{total} ({pct:.1f}%) "
                f"| ⏱ {elapsed:.1f}초 경과 | 🚀 속도: {rate:.0f}절/초 | 예상 잔여: {eta:.0f}초",
                end="\r",
            )

            # 유료 티어의 경우 아주 짧은 휴식(0.1초)만으로도 충분함
            time.sleep(0.1)

        elapsed_total = time.time() - start_time
        print(f"\n✅ 벡터 인덱스 초고속 빌드 완료! ({self._collection.count()}개, {elapsed_total:.0f}초 소요)")

    def search_similar(self, query: str, n: int = 5) -> list[dict]:
        """사용자 입력과 유사한 성경 구절 검색"""
        if not self.is_built():
            raise RuntimeError("벡터 인덱스가 빌드되지 않았습니다.")

        # 쿼리용 임베딩 생성 (RETRIEVAL_QUERY 타스크 사용)
        query_embeddings = self._query_embed_fn([query])

        results = self._collection.query(
            query_embeddings=query_embeddings,
            n_results=n,
            include=["documents", "metadatas", "distances"],
        )

        verses = []
        for i in range(len(results["ids"][0])):
            meta = results["metadatas"][0][i]
            verses.append(
                {
                    "book": meta["book"],
                    "chapter": meta["chapter"],
                    "verse": meta["verse"],
                    "text": results["documents"][0][i],
                    "reference": meta["reference"],
                    "distance": results["distances"][0][i],
                }
            )

        return verses
