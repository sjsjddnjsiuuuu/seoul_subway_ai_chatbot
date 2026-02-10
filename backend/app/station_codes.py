# backend/app/station_codes.py
from __future__ import annotations

def normalize_station_name(name: str) -> str:
    return name.strip().replace(" ", "").replace("역", "")

# ⚠️ stnCd는 데이터 소스/운영기관에 따라 다를 수 있어.
# 공공데이터 포털 테스트에서 stnCd를 확인한 뒤 채워 넣으면 됨.
STATION_CODE_MAP: dict[str, str] = {
    # "사당": "0433",
    # "강남": "0222",
    # "서울": "0150",
    # "홍대입구": "0239",
}

def get_station_code(station_name: str) -> str | None:
    return STATION_CODE_MAP.get(normalize_station_name(station_name))
