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
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from dotenv import load_dotenv

from bible_engine import BibleEngine

load_dotenv()

BASE_DIR = Path(__file__).parent
CHROMA_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "bible_verses"


class VectorStore:
    """ChromaDB 기반 성경 구절 벡터 저장소 (Gemini 임베딩)"""

    def __init__(self):
        # ONNX 기반 기본 임베딩 (완전 오프라인, 무료)
        self._embed_fn = DefaultEmbeddingFunction()

        # ChromaDB 클라이언트 초기화 (로컬 영구 저장)
        self._client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self._embed_fn,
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

        print("🧠 벡터 인덱스 빌드를 시작합니다. (로컬 ONNX 모델 사용)")
        print(f"   📜 총 {total}개 구절을 임베딩합니다. 최초 1회만 진행되며, 완전 오프라인 및 로컬환경에서 안전하게 진행됩니다.")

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

            # 임베딩 작업 실행 및 저장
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

        elapsed_total = time.time() - start_time
        print(f"\n✅ 벡터 인덱스 초고속 빌드 완료! ({self._collection.count()}개, {elapsed_total:.0f}초 소요)")

    def search_similar(self, query: str, n: int = 5) -> list[dict]:
        """사용자 입력과 유사한 성경 구절 검색"""
        if not self.is_built():
            raise RuntimeError("벡터 인덱스가 빌드되지 않았습니다.")

        # 쿼리용 임베딩 생성
        query_embeddings = self._embed_fn([query])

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
