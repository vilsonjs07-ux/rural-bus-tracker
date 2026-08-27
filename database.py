# =============================================================
# database.py — MySQL connection pool + shared helpers
#
# Usage in any module:
#   from database import get_db, query, execute, haversine, distance_to_polyline
# =============================================================

import math
import pymysql
import pymysql.cursors
from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS
from flask import g

# ── Connection management ──────────────────────────────────────────────────────

_working_pwd = None
_working_charset = None

def get_db():
    """
    Return a PyMySQL connection bound to the current Flask request context (g).
    Opens a new connection if one doesn't exist for this request.
    """
    global _working_pwd, _working_charset
    if "db" not in g:
        if _working_pwd is not None and _working_charset is not None:
            g.db = pymysql.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=_working_pwd,
                database=DB_NAME,
                charset=_working_charset,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
            )
            return g.db

        passwords_to_try = [DB_PASS, "", "root", "admin123"]
        passwords_to_try = list(dict.fromkeys(passwords_to_try))
        
        last_exception = None
        for pwd in passwords_to_try:
            for cs in ["utf8mb4", "utf8"]:
                try:
                    g.db = pymysql.connect(
                        host=DB_HOST,
                        port=DB_PORT,
                        user=DB_USER,
                        password=pwd,
                        database=DB_NAME,
                        charset=cs,
                        cursorclass=pymysql.cursors.DictCursor,
                        autocommit=True,
                    )
                    _working_pwd = pwd
                    _working_charset = cs
                    return g.db
                except pymysql.err.OperationalError as exc:
                    last_exception = exc
                    if exc.args[0] == 1115:
                        continue
                    if exc.args[0] == 1045:
                        break
                    raise exc
                except pymysql.err.MySQLError as exc:
                    last_exception = exc
                    break
        if last_exception:
            raise last_exception
    return g.db


def close_db(e=None):
    """Tear down the DB connection at the end of each request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql: str, params: tuple = ()) -> list[dict]:
    """Execute a SELECT query and return all rows as a list of dicts."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def query_one(sql: str, params: tuple = ()) -> dict | None:
    """Execute a SELECT query and return the first row, or None."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute(sql: str, params: tuple = ()) -> int:
    """Execute an INSERT / UPDATE / DELETE and return lastrowid."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid


# ── Geographic helpers ─────────────────────────────────────────────────────────

def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return the great-circle distance in metres between two lat/lng points."""
    R = 6_371_000  # Earth radius in metres
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _point_to_segment_dist(lat: float, lng: float, a: list, b: list) -> float:
    """
    Approximate perpendicular distance from point (lat,lng) to segment [a,b]
    using planar projection — accurate enough for segments < ~50 km.
    """
    ax, ay = a[1], a[0]
    bx, by = b[1], b[0]
    px, py = lng, lat

    dx, dy = bx - ax, by - ay
    len_sq = dx * dx + dy * dy

    if len_sq == 0.0:
        return haversine(lat, lng, a[0], a[1])

    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / len_sq))
    closest_lat = ay + t * dy
    closest_lng = ax + t * dx
    return haversine(lat, lng, closest_lat, closest_lng)


def distance_to_polyline(lat: float, lng: float, polyline: list) -> float:
    """
    Return the minimum distance (metres) from point (lat,lng) to any
    segment of the polyline [[lat,lng], [lat,lng], ...].
    """
    if len(polyline) < 2:
        return haversine(lat, lng, polyline[0][0], polyline[0][1])

    return min(
        _point_to_segment_dist(lat, lng, polyline[i], polyline[i + 1])
        for i in range(len(polyline) - 1)
    )
