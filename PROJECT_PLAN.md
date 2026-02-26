# 📜 LogosMate: Project Comprehensive Specification

## 1. 프로젝트 비전

> "일상의 무게를 말씀의 중력으로 이겨내다." (Antigravity에서 영감을 얻음)
> 사용자의 감정과 상황을 성경적 맥락(Context)으로 연결하여, 단순한 정보 전달을 넘어 영적인 위로와 통찰을 주는 AI 동반자.

---

## 2. 핵심 기능 (Feature Set)

### 🟢 Phase 1: 기반 구축 (The Foundation)

* **Bible Engine:** 개역한글(KRV) 데이터를 SQLite3로 관리 및 고속 검색.
* **Smart Search:** 단순 키워드 매칭을 넘어선 "장/절" 직접 이동 및 키워드 필터링.
* **CLI Interface:** 터미널 환경에서 우선적으로 대화할 수 있는 기본 UI.

### 🟡 Phase 2: 지능형 대화 (Intelligence - RAG)

* **Semantic Retrieval:** "취업이 안 돼서 힘들어" 같은 문장을 분석해 '인내', '소망' 관련 구절 자동 추출.
* **Spiritual Persona:** 따뜻하고 지혜로운 성경 상담가 페르소나 주입.
* **Context Awareness:** 이전 대화 내용을 기억하여 연속성 있는 상담 제공.

### 🔴 Phase 3: 사용자 경험 고도화 (Advanced UX)

* **Daily Bread:** 매일 아침 사용자의 상황에 맞는 '오늘의 말씀' 푸시/출력.
* **Prayer Journal:** 상담 내용을 바탕으로 개인 기도 제목 자동 생성 및 저장.
* **Multi-Version:** 추후 영어 성경(KJV) 등과 대조 기능 추가.

---

## 3. 시스템 아키텍처 (Architecture)

* **User Input:** 터미널 또는 안티그래비티 챗 창을 통한 입력.
* **Processing Unit (Python):** * **Analyzer:** 사용자의 의도(Intent) 파악.
* **Retriever:** DB에서 가장 적합한 성경 구절 3~5개 추출.
* **Augmenter:** 질문 + 성구 + 페르소나를 조합해 프롬프트 생성.


* **Storage:** * `LogosMate.db` (성경 데이터 + 사용자 대화 로그).

---

## 4. 기술적 제약 및 원칙 (Constraints)

* **Lightweight:** 임베디드 환경에서도 돌아갈 수 있을 만큼 가볍고 효율적인 코드 지향 (42 Gyeongsan 정신).
* **Accuracy:** 성경 구절 인용 시 반드시 장/절 정보를 정확히 표기.
* **Privacy:** 사용자의 고민 상담 내용은 로컬 DB에만 저장하여 보안 유지.

---

## 5. 단계별 할 일 목록 (To-Do List)

| 우선순위 | 작업 항목 | 세부 내용 | 상태 |
| --- | --- | --- | --- |
| **P0** | **DB 마이그레이션** | `krv.json` -> `LogosMate.db` 변환 | 완료 |
| **P0** | **기본 검색기** | 특정 장/절 및 키워드로 성경을 조회하는 함수 구현 | 완료 |
| **P1** | **RAG 프로토타입** | LangChain 또는 단순 Prompt를 활용한 상담 로직 구축 | 완료 |
| **P1** | **페르소나 설계** | AI의 말투와 답변 원칙(System Prompt) 정의 | 완료 |
| **P2** | **대화 로그 저장** | 사용자 대화 내용을 DB에 저장하여 문맥 유지 | 완료 |
