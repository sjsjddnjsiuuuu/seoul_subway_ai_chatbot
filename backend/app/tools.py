from typing import Any, Dict
from .seoul_api import fetch_arrival, fetch_facility, fetch_timetable

async def tool_arrival(args: Dict[str, Any]) -> Dict[str, Any]:
    return await fetch_arrival(args.get("station_name", ""))

async def tool_facility(args: Dict[str, Any]) -> Dict[str, Any]:
    return await fetch_facility(args.get("station_name", ""), args.get("facility_type", "화장실"))

async def tool_timetable(args: Dict[str, Any]) -> Dict[str, Any]:
    return await fetch_timetable(args.get("station_name", ""), args.get("day_type", "평일"), args.get("direction", "상행"))
