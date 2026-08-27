# api/alerts.py — Alert creation, retrieval, and resolution
from flask import Blueprint, request, jsonify
from database import query, query_one, execute

alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.route("/api/alerts", methods=["GET"])
def list_alerts():
    """
    GET /api/alerts?bus_id=X       — alerts for a specific bus
    GET /api/alerts?active=1       — all unresolved alerts (admin use)
    GET /api/alerts?type=Route-Deviation — filter by type
    """
    bus_id      = request.args.get("bus_id")
    active_only = request.args.get("active")
    alert_type  = request.args.get("type")

    sql  = """
        SELECT a.id, a.bus_id, b.bus_number, a.alert_type, a.message,
               a.is_active, a.created_at
          FROM alert a
          JOIN bus b ON b.bus_id = a.bus_id
         WHERE 1=1
    """
    params = []
    if bus_id:
        sql += " AND a.bus_id = %s"
        params.append(bus_id)
    if active_only:
        sql += " AND a.is_active = 1"
    if alert_type:
        sql += " AND a.alert_type = %s"
        params.append(alert_type)
    sql += " ORDER BY a.created_at DESC LIMIT 100"

    rows = query(sql, tuple(params))
    # Serialize datetime to string
    for r in rows:
        if r.get("created_at"):
            r["created_at"] = str(r["created_at"])
    return jsonify({"success": True, "alerts": rows})


@alerts_bp.route("/api/alerts", methods=["POST"])
def create_alert():
    """
    Driver/Admin posts an alert (Emergency, Delay, Weather).
    Body: { "bus_id": 1, "alert_type": "Emergency", "message": "..." }
    """
    data = request.get_json(force=True, silent=True) or {}
    bus_id     = data.get("bus_id")
    alert_type = data.get("alert_type", "Emergency")
    message    = data.get("message", "").strip()

    if not bus_id or not message:
        return jsonify({"success": False, "error": "bus_id and message required"}), 400

    valid_types = ("Emergency", "Delay", "Weather", "Route-Deviation")
    if alert_type not in valid_types:
        alert_type = "Emergency"

    alert_id = execute(
        "INSERT INTO alert (bus_id, alert_type, message, is_active) VALUES (%s, %s, %s, 1)",
        (bus_id, alert_type, message),
    )
    return jsonify({"success": True, "alert_id": alert_id}), 201


@alerts_bp.route("/api/alerts/<int:alert_id>/resolve", methods=["POST"])
def resolve_alert(alert_id):
    """Admin marks an alert as resolved."""
    execute("UPDATE alert SET is_active = 0 WHERE id = %s", (alert_id,))
    return jsonify({"success": True})
