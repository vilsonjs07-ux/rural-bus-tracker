# =============================================================
# engine/crowd_gps.py — Crowd-Sourced GPS Aggregation
#
# INNOVATION #1: Instead of trusting a single device for bus position,
# the system accepts pings from both the driver AND consenting passengers
# on board the same bus. This module:
#
#   1. Collects all recent pings for a bus within GPS_WINDOW_SECONDS.
#   2. Computes a preliminary centroid, then discards outlier pings
#      whose distance from that centroid exceeds GPS_CLUSTER_RADIUS_M.
#   3. Returns a weighted average position where driver pings are
#      weighted 2× (better hardware assumed) and each ping is further
#      weighted by its reported GPS accuracy radius.
#   4. Returns both the final position AND the raw ping list so that
#      engine/confidence.py can score the aggregated result.
#
# This module is self-contained — ETA and frontend code never call it
# directly; they always go through the location API.
# =============================================================

import json
from datetime import datetime, timezone

from config import GPS_WINDOW_SECONDS, GPS_CLUSTER_RADIUS_M
from database import query, haversine


def get_aggregated_position(bus_id: int) -> dict | None:
    """
    Return the crowd-aggregated GPS position for a single active bus.

    Returns a dict with keys:
        latitude, longitude, total_pings, driver_ping_count,
        passenger_ping_count, last_ping_age_seconds, raw_pings
    or None if no recent pings exist.
    """
    # 1. Fetch all pings within the aggregation window
    rows = query(
        """
        SELECT id, latitude, longitude, source_type, accuracy_radius, recorded_at
          FROM location
         WHERE bus_id = %s
           AND recorded_at >= NOW() - INTERVAL %s SECOND
         ORDER BY recorded_at DESC
        """,
        (bus_id, GPS_WINDOW_SECONDS),
    )

    if not rows:
        return None

    pings = rows  # list of dicts

    # 2. Compute initial centroid (unweighted, for outlier rejection)
    centroid_lat = sum(float(p["latitude"])  for p in pings) / len(pings)
    centroid_lng = sum(float(p["longitude"]) for p in pings) / len(pings)

    # 3. Reject outliers — keep pings within GPS_CLUSTER_RADIUS_M of centroid
    filtered = [
        p for p in pings
        if haversine(float(p["latitude"]), float(p["longitude"]),
                     centroid_lat, centroid_lng) <= GPS_CLUSTER_RADIUS_M
    ]

    # Fall back to all pings if cluster filter removed everything (tiny dataset)
    if not filtered:
        filtered = pings

    # 4. Weighted centroid:
    #    - driver_ping  weight = 2.0  (assumed more reliable GPS chip)
    #    - passenger_ping weight = 1.0
    #    - Further scale by GPS accuracy: smaller accuracy_radius → higher weight
    total_weight = 0.0
    w_lat = 0.0
    w_lng = 0.0
    driver_count = passenger_count = 0

    now = datetime.now(timezone.utc)

    for p in filtered:
        w = 2.0 if p["source_type"] == "driver_ping" else 1.0

        # Accuracy scaling: perfect (0 m) → no penalty; 200 m → 20% weight
        acc = p.get("accuracy_radius") or 0
        if acc > 0:
            w *= max(0.2, 1.0 - acc / 200.0)

        w_lat += float(p["latitude"])  * w
        w_lng += float(p["longitude"]) * w
        total_weight += w

        if p["source_type"] == "driver_ping":
            driver_count += 1
        else:
            passenger_count += 1

    final_lat = round(w_lat / total_weight, 7)
    final_lng = round(w_lng / total_weight, 7)

    # Age of the most recent ping in seconds
    most_recent = filtered[0]["recorded_at"]
    if isinstance(most_recent, datetime):
        if most_recent.tzinfo is None:
            most_recent = most_recent.replace(tzinfo=timezone.utc)
        age_seconds = int((now - most_recent).total_seconds())
    else:
        age_seconds = 0

    return {
        "latitude":             final_lat,
        "longitude":            final_lng,
        "total_pings":          len(filtered),
        "driver_ping_count":    driver_count,
        "passenger_ping_count": passenger_count,
        "last_ping_age_seconds": age_seconds,
        "raw_pings":            filtered,
    }


def get_all_aggregated_positions() -> dict:
    """
    Return aggregated positions for ALL currently active buses.
    Result is keyed by bus_id (int).
    """
    from database import query as db_query
    active_buses = db_query("SELECT bus_id FROM bus WHERE is_active = 1")
    result = {}
    for row in active_buses:
        pos = get_aggregated_position(row["bus_id"])
        if pos is not None:
            result[row["bus_id"]] = pos
    return result
