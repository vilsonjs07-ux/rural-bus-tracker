# api/feedback.py — Community ETA-correction feedback (Innovation #4)
from flask import Blueprint, request, jsonify
from database import execute, query

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/api/feedback", methods=["POST"])
def submit_feedback():
    """
    Passenger taps "Bus not here yet" or "Bus just passed" at a stop.

    Body: { "bus_id": 1, "stop_id": 3, "feedback_type": "not_arrived" }
          feedback_type: "not_arrived" | "just_passed"

    The logged data is used by eta_predictor._get_delay_factor() to adjust
    future ETAs for this bus/stop combination.
    """
    data = request.get_json(force=True, silent=True) or {}
    bus_id    = data.get("bus_id")
    stop_id   = data.get("stop_id")
    fb_type   = data.get("feedback_type", "").strip()

    if not bus_id or not stop_id or fb_type not in ("not_arrived", "just_passed"):
        return jsonify({
            "success": False,
            "error":   "bus_id, stop_id, and feedback_type (not_arrived|just_passed) required",
        }), 400

    fb_id = execute(
        "INSERT INTO eta_feedback (bus_id, stop_id, feedback_type) VALUES (%s, %s, %s)",
        (bus_id, stop_id, fb_type),
    )
    return jsonify({"success": True, "feedback_id": fb_id})


@feedback_bp.route("/api/feedback", methods=["GET"])
def get_feedback():
    """Admin: view recent feedback for a bus/stop."""
    bus_id  = request.args.get("bus_id")
    stop_id = request.args.get("stop_id")

    sql    = "SELECT * FROM eta_feedback WHERE 1=1"
    params = []
    if bus_id:
        sql += " AND bus_id = %s"
        params.append(bus_id)
    if stop_id:
        sql += " AND stop_id = %s"
        params.append(stop_id)
    sql += " ORDER BY submitted_at DESC LIMIT 200"

    rows = query(sql, tuple(params))
    for r in rows:
        if r.get("submitted_at"):
            r["submitted_at"] = str(r["submitted_at"])
    return jsonify({"success": True, "feedback": rows})
