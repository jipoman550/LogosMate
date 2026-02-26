# -*- coding: utf-8 -*-
"""
book_names.py - 성경 책 이름 매핑 모듈
영문 ↔ 한글 이름, 약어 지원
"""

# 영문 → 한글 매핑 (구약 39권 + 신약 27권 = 66권)
EN_TO_KO = {
    # ── 구약 (Old Testament) ──
    "Genesis": "창세기",
    "Exodus": "출애굽기",
    "Leviticus": "레위기",
    "Numbers": "민수기",
    "Deuteronomy": "신명기",
    "Joshua": "여호수아",
    "Judges": "사사기",
    "Ruth": "룻기",
    "1 Samuel": "사무엘상",
    "2 Samuel": "사무엘하",
    "1 Kings": "열왕기상",
    "2 Kings": "열왕기하",
    "1 Chronicles": "역대상",
    "2 Chronicles": "역대하",
    "Ezra": "에스라",
    "Nehemiah": "느헤미야",
    "Esther": "에스더",
    "Job": "욥기",
    "Psalms": "시편",
    "Proverbs": "잠언",
    "Ecclesiastes": "전도서",
    "Song of Solomon": "아가",
    "Isaiah": "이사야",
    "Jeremiah": "예레미야",
    "Lamentations": "예레미야애가",
    "Ezekiel": "에스겔",
    "Daniel": "다니엘",
    "Hosea": "호세아",
    "Joel": "요엘",
    "Amos": "아모스",
    "Obadiah": "오바댜",
    "Jonah": "요나",
    "Micah": "미가",
    "Nahum": "나훔",
    "Habakkuk": "하박국",
    "Zephaniah": "스바냐",
    "Haggai": "학개",
    "Zechariah": "스가랴",
    "Malachi": "말라기",
    # ── 신약 (New Testament) ──
    "Matthew": "마태복음",
    "Mark": "마가복음",
    "Luke": "누가복음",
    "John": "요한복음",
    "Acts": "사도행전",
    "Romans": "로마서",
    "1 Corinthians": "고린도전서",
    "2 Corinthians": "고린도후서",
    "Galatians": "갈라디아서",
    "Ephesians": "에베소서",
    "Philippians": "빌립보서",
    "Colossians": "골로새서",
    "1 Thessalonians": "데살로니가전서",
    "2 Thessalonians": "데살로니가후서",
    "1 Timothy": "디모데전서",
    "2 Timothy": "디모데후서",
    "Titus": "디도서",
    "Philemon": "빌레몬서",
    "Hebrews": "히브리서",
    "James": "야고보서",
    "1 Peter": "베드로전서",
    "2 Peter": "베드로후서",
    "1 John": "요한일서",
    "2 John": "요한이서",
    "3 John": "요한삼서",
    "Jude": "유다서",
    "Revelation": "요한계시록",
}

# 한글 → 영문 역매핑
KO_TO_EN = {v: k for k, v in EN_TO_KO.items()}

# 한글 약어 → 정식 한글 이름
ABBR_TO_FULL = {
    # 구약
    "창": "창세기", "출": "출애굽기", "레": "레위기", "민": "민수기",
    "신": "신명기", "수": "여호수아", "삿": "사사기", "룻": "룻기",
    "삼상": "사무엘상", "삼하": "사무엘하", "왕상": "열왕기상", "왕하": "열왕기하",
    "대상": "역대상", "대하": "역대하", "스": "에스라", "느": "느헤미야",
    "에": "에스더", "욥": "욥기", "시": "시편", "잠": "잠언",
    "전": "전도서", "아": "아가", "사": "이사야", "렘": "예레미야",
    "애": "예레미야애가", "겔": "에스겔", "단": "다니엘", "호": "호세아",
    "욜": "요엘", "암": "아모스", "옵": "오바댜", "욘": "요나",
    "미": "미가", "나": "나훔", "합": "하박국", "습": "스바냐",
    "학": "학개", "슥": "스가랴", "말": "말라기",
    # 신약
    "마": "마태복음", "막": "마가복음", "눅": "누가복음", "요": "요한복음",
    "행": "사도행전", "롬": "로마서", "고전": "고린도전서", "고후": "고린도후서",
    "갈": "갈라디아서", "엡": "에베소서", "빌": "빌립보서", "골": "골로새서",
    "살전": "데살로니가전서", "살후": "데살로니가후서",
    "딤전": "디모데전서", "딤후": "디모데후서",
    "딛": "디도서", "몬": "빌레몬서", "히": "히브리서", "약": "야고보서",
    "벧전": "베드로전서", "벧후": "베드로후서",
    "요일": "요한일서", "요이": "요한이서", "요삼": "요한삼서",
    "유": "유다서", "계": "요한계시록",
}

# 구약 / 신약 분류
OLD_TESTAMENT = list(EN_TO_KO.values())[:39]
NEW_TESTAMENT = list(EN_TO_KO.values())[39:]


def resolve_book_name(name: str) -> str | None:
    """
    사용자 입력(약어 또는 정식 이름)을 정식 한글 이름으로 변환.
    찾을 수 없으면 None 반환.
    """
    name = name.strip()
    # 정식 한글 이름인 경우
    if name in KO_TO_EN:
        return name
    # 약어인 경우
    if name in ABBR_TO_FULL:
        return ABBR_TO_FULL[name]
    # 영문 이름인 경우
    if name in EN_TO_KO:
        return EN_TO_KO[name]
    return None


def get_testament(book_name_ko: str) -> str:
    """구약/신약 분류 반환"""
    if book_name_ko in OLD_TESTAMENT:
        return "구약"
    elif book_name_ko in NEW_TESTAMENT:
        return "신약"
    return "알 수 없음"
