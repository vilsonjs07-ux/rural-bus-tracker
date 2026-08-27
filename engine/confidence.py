# =============================================================
# engine/confidence.py — Location Confidence Scoring
#
# INNOVATION #2: Every bus position shown to passengers carries a
# confidence score (0–100%) so riders know how trustworthy the data is,
# instead of seeing a bare coordinate with no reliability context.
#
# Score = weighted combination of three sub-scores:
#
#   • Recency score (40%):
#       How many seconds since the last GPS ping?
#       100 at 0 seconds → decays linearly to 0 at CONF_DECAY_SECONDS (5 min).
#
#   • Accuracy score (30%):
#       Device-reported GPS accuracy_radius in metres.
#       0 m (perfect) → 100.  100 m → 50.  ≥ 200 m → 0.
#
#   • Route conformance score (30%):
#       How close is the aggregated position to the bus's expected route path?
#       Within 50 m → 100.  At DEVIATION_THRESHOLD_M (250 m) → 0.
#
# Display example: "82% confidence — bus likely near Oddanchatram junction"
# =============================================================

import json
from config import (
    CONF_WEIGHT_RECENCY, CONF_WEIGHT_ACCURACY, CONF_WEIGHT_CONFORMANCE,
    CONF_DECAY_SECONDS, DEVIATION_THRESHOLD_M,
)
from database import query_one, distance_to_polyline


def compute_confidence(
    bus_id: int,
    latitude: float,
    longitude: float,
    last_ping_age_seconds: int,
    avg_accuracy_radius: float | None,
) -> int:
    """
    Compute and return an integer confidence score 0–100 for the given
    bus position.  Also returns a human-readable label.

    Args:
        bus_id                 : bus whose route polyline will be checked
        latitude, longitude    : aggregated position to score
        last_ping_age_seconds  : seconds since the most recent ping
        avg_accuracy_radius    : mean device accuracy of contributing pings (m)

    Returns:
        int  confidence score 0–100
    """

    # ── Sub-score 1: Recency ──────────────────────────────────────────────────
    # Linear decay: 100 at t=0, 0 at t=CONF_DECAY_SECONDS
    recency_score = max(0.0, 100.0 * (1.0 - last_ping_age_seconds / CONF_DECAY_SECONDS))

    # ── Sub-score 2: GPS Accuracy ─────────────────────────────────────────────
    # accuracy_radius is the horizontal accuracy in metres reported by the device.
    # Lower is better.  Map [0, 200] → [100, 0].
    if avg_accuracy_radius is None or avg_accuracy_radius <= 0:
        accuracy_score = 80.0   # Unknown accuracy → assume moderate
    else:
        accuracy_score = max(0.0, 100.0 * (1.0 - avg_accuracy_radius / 200.0))

    # ── Sub-score 3: Route Conformance ───────────────────────────────────────
    # Fetch the route polyline for this bus from the DB.
    # If the bus is off-route, reduce conformance score proportionally.
    conformance_score = 70.0  # Default if we can't load the route

    bus_row = query_one(
        """
        SELECT r.path_polyline
          FROM bus b
          JOIN route r ON b.route_id = r.route_id
         WHERE b.bus_id = %s
        """,
        (bus_id,),
    )

    if bus_row and bus_row.get("path_polyline"):
        try:
            polyline = json.loads(bus_row["path_polyline"])
            dist_m = distance_to_polyline(latitude, longitude, polyline)
            # Linear: 0 m → 100; DEVIATION_THRESHOLD_M → 0; beyond → 0
            conformance_score = max(0.0, 100.0 * (1.0 - dist_m / DEVIATION_THRESHOLD_M))
        except (json.JSONDecodeError, Exception):
            pass  # Keep default if polyline is malformed

    # ── Weighted final score ──────────────────────────────────────────────────
    final = (
        recency_score     * CONF_WEIGHT_RECENCY +
        accuracy_score    * CONF_WEIGHT_ACCURACY +
        conformance_score * CONF_WEIGHT_CONFORMANCE
    )
    return round(min(100, max(0, final)))


def confidence_label(score: int) -> str:
    """Return a human-readable confidence label for UI display."""
    if score >= 85:
        return "High confidence"
    elif score >= 60:
        return "Moderate confidence"
    elif score >= 35:
        return "Low confidence"
    else:
        return "Very low confidence — data may be outdated"
