# 📜 LogosMate

> *"일상의 무게를 말씀의 중력으로 이겨내다."*

AI 기반 성경 상담 도우미입니다. 사용자의 감정과 상황을 성경적 맥락으로 연결하여,
단순한 정보 전달을 넘어 영적인 위로와 통찰을 제공합니다.

---

## ✨ 주요 기능

| 기능 | 설명 |
|------|------|
| **📖 성경 검색** | 키워드·구절·장 단위로 개역한글(KRV) 성경 검색 |
| **🧠 RAG 상담** | 로컬 ONNX 임베딩 검색 + Gemini API 기반 AI 성경 상담 |
| **💬 대화 기억** | 이전 대화를 기억하여 연속성 있는 상담 제공 |
| **🔍 FTS5 검색** | SQLite FTS5 전문 검색 인덱스 기반 고속 키워드 검색 |

---

## 📁 프로젝트 구조

```
LogosMate/
├── main.py               # 앱 진입점 (DB·벡터 인덱스 초기화 및 CLI 실행)
├── cli.py                # Rich 기반 터미널 UI
├── bible_engine.py       # SQLite3 성경 데이터 조회 엔진
├── vector_store.py       # ChromaDB 벡터 저장소 (로컬 ONNX 임베딩)
├── rag_engine.py         # RAG 기반 상담 응답 생성 엔진 (google.genai, gemini-2.5-flash)
├── conversation_store.py # 대화 기록 관리
├── book_names.py         # 성경 책 이름 매핑 (한글/영문/약어)
├── db_migrator.py        # KRV JSON → SQLite3 마이그레이션
├── requirements.txt      # Python 의존성 목록
├── .env.example          # 환경 변수 템플릿
├── data/
│   └── kor/
│       └── krv.json      # 개역한글 성경 원본 데이터
└── PROJECT_PLAN.md       # 프로젝트 기획 문서
```

---

## 🚀 설치 및 실행

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정

```bash
cp .env.example .env
```

`.env` 파일을 열어 Gemini API 키를 설정합니다:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

> 💡 API 키는 [Google AI Studio](https://aistudio.google.com/app/apikey)에서 발급받을 수 있습니다.

### 3. 실행

```bash
python3 main.py
```

> 최초 실행 시 자동으로 DB 마이그레이션 및 벡터 인덱스 빌드가 진행됩니다.
> 벡터 인덱스 빌드 시 로컬 ONNX 임베딩 모델을 사용하여 31,000여 개 구절을 자동 처리합니다. (완전 오프라인)

---

## 💬 사용법

### 명령어

| 명령어 | 설명 | 예시 |
|--------|------|------|
| `/찾기 [키워드]` | 키워드로 성경 검색 | `/찾기 사랑` |
| `/구절 [책] [장]:[절]` | 특정 구절 조회 | `/구절 창세기 1:1` |
| `/장 [책] [장]` | 장 전체 보기 | `/장 요한복음 3` |
| `/목록` | 성경 책 목록 (66권) | `/목록` |
| `/초기화` | 대화 기록 초기화 | `/초기화` |
| `/도움` | 명령어 도움말 표시 | `/도움` |
| `/종료` | 프로그램 종료 | `/종료` |

### AI 상담 (자유 대화)

명령어 없이 자유롭게 대화하면 AI 성경 상담사가 응답합니다:

```
🙏 > 요즘 너무 힘들고 지쳐요
🙏 > 감사하는 마음을 갖고 싶어
🙏 > 취업이 안 돼서 걱정이에요
```

---

## 🏗️ 기술 스택

- **Python 3.10+**
- **SQLite3 + FTS5** — 성경 데이터 저장 및 전문 검색
- **ChromaDB** — 벡터 유사도 검색 (HNSW + Cosine) 및 로컬 ONNX 임베딩(all-MiniLM-L6-v2)
- **Gemini API** (`gemini-2.5-flash`) — 최신 `google.genai` SDK 연동 RAG 성경 상담 생성
- **Rich** — 터미널 UI (Panel, Table, Markdown 렌더링)

---

## 📌 개발 단계

- [x] **Phase 1** — DB 마이그레이션, 성경 검색 엔진, CLI 인터페이스
- [x] **Phase 2** — RAG 상담 (로컬 의미 검색 + Gemini LLM 생성), 대화 기록
- [ ] **Phase 3** — 오늘의 말씀, 기도 제목 자동 생성, 다중 성경 버전 지원

---

## 📝 변경 이력

### v1.2.1 (2026-03-01)
- 🔄 생성 모델 변경: `gemini-2.0-flash-lite` → `gemini-2.5-flash` (무료 티어 Quota 정책 변경 대응)

### v1.2.0 (2026-02-27)
- 🔄 강력한 오프라인 환경을 위해 로컬 임베딩 적용: ChromaDB 기본 **ONNX 모델** 적용 (API 한도 의존 탈피)
- ✨ 최신 생성 AI SDK 적용: `google.genai` SDK 적용 및 `gemini-2.5-flash` 모델 연결
- ⚡ 벡터 저장소 로컬 최적화: 완전 오프라인 임베딩으로 배치 사이즈 **200개** 단위 초고속 처리 변경

### v1.1.0 (2026-02-26)
- 🔄 임베딩 엔진 변경: `sentence-transformers` (로컬) → **Gemini API** (`text-embedding-004`)
- ⚡ 배치 처리 최적화: 1000개 → **100개** 단위 배치 (API 호환성 향상)
- 📊 빌드 진행률 표시 개선: 경과 시간, 처리 속도, 예상 잔여 시간(ETA) 표시
- 🔁 API 오류 시 최대 5회 지수 백오프(exponential backoff) 재시도 로직 추가
- 🔍 검색 시 `retrieval_query` / 저장 시 `retrieval_document` task type 분리로 검색 품질 향상
- 📝 README.md 추가
- 🗂️ Git 버전 관리 시작

### v1.0.0
- 초기 릴리스
- Phase 1: Bible Engine, Smart Search, CLI Interface
- Phase 2: RAG 상담, 페르소나 시스템 프롬프트, 대화 기록 저장

---

## 📜 라이선스

이 프로젝트는 개인 학습 및 영적 성장을 위해 제작되었습니다.
