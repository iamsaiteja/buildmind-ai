import os, re, secrets, hashlib, threading, time
from collections import deque
import psycopg
from flask import Blueprint, request, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from engine import estimate

accounts = Blueprint("accounts", __name__)
attempts = deque(maxlen=40)
gate = threading.Lock()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def init(db):
    # The lock is released with the migration transaction, before password work.
    db.execute("SELECT pg_advisory_xact_lock(7261332)")
    if db.execute("SELECT to_regclass('public.bm_schema')").fetchone()[0]:
        db.commit()
        return
    db.execute(
        "CREATE TABLE IF NOT EXISTS members(handle text primary key, password_hash text not null, role text default 'member' check(role in ('member','reviewer')))"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS sessions(token text primary key, handle text references members, expires timestamptz)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS reports(id bigserial primary key, handle text references members, amount bigint, checked boolean default false)"
    )

    db.execute(
        "ALTER TABLE members ADD COLUMN IF NOT EXISTS tenant uuid NOT NULL DEFAULT gen_random_uuid()"
    )
    db.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS tenant uuid")
    db.execute(
        "UPDATE reports r SET tenant=m.tenant FROM members m WHERE r.handle=m.handle AND r.tenant IS NULL"
    )
    db.execute("ALTER TABLE reports ALTER COLUMN tenant SET NOT NULL")
    db.execute(
        "CREATE INDEX IF NOT EXISTS reports_by_client ON reports(tenant,id DESC)"
    )
    db.execute("CREATE TABLE bm_schema(version int PRIMARY KEY)")
    db.execute("INSERT INTO bm_schema VALUES (1)")
    db.commit()


@accounts.get("/ready")
def ready():
    url = os.getenv("DATABASE_URL") or os.getenv("DATABASE_YRL")
    if url:
        try:
            with psycopg.connect(url, connect_timeout=4) as db:
                init(db)
                db.execute("SELECT tenant FROM reports LIMIT 0")
                return {"storage": "ready"}
        except psycopg.Error:
            pass
    return {"storage": "unavailable"}, 503


@accounts.post("/api/team/<action>")
def team(action):
    if not request.is_json or request.headers.get(
        "Sec-Fetch-Site", "same-origin"
    ) not in ("same-origin", "none"):
        return dict(error="Use this site"), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("Check request")
    url = os.getenv("DATABASE_URL") or os.getenv("DATABASE_YRL")
    if not url:
        return dict(
            error="Team storage is offline. Public tools remain available."
        ), 503
    token = digest(request.cookies.get("__Host-bm", ""))
    try:
        with psycopg.connect(url, connect_timeout=4) as db:
            init(db)
            if action in ("join", "login"):
                handle = data.get("handle")
                pw = data.get("password")
                if (
                    not isinstance(handle, str)
                    or not re.fullmatch("[a-z0-9_]{4,28}", handle)
                    or not isinstance(pw, str)
                    or not 12 <= len(pw) <= 128
                ):
                    raise ValueError(
                        "Use 4–28 lowercase letters, numbers or underscores and a 12–128 character password."
                    )
                with gate:
                    now = time.monotonic()
                    if len(attempts) == 40 and attempts[0] > now - 60:
                        return dict(error="Try again in a minute"), 429
                    attempts.append(now)
                    if action == "join":
                        db.execute(
                            "INSERT INTO members(handle,password_hash) VALUES (%s,%s)",
                            (handle, generate_password_hash(pw)),
                        )
                    else:
                        row = db.execute(
                            "SELECT password_hash FROM members WHERE handle=%s",
                            (handle,),
                        ).fetchone()
                        if not row or not check_password_hash(row[0], pw):
                            return dict(error="Check login"), 401
                fresh = secrets.token_urlsafe(32)
                db.execute(
                    "DELETE FROM sessions WHERE expires<now() OR token=%s", (token,)
                )
                db.execute(
                    "INSERT INTO sessions VALUES (%s,%s,now()+interval '8 hours')",
                    (digest(fresh), handle),
                )
                r = make_response(dict(ok=True))
                r.set_cookie(
                    "__Host-bm",
                    fresh,
                    secure=True,
                    httponly=True,
                    samesite="Strict",
                    max_age=28800,
                )
                return r
            if action == "logout":
                db.execute("DELETE FROM sessions WHERE token=%s", (token,))
                r = make_response(dict(ok=True))
                r.delete_cookie("__Host-bm", secure=True)
                return r
            user = db.execute(
                "SELECT handle,role,tenant FROM sessions JOIN members USING(handle) WHERE token=%s AND expires>now()",
                (token,),
            ).fetchone()
            if not user:
                return dict(error="Log in first"), 401
            handle, role, tenant = user
            if action == "save":
                db.execute(
                    "INSERT INTO reports(handle,amount,tenant) VALUES (%s,%s,%s)",
                    (handle, estimate(data)["total"], tenant),
                )
            elif action == "review":
                if role != "reviewer":
                    return dict(error="Reviewer only"), 403
                if type(data.get("id")) != int or not 0 < data["id"] < 2**63:
                    raise ValueError("Invalid report")
                changed = db.execute(
                    "UPDATE reports SET checked=true WHERE id=%s AND handle<>%s AND tenant=%s",
                    (data["id"], handle, tenant),
                )
                if not changed.rowcount:
                    return dict(error="Report unavailable"), 404
            elif action == "export":
                rows = db.execute(
                    "SELECT id, amount, checked FROM reports WHERE tenant=%s AND handle=%s ORDER BY id",
                    (tenant, handle),
                ).fetchall()
                return dict(rows=rows)
            elif action != "list":
                return dict(error="Unknown action"), 404
            rows = db.execute(
                "SELECT id,amount,checked,handle=%s FROM reports WHERE tenant=%s AND (handle=%s OR %s='reviewer') ORDER BY id DESC LIMIT 25",
                (handle, tenant, handle, role),
            ).fetchall()
            return dict(handle=handle, role=role, rows=rows)
    except psycopg.errors.UniqueViolation:
        return dict(error="Choose another handle"), 409
    except psycopg.Error:
        return dict(error="Team storage unavailable"), 503
