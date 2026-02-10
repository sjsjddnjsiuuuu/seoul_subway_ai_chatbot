# backend/app/util_parse.py
from __future__ import annotations

import re
from typing import Optional, Tuple

def normalize_station(text: str) -> str:
    s = text.strip().replace(" ", "")
    s = re.sub(r"(지하철)?역$", "", s)
    return s

def extract_station(text: str) -> Optional[str]:
    m = re.search(r"([가-힣A-Za-z0-9]+)\s*역", text)
    if m:
        return normalize_station(m.group(1))
    m2 = re.search(r"([가-힣]{2,10})", text)
    if m2:
        return normalize_station(m2.group(1))
    return None

def extract_segment(text: str) -> Optional[Tuple[str, str]]:
    compact = text.replace(" ", "")
    m = re.search(r"([가-힣A-Za-z0-9]+)에서([가-힣A-Za-z0-9]+)(?:로|으로)?가", compact)
    if not m:
        return None
    return normalize_station(m.group(1)), normalize_station(m.group(2))

def detect_intent(text: str) -> str:
    t = text.replace(" ", "")

    if "에서" in t and ("가" in t) and any(k in t for k in ["언제", "도착", "전철", "열차", "오는", "와"]):
        return "arrival"

    if any(k in t for k in ["화장실", "엘리베이터", "에스컬레이터", "atm", "ATM", "수유실", "물품보관", "보관함", "편의시설"]):
        return "facility"

    if any(k in t for k in ["시간표", "첫차", "막차"]):
        return "timetable"

    if any(k in t for k in ["언제와", "언제 와", "도착", "출발", "다음 열차", "전철 언제"]):
        return "arrival"

    return "unknown"

def detect_facility_type(text: str) -> str:
    t = text.replace(" ", "")
    if "화장실" in t:
        return "화장실"
    if "엘리베이터" in t:
        return "엘리베이터"
    if "에스컬레이터" in t:
        return "에스컬레이터"
    if "수유실" in t:
        return "수유실"
    if "atm" in t.lower():
        return "ATM"
    if "보관함" in t or "물품보관" in t:
        return "물품보관함"
    return "화장실"

def detect_day_type(text: str) -> str:
    t = text.replace(" ", "")
    if any(k in t for k in ["주말", "토", "일", "휴일"]):
        return "주말"
    return "평일"

def detect_direction(text: str) -> str:
    t = text.replace(" ", "")
    if "하행" in t or "내려" in t:
        return "하행"
    if "외선" in t:
        return "외선"
    if "내선" in t:
        return "내선"
    return "상행"

def wants_first_last(text: str) -> str:
    t = text.replace(" ", "")
    if "첫차" in t:
        return "first"
    if "막차" in t:
        return "last"
    return "list"
