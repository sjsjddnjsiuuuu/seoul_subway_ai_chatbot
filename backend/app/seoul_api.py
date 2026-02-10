from __future__ import annotations
import os
from typing import Any, Dict, List
import httpx

async def fetch_arrival(station_name: str) -> Dict[str, Any]:
    key = os.getenv("SEOUL_OPENAPI_KEY", "").strip()
    if not key:
        return {"error": "SEOUL_OPENAPI_KEY 미설정"}
    url = f"http://swopenapi.seoul.go.kr/api/subway/{key}/json/realtimeStationArrival/0/10/{station_name}"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
        rows = data.get("realtimeArrivalList") or []
        items: List[Dict[str, Any]] = []
        for row in rows:
            items.append({
                "line": (row.get("trainLineNm") or "").strip(),
                "direction": (row.get("updnLine") or row.get("bstatnNm") or "").strip(),
                "message": (row.get("arvlMsg2") or row.get("arvlMsg3") or "").strip(),
                "current": (row.get("arvlMsg3") or row.get("statnNm") or "").strip(),
            })
        return {"station": station_name, "items": items}
    except Exception as e:
        return {"error": str(e)}

FACILITY_ENDPOINTS = {
    "화장실": "getFcRstrm",
    "엘리베이터": "getFcElvtr",
    "에스컬레이터": "getFcEsctr",
    "ATM": "getFcAtm",
    "수유실": "getFcNrsrm",
    "물품보관함": "getFcLckr",
}

async def fetch_facility(station_name: str, facility_type: str) -> Dict[str, Any]:
    key = os.getenv("DATA_GO_SERVICE_KEY", "").strip()
    if not key:
        return {"error": "DATA_GO_SERVICE_KEY 미설정"}
    ep = FACILITY_ENDPOINTS.get(facility_type, "getFcRstrm")
    base = f"http://apis.data.go.kr/B553766/facility/{ep}"
    params = {"serviceKey": key, "dataType": "JSON", "numOfRows": 50, "pageNo": 1, "stnNm": station_name}
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            r = await client.get(base, params=params)
            r.raise_for_status()
            data = r.json()
        body = (data.get("response") or {}).get("body") or {}
        items_container = body.get("items") or {}
        raw = items_container.get("item") or []
        if isinstance(raw, dict):
            raw = [raw]
        return {"station": station_name, "facility_type": facility_type, "items": raw}
    except Exception as e:
        return {"error": str(e)}

async def fetch_timetable(station_name: str, day_type: str, direction: str) -> Dict[str, Any]:
    key = os.getenv("DATA_GO_SERVICE_KEY", "").strip()
    if not key:
        return {"error": "DATA_GO_SERVICE_KEY 미설정"}
    url = "http://apis.data.go.kr/B553766/schedule/getTrainSch"
    wkndSe = "평일" if day_type == "평일" else "주말"
    upbdnbSe = direction
    tmprTmtblYn = "N"
    candidate_lines = [f"{i}호선" for i in range(1, 10)]
    async with httpx.AsyncClient(timeout=25) as client:
        for lineNm in candidate_lines:
            params = {
                "serviceKey": key, "dataType": "JSON", "numOfRows": 30, "pageNo": 1,
                "tmprTmtblYn": tmprTmtblYn, "upbdnbSe": upbdnbSe, "wkndSe": wkndSe,
                "lineNm": lineNm, "stnNm": station_name,
            }
            try:
                r = await client.get(url, params=params)
                r.raise_for_status()
                data = r.json()
                body = (data.get("response") or {}).get("body") or {}
                items_container = body.get("items") or {}
                raw = items_container.get("item") or []
                if isinstance(raw, dict):
                    raw = [raw]
                if raw:
                    return {"station": station_name, "day_type": day_type, "direction": direction, "lineNm": lineNm, "items": raw}
            except Exception:
                continue
    return {"station": station_name, "day_type": day_type, "direction": direction, "lineNm": None, "items": []}
