import os
import random
import string

import psycopg2
import redis
from flask import Flask, abort, jsonify, redirect, request

app = Flask(__name__)
CACHE_TTL = 3600  # seconds
cache = redis.Redis(host=os.environ["REDIS_HOST"], port=6379, decode_responses=True)


def read_password():
    # Password comes from a mounted secret file, not from an env var
    with open(os.environ["DB_PASSWORD_FILE"]) as f:
        return f.read().strip()


def get_conn():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=read_password(),
    )


def init_db():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """CREATE TABLE IF NOT EXISTS urls (
                   code TEXT PRIMARY KEY,
                   original_url TEXT NOT NULL,
                   created_at TIMESTAMP DEFAULT now())"""
        )


init_db()  # runs once thanks to gunicorn --preload


def new_code(n=6):
    return "".join(random.choices(string.ascii_letters + string.digits, k=n))


@app.get("/health")
def health():
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        cache.ping()
        return jsonify(status="ok", db="up", redis="up")
    except Exception:
        return jsonify(status="error"), 503


@app.post("/shorten")
def shorten():
    url = (request.get_json(silent=True) or {}).get("url", "")
    if not url.startswith(("http://", "https://")):
        return jsonify(error="url must start with http:// or https://"), 400
    code = new_code()
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO urls (code, original_url) VALUES (%s, %s)", (code, url))
    cache.set(code, url, ex=CACHE_TTL)
    return jsonify(code=code, short_path=f"/{code}"), 201


@app.get("/<code>")
def go(code):
    url = cache.get(code)  # 1) try the cache
    if url is None:
        with get_conn() as conn, conn.cursor() as cur:  # 2) fall back to Postgres
            cur.execute("SELECT original_url FROM urls WHERE code = %s", (code,))
            row = cur.fetchone()
        if row is None:
            abort(404)
        url = row[0]
        cache.set(code, url, ex=CACHE_TTL)
    return redirect(url, code=302)
