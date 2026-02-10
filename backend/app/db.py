from __future__ import annotations
import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

def get_conn():
    host = os.getenv("DB_HOST", "").strip()
    user = os.getenv("DB_USER", "").strip()
    password = os.getenv("DB_PASSWORD", "")
    db = os.getenv("DB_NAME", "").strip()
    port = int(os.getenv("DB_PORT", "3306"))
    charset = os.getenv("DB_CHARSET", "utf8mb4")

    if not (host and user and db):
        raise RuntimeError("DB env not configured (DB_HOST/DB_USER/DB_NAME).")

    return pymysql.connect(
        host=host,
        user=user,
        password=password,
        database=db,
        port=port,
        charset=charset,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )
