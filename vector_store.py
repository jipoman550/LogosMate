# -*- coding: utf-8 -*-
"""
vector_store.py - ChromaDB 벡터 저장소
성경 구절을 Gemini 임베딩으로 벡터화하여 의미 검색을 지원합니다.
"""

import os
import time
from pathlib import Path

import chromadb
import google.generativeai as genai
from chromadb import Documents, EmbeddingFunction, Embeddings
from dotenv import load_dotenv

from bible_engine import BibleEngine

load_dotenv()

BASE_DIR = Path(__file__).parent
CHROMA_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "bible_verses"
GEMINI_EMBEDDING_MODEL = "models/text-embedding-004"


class GeminiEmbeddingFunction(EmbeddingFunction):
    """Gemini API 기반 임베딩 함수 (ChromaDB 호환)"""

    def __init__(self, task_type: str = "retrieval_document"):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY가 설정되지 않았습니다.\n"
                ".env 파일에 GEMINI_API_KEY=your_key를 추가하세요."
            )
        genai.configure(api_key=api_key)
        self._task_type = task_type

    def __call__(self, input: Documents) -> Embeddings:
        """텍스트 리스트를 임베딩 벡터 리스트로 변환"""
        retry_count = 0
        max_retries = 5

        while retry_count < max_retries:
            try:
                result = genai.embed_content(
                    model=GEMINI_EMBEDDING_MODEL,
                    content=input,
                    task_type=self._task_type,
                )
                return result["embedding"]
            except Exception as e:
                retry_count += 1
                if retry_count >= max_retries:
                    raise RuntimeError(f"Gemini 임베딩 API 호출 실패 (재시도 {max_retries}회 초과): {e}")
                wait = 2 ** retry_count
                print(f"   ⏳ API 오류 발생, {wait}초 후 재시도... ({retry_count}/{max_retries})")
                time.sleep(wait)


class VectorStore:
    """ChromaDB 기반 성경 구절 벡터 저장소 (Gemini 임베딩)"""

    def __init__(self):
        # 문서 저장용 (retrieval_document)
        self._doc_embed_fn = GeminiEmbeddingFunction(task_type="retrieval_document")
        # 쿼리 검색용 (retrieval_query)
        self._query_embed_fn = GeminiEmbeddingFunction(task_type="retrieval_query")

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
        Gemini API를 사용하여 100개씩 배치 처리합니다.
        최초 1회만 실행하면 됩니다. (약 31,000+ 구절)
        """
        if engine is None:
            engine = BibleEngine()

        all_verses = engine.get_all_verses_with_ids()
        total = len(all_verses)

        if self._collection.count() >= total:
            print("ℹ️  벡터 인덱스가 이미 존재합니다. 스킵합니다.")
            return

        print("🧠 벡터 인덱스 빌드를 시작합니다. (Gemini API 임베딩 사용)")
        print(f"   📜 총 {total}개 구절을 임베딩합니다.")

        # 이미 추가된 데이터 수 확인하여 이어서 진행
        start_idx = self._collection.count()
        if start_idx > 0:
            print(f"   🔄 중단된 지점({start_idx})부터 이어서 빌드를 진행합니다.")

        BATCH_SIZE = 100
        total_batches = (total - start_idx + BATCH_SIZE - 1) // BATCH_SIZE
        start_time = time.time()

        # 배치 처리 (100개씩)
        for i in range(start_idx, total, BATCH_SIZE):
            batch = all_verses[i : i + BATCH_SIZE]
            batch_num = (i - start_idx) // BATCH_SIZE + 1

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

            # Gemini API로 임베딩 생성 후 ChromaDB에 저장
            # embedding_function이 자동으로 호출됨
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
                f"   [{batch_num}/{total_batches}] {progress}/{total} ({pct:.1f}%) "
                f"| ⏱ {elapsed:.0f}s | 🚀 {rate:.0f}절/s | ETA {eta:.0f}s",
                end="\r",
            )

            # API 속도 제한 방지를 위한 짧은 대기
            time.sleep(0.5)

        elapsed_total = time.time() - start_time
        print(f"\n✅ 벡터 인덱스 빌드 완료! ({self._collection.count()}개, {elapsed_total:.0f}초 소요)")

    def search_similar(self, query: str, n: int = 5) -> list[dict]:
        """
        사용자 입력과 의미적으로 유사한 성경 구절을 검색합니다.

        Args:
            query: 사용자 입력 텍스트
            n: 반환할 구절 수

        Returns:
            [{'book': str, 'chapter': int, 'verse': int, 'text': str,
              'reference': str, 'distance': float}, ...]
        """
        if not self.is_built():
            raise RuntimeError("벡터 인덱스가 빌드되지 않았습니다. build_index()를 먼저 실행하세요.")

        # 쿼리용 임베딩 함수로 임시 교체하여 검색
        query_embedding = self._query_embed_fn([query])

        results = self._collection.query(
            query_embeddings=query_embedding,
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
