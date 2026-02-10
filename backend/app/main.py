from __future__ import annotations

import re, hashlib
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .tools import tool_arrival, tool_facility, tool_timetable
from .cache_repo import get_cache, upsert_cache

load_dotenv()

app = FastAPI(title="Seoul Subway AI Chatbot", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

def normalize_station(text: str) -> str:
    s = text.strip().replace(" ", "")
    s = re.sub(r"(지하철)?역$", "", s)
    return s

def extract_station(text: str) -> Optional[str]:
    m = re.search(r"([가-힣A-Za-z0-9]+)\s*역", text)
    if m: return normalize_station(m.group(1))
    m2 = re.search(r"([가-힣]{2,10})", text)
    if m2: return normalize_station(m2.group(1))
    return None

def extract_segment(text: str) -> Optional[Tuple[str, str]]:
    compact = text.replace(" ", "")
    m = re.search(r"([가-힣A-Za-z0-9]+)에서([가-힣A-Za-z0-9]+)(?:로|으로)?가", compact)
    if not m: return None
    return normalize_station(m.group(1)), normalize_station(m.group(2))

def detect_intent(text: str) -> str:
    t = text.replace(" ", "")
    if "에서" in t and "가" in t and any(k in t for k in ["언제","전철","열차","와","오는","도착"]):
        return "arrival"
    if any(k in t for k in ["화장실","엘리베이터","에스컬레이터","atm","ATM","수유실","보관함","물품보관","편의시설"]):
        return "facility"
    if any(k in t for k in ["시간표","막차","첫차"]):
        return "timetable"
    if any(k in t for k in ["다음","도착","전철","열차","언제와","언제 와"]):
        return "arrival"
    return "unknown"

def detect_facility_type(text: str) -> str:
    t = text.replace(" ", "")
    if "화장실" in t: return "화장실"
    if "엘리베이터" in t: return "엘리베이터"
    if "에스컬레이터" in t: return "에스컬레이터"
    if "수유실" in t: return "수유실"
    if "atm" in t.lower(): return "ATM"
    if "보관함" in t or "물품보관" in t: return "물품보관함"
    return "화장실"

def detect_day_type(text: str) -> str:
    t = text.replace(" ", "")
    return "주말" if any(k in t for k in ["주말","토","일","휴일"]) else "평일"

def detect_direction(text: str) -> str:
    t = text.replace(" ", "")
    if "하행" in t or "내려" in t: return "하행"
    if "외선" in t: return "외선"
    if "내선" in t: return "내선"
    return "상행"

def qkey(intent: str, slots: Dict[str, Any], user_text: str) -> str:
    base = f"{intent}|{slots}|{user_text.strip()}"
    return hashlib.sha1(base.encode("utf-8")).hexdigest()

def format_arrival(items: List[Dict[str, Any]], station: str) -> str:
    if not items: return f"{station}역 도착정보가 없어요."
    lines = []
    for it in items[:5]:
        lines.append(f"- {it.get('line','')} · {it.get('direction','')}\n  {it.get('message','')}\n  현재 위치: {it.get('current','')}".strip())
    return f"{station}역 실시간 도착정보\n" + "\n".join(lines)

def normalize_facility(raw: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for it in raw or []:
        out.append({
            "floor": it.get("stnFlr") or "",
            "entrance": it.get("vcntEntrcNo") or "",
            "loc": it.get("dtlPstn") or "",
            "info": it.get("rstrmInfo") or it.get("oprtngSitu") or "",
        })
    return out

def format_facility(station: str, facility_type: str, items: List[Dict[str, Any]], api_error: Optional[str]) -> str:
    if api_error:
        return f"{station}역 {facility_type} 조회 실패 (공공데이터 서버 지연/장애 가능).\n잠시 후 다시 시도해줘."
    if not items:
        return f"{station}역 {facility_type} 정보가 없어요."
    lines = []
    for it in items[:5]:
        parts = []
        if it.get("floor"): parts.append(f"층 {it['floor']}")
        if it.get("entrance"): parts.append(f"출구 {it['entrance']}")
        if it.get("loc"): parts.append(f"위치 {it['loc']}")
        if it.get("info"): parts.append(f"설명 {it['info']}")
        lines.append("- " + " | ".join(parts))
    return f"{station}역 {facility_type} 안내\n" + "\n".join(lines)

def normalize_timetable(raw: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for it in raw or []:
        out.append({
            "towards": it.get("arvlStnNm") or "",
            "time": it.get("dptreTm") or "",
            "note": f"열차 {it.get('trainno')}" if it.get("trainno") else "",
        })
    return out

def format_timetable(station: str, day_type: str, direction: str, lineNm: Optional[str], items: List[Dict[str, Any]]) -> str:
    if not items: return f"{station}역 시간표 데이터가 없어요."
    line_text = f"{lineNm} " if lineNm else ""
    lines = [f"- {it.get('towards','-')} | {it.get('time','-')} {it.get('note','')}".strip() for it in items[:10]]
    return f"{station}역 {line_text}시간표 ({day_type}/{direction})\n" + "\n".join(lines)

@app.get("/myp/health")
def health():
    return {"ok": True}

@app.post("/myp/chat")
async def chat(req: ChatRequest):
    user_text = req.message.strip()
    intent = detect_intent(user_text)

    slots: Dict[str, Any] = {}
    seg = None
    if intent == "arrival":
        seg = extract_segment(user_text)
        if seg:
            origin, dest = seg
            slots = {"station_name": origin, "origin": origin, "dest": dest}
        else:
            slots = {"station_name": extract_station(user_text) or ""}
    elif intent == "facility":
        slots = {"station_name": extract_station(user_text) or "", "facility_type": detect_facility_type(user_text)}
    elif intent == "timetable":
        slots = {"station_name": extract_station(user_text) or "", "day_type": detect_day_type(user_text), "direction": detect_direction(user_text)}

    if intent in ["arrival","facility","timetable"] and not slots.get("station_name"):
        return {"intent": intent, "answer": "역 이름을 포함해서 질문해줘. 예) 사당역 화장실 어디 있어?", "tool_used": [], "data": {}}

    key = qkey(intent, slots, user_text)
    cached = get_cache(key)
    if cached:
        return {"intent": cached["intent"], "answer": cached["answer"], "tool_used": ["cache"], "data": cached.get("data_json") or {}}

    if intent == "arrival":
        res = await tool_arrival({"station_name": slots["station_name"]})
        if res.get("error"):
            return {"intent":"arrival","answer":f"도착정보 조회 실패: {res['error']}", "tool_used":["arrival"], "data":{"station":slots["station_name"],"items":[]}}
        answer = format_arrival(res.get("items") or [], res.get("station") or slots["station_name"])
        upsert_cache(key, intent, slots, answer, res, source="api")
        return {"intent":"arrival","answer":answer,"tool_used":["arrival"],"data":res}

    if intent == "facility":
        res = await tool_facility({"station_name": slots["station_name"], "facility_type": slots["facility_type"]})
        api_error = res.get("error")
        items = normalize_facility(res.get("items") or [])
        answer = format_facility(res.get("station") or slots["station_name"], slots["facility_type"], items, api_error)
        data = {"station": res.get("station") or slots["station_name"], "facility_type": slots["facility_type"], "items": items}
        upsert_cache(key, intent, slots, answer, data, source="api")
        return {"intent":"facility","answer":answer,"tool_used":["facility"],"data":data}

    if intent == "timetable":
        res = await tool_timetable({"station_name": slots["station_name"], "day_type": slots["day_type"], "direction": slots["direction"]})
        items = normalize_timetable(res.get("items") or [])
        answer = format_timetable(res.get("station") or slots["station_name"], slots["day_type"], slots["direction"], res.get("lineNm"), items)
        data = {"station": res.get("station") or slots["station_name"], "day_type": slots["day_type"], "direction": slots["direction"], "lineNm": res.get("lineNm"), "items": items}
        upsert_cache(key, intent, slots, answer, data, source="api")
        return {"intent":"timetable","answer":answer,"tool_used":["timetable"],"data":data}

    return {"intent":"unknown","answer":"예) 홍대입구역 다음 열차 언제 와? / 사당역 화장실 어디 있어? / 서울역 막차 몇 시야?","tool_used":[],"data":{}}
