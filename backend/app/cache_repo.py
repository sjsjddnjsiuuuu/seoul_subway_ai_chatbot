from __future__ import annotations
import json
from typing import Any, Dict, Optional
from .db import get_conn

def get_cache(q_key: str) -> Optional[Dict[str, Any]]:
    try:
        conn = get_conn()
    except Exception:
        return None
    with conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT cache_id,q_key,intent,slots_json,answer,data_json,source,hit_count,expires_at
                FROM qa_cache
                WHERE q_key=%s AND (expires_at IS NULL OR expires_at > NOW())
                """,
                (q_key,),
            )
            row = cur.fetchone()
            if not row:
                return None
            cur.execute("UPDATE qa_cache SET hit_count=hit_count+1 WHERE cache_id=%s", (row["cache_id"],))
            if row.get("slots_json"):
                row["slots_json"] = json.loads(row["slots_json"])
            if row.get("data_json"):
                row["data_json"] = json.loads(row["data_json"])
            return row

def upsert_cache(q_key: str, intent: str, slots: Dict[str, Any], answer: str, data: Dict[str, Any], source: str = "api"):
    try:
        conn = get_conn()
    except Exception:
        return
    with conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO qa_cache(q_key,intent,slots_json,answer,data_json,source,expires_at)
                VALUES(%s,%s,%s,%s,%s,%s,NULL)
                ON DUPLICATE KEY UPDATE
                  intent=VALUES(intent),
                  slots_json=VALUES(slots_json),
                  answer=VALUES(answer),
                  data_json=VALUES(data_json),
                  source=VALUES(source),
                  updated_at=NOW()
                """,
                (q_key, intent, json.dumps(slots, ensure_ascii=False), answer, json.dumps(data, ensure_ascii=False), source),
            )
