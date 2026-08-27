# =============================================================
# engine/deviation.py — Automatic Route-Deviation Detection
#
# INNOVATION #3: Continuously compare the bus's live coordinates
# against its stored route polyline WITHOUT requiring the driver to
# press anything.  If the bus deviates beyond DEVIATION_THRESHOLD_M
# for DEVIATION_CONSEC_PINGS consecutive pings:
#
#   1. Log the event to the `deviation_log` table.
#   2. Create an Alert (type = "Route-Deviation") visible on the
#      Admin Dashboard immediately.
#
# This catches breakdowns, wrong turns, and diversions automatically.
# It works independently of the driver's manual Emergency button.
# =============================================================

import json
from config import DEVIATION_THRESHOLD_M, DEVIATION_CONSEC_PINGS
from database import query, query_one, execute, distance_to_polyline


def check_and_flag_deviation(bus_id: int, lat: float, lng: float) -> dict:
    """
    Called every time a new location ping is stored for a bus.
    Returns a dict: { 'deviated': bool, 'deviation_m': float,
                      'alert_id': int|None }
    """

    # 1. Load route polyline for this bus
    bus_row = query_one(
        """
        SELECT r.path_polyline, r.route_name
          FROM bus b
          JOIN route r ON b.route_id = r.route_id
         WHERE b.bus_id = %s
        """,
        (bus_id,),
    )

    if not bus_row or not bus_row.get("path_polyline"):
        return {"deviated": False, "deviation_m": 0.0, "alert_id": None}

    try:
        polyline = json.loads(bus_row["path_polyline"])
    except json.JSONDecodeError:
        return {"deviated": False, "deviation_m": 0.0, "alert_id": None}

    # 2. Compute distance from current position to nearest route segment
    deviation_m = distance_to_polyline(lat, lng, polyline)

    if deviation_m <= DEVIATION_THRESHOLD_M:
        # Bus is on route — no action needed
        return {"deviated": False, "deviation_m": round(deviation_m, 1), "alert_id": None}

    # 3. Bus is off-route — log this deviation event
    execute(
        """
        INSERT INTO deviation_log (bus_id, latitude, longitude, deviation_m)
        VALUES (%s, %s, %s, %s)
        """,
        (bus_id, lat, lng, round(deviation_m, 1)),
    )

    # 4. Count how many consecutive off-route pings have been logged recently
    recent_deviations = query(
        """
        SELECT id FROM deviation_log
         WHERE bus_id = %s
           AND detected_at >= NOW() - INTERVAL 5 MINUTE
         ORDER BY detected_at DESC
         LIMIT %s
        """,
        (bus_id, DEVIATION_CONSEC_PINGS),
    )

    if len(recent_deviations) < DEVIATION_CONSEC_PINGS:
        # Not enough consecutive off-route pings yet — wait and monitor
        return {"deviated": True, "deviation_m": round(deviation_m, 1), "alert_id": None}

    # 5. Check whether an unresolved deviation alert already exists
    existing_alert = query_one(
        """
        SELECT id FROM alert
         WHERE bus_id = %s
           AND alert_type = 'Route-Deviation'
           AND is_active = 1
           AND created_at >= NOW() - INTERVAL 15 MINUTE
        """,
        (bus_id,),
    )

    if existing_alert:
        # Already alerted recently — don't spam
        return {
            "deviated": True,
            "deviation_m": round(deviation_m, 1),
            "alert_id": existing_alert["id"],
        }

    # 6. Create a new Route-Deviation alert visible on the admin dashboard
    route_name = bus_row.get("route_name", "unknown route")
    message = (
        f"Bus has deviated {round(deviation_m)} m from {route_name}. "
        f"Possible breakdown, wrong turn, or diversion. "
        f"Auto-detected after {DEVIATION_CONSEC_PINGS} consecutive off-route pings."
    )
    alert_id = execute(
        """
        INSERT INTO alert (bus_id, alert_type, message, is_active)
        VALUES (%s, 'Route-Deviation', %s, 1)
        """,
        (bus_id, message),
    )

    # 7. Link the deviation log entry to the new alert
    execute(
        """
        UPDATE deviation_log SET alert_id = %s
         WHERE bus_id = %s AND alert_id IS NULL
         ORDER BY detected_at DESC LIMIT 1
        """,
        (alert_id, bus_id),
    )

    return {
        "deviated": True,
        "deviation_m": round(deviation_m, 1),
        "alert_id": alert_id,
    }
