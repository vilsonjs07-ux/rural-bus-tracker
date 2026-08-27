# =============================================================
# engine/eta_predictor.py — ETA Calculation + Community Correction
#
# INNOVATION #4: Community-Verified ETA Correction.
# Base ETA = distance_to_stop / estimated_speed.
# The correction layer reads historical passenger feedback
# ("Bus not here yet" / "Bus just passed") to learn per-route,
# per-time-bucket delay patterns and adjusts the ETA accordingly.
#
# The prediction function is isolated in this module so the rule-based
# logic can be swapped for a machine-learning model later without
# touching the API layer or frontend.
# =============================================================

import json
import math
from datetime import datetime, timezone
from config import ETA_DEFAULT_SPEED_KMH, ETA_FEEDBACK_WINDOW_H, ETA_MAX_DELAY_FACTOR
from database import query, query_one, haversine, distance_to_polyline


def _get_recent_speed(bus_id: int) -> float:
    """
    Estimate current bus speed (km/h) from the last two location pings.
    Returns ETA_DEFAULT_SPEED_KMH if insufficient data.
    """
    rows = query(
        """
        SELECT latitude, longitude, speed_kmh, recorded_at
          FROM location
         WHERE bus_id = %s
         ORDER BY recorded_at DESC
         LIMIT 2
        """,
        (bus_id,),
    )

    if not rows:
        return ETA_DEFAULT_SPEED_KMH

    # Use device-reported speed if available
    if rows[0].get("speed_kmh") and float(rows[0]["speed_kmh"]) > 0:
        return float(rows[0]["speed_kmh"])

    # Otherwise compute from consecutive pings
    if len(rows) < 2:
        return ETA_DEFAULT_SPEED_KMH

    p1, p2 = rows[0], rows[1]
    dist_m = haversine(float(p1["latitude"]), float(p1["longitude"]),
                       float(p2["latitude"]), float(p2["longitude"]))

    t1 = p1["recorded_at"]
    t2 = p2["recorded_at"]
    if isinstance(t1, datetime) and isinstance(t2, datetime):
        if t1.tzinfo is None:
            t1 = t1.replace(tzinfo=timezone.utc)
        if t2.tzinfo is None:
            t2 = t2.replace(tzinfo=timezone.utc)
        elapsed_s = abs((t1 - t2).total_seconds())
        if elapsed_s > 0 and dist_m > 0:
            return max(1.0, (dist_m / elapsed_s) * 3.6)   # m/s → km/h

    return ETA_DEFAULT_SPEED_KMH


def _distance_along_route(bus_lat: float, bus_lng: float,
                           stop_lat: float, stop_lng: float,
                           polyline: list) -> float:
    """
    Estimate the remaining road distance (metres) from the bus position
    to the target stop, by walking along the polyline.

    Method:
      1. Project bus onto nearest polyline point → start index.
      2. Project stop onto nearest polyline point → end index.
      3. Sum segment lengths between those indices.
    Returns straight-line haversine as fallback if projection fails.
    """
    if not polyline or len(polyline) < 2:
        return haversine(bus_lat, bus_lng, stop_lat, stop_lng)

    def nearest_index(lat, lng):
        min_dist = float("inf")
        idx = 0
        for i, pt in enumerate(polyline):
            d = haversine(lat, lng, pt[0], pt[1])
            if d < min_dist:
                min_dist = d
                idx = i
        return idx

    bus_idx  = nearest_index(bus_lat,  bus_lng)
    stop_idx = nearest_index(stop_lat, stop_lng)

    if bus_idx >= stop_idx:
        # Bus has already passed the stop — return 0
        return 0.0

    total = 0.0
    for i in range(bus_idx, stop_idx):
        total += haversine(polyline[i][0], polyline[i][1],
                           polyline[i + 1][0], polyline[i + 1][1])
    return total


def _get_delay_factor(bus_id: int, stop_id: int) -> float:
    """
    Compute a delay correction factor from historical passenger feedback.

    Logic (rule-based, swappable with ML):
      - Count feedback entries for this bus+stop in the last ETA_FEEDBACK_WINDOW_H.
      - "not_arrived" votes = bus is running late.
      - "just_passed"  votes = bus arrived (on time or early).
      - delay_factor = 1.0 + (late_votes - ontime_votes) / max(total, 1) * 0.5
      - Capped at ETA_MAX_DELAY_FACTOR.

    A factor of 1.0 means no adjustment; 1.5 means 50% longer ETA expected.
    """
    rows = query(
        """
        SELECT feedback_type, COUNT(*) AS cnt
          FROM eta_feedback
         WHERE bus_id = %s
           AND stop_id = %s
           AND submitted_at >= NOW() - INTERVAL %s HOUR
         GROUP BY feedback_type
        """,
        (bus_id, stop_id, ETA_FEEDBACK_WINDOW_H),
    )

    counts = {r["feedback_type"]: int(r["cnt"]) for r in rows}
    late_votes    = counts.get("not_arrived", 0)
    ontime_votes  = counts.get("just_passed",  0)
    total         = late_votes + ontime_votes

    if total == 0:
        return 1.0

    factor = 1.0 + (late_votes - ontime_votes) / total * 0.5
    return min(ETA_MAX_DELAY_FACTOR, max(1.0, factor))


def compute_eta(bus_id: int, stop_id: int) -> dict:
    """
    Compute the ETA (minutes) for bus_id to reach stop_id.

    Returns a dict:
        {
          'eta_minutes'    : int | None,
          'eta_label'      : str,          # human-readable
          'delay_factor'   : float,
          'speed_kmh'      : float,
          'distance_km'    : float,
          'source'         : 'live' | 'scheduled' | 'unavailable'
        }
    """
    # 1. Get most recent aggregated position for the bus
    last_pos = query_one(
        """
        SELECT latitude, longitude, recorded_at
          FROM location
         WHERE bus_id = %s
         ORDER BY recorded_at DESC
         LIMIT 1
        """,
        (bus_id,),
    )

    # 2. Get stop coordinates
    stop = query_one(
        "SELECT latitude, longitude, name FROM bus_stop WHERE stop_id = %s",
        (stop_id,),
    )

    if not stop:
        return {
            "eta_minutes": None,
            "eta_label": "Stop not found",
            "delay_factor": 1.0,
            "speed_kmh": ETA_DEFAULT_SPEED_KMH,
            "distance_km": 0.0,
            "source": "unavailable",
        }

    # 3. If no live position, fall back to scheduled timetable
    if not last_pos:
        scheduled = query_one(
            """
            SELECT rs.scheduled_time
              FROM route_stop rs
              JOIN bus b ON b.route_id = rs.route_id
             WHERE b.bus_id = %s AND rs.stop_id = %s
            """,
            (bus_id, stop_id),
        )
        label = "No live data"
        if scheduled and scheduled.get("scheduled_time"):
            label = f"Scheduled: {str(scheduled['scheduled_time'])[:5]}"
        return {
            "eta_minutes": None,
            "eta_label": label,
            "delay_factor": 1.0,
            "speed_kmh": ETA_DEFAULT_SPEED_KMH,
            "distance_km": 0.0,
            "source": "scheduled",
        }

    # 4. Load route polyline
    route_row = query_one(
        """
        SELECT r.path_polyline
          FROM bus b JOIN route r ON b.route_id = r.route_id
         WHERE b.bus_id = %s
        """,
        (bus_id,),
    )

    polyline = []
    if route_row and route_row.get("path_polyline"):
        try:
            polyline = json.loads(route_row["path_polyline"])
        except json.JSONDecodeError:
            pass

    bus_lat = float(last_pos["latitude"])
    bus_lng = float(last_pos["longitude"])
    stop_lat = float(stop["latitude"])
    stop_lng = float(stop["longitude"])

    # 5. Compute distance along route (metres)
    dist_m = _distance_along_route(bus_lat, bus_lng, stop_lat, stop_lng, polyline)
    dist_km = round(dist_m / 1000, 2)

    # 6. Estimate speed
    speed_kmh = _get_recent_speed(bus_id)

    # 7. Base ETA (minutes)
    if speed_kmh <= 0:
        base_eta_min = None
    else:
        base_eta_min = (dist_m / 1000) / speed_kmh * 60  # hours → minutes

    # 8. Apply community feedback correction factor
    delay_factor = _get_delay_factor(bus_id, stop_id)

    if base_eta_min is not None:
        adjusted_eta = round(base_eta_min * delay_factor)
        if adjusted_eta <= 0:
            label = "Arriving now"
        elif adjusted_eta == 1:
            label = "Arriving in ~1 minute"
        else:
            label = f"Arriving in ~{adjusted_eta} minutes"
    else:
        adjusted_eta = None
        label = "ETA unavailable"

    return {
        "eta_minutes":  adjusted_eta,
        "eta_label":    label,
        "delay_factor": round(delay_factor, 2),
        "speed_kmh":    round(speed_kmh, 1),
        "distance_km":  dist_km,
        "source":       "live",
        "stop_name":    stop["name"],
    }
