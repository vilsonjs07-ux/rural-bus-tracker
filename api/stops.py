# api/stops.py — Bus Stop CRUD + QR code generation
import os
import io
import base64
import qrcode
from flask import Blueprint, request, jsonify, send_file
from database import query, query_one, execute, haversine
from config import QR_STOP_URL, QR_OUTPUT_DIR

stops_bp = Blueprint("stops", __name__)


def _generate_qr_image(token: str) -> str:
    """Generate a QR code PNG and save it if filesystem is writable; return path or None."""
    try:
        os.makedirs(QR_OUTPUT_DIR, exist_ok=True)
        url  = QR_STOP_URL.format(token=token)
        img  = qrcode.make(url)
        path = os.path.join(QR_OUTPUT_DIR, f"{token}.png")
        img.save(path)
        return path
    except Exception:
        return None


@stops_bp.route("/api/stops", methods=["GET"])
def list_stops():
    route_id = request.args.get("route_id")
    if route_id:
        rows = query(
            """
            SELECT bs.stop_id, bs.name, bs.village, bs.latitude, bs.longitude,
                   bs.qr_token, rs.stop_order, rs.scheduled_time
              FROM route_stop rs
              JOIN bus_stop bs ON bs.stop_id = rs.stop_id
             WHERE rs.route_id = %s
             ORDER BY rs.stop_order
            """,
            (route_id,),
        )
        for r in rows:
            if r.get("scheduled_time") is not None:
                r["scheduled_time"] = str(r["scheduled_time"])
    else:
        rows = query("SELECT * FROM bus_stop ORDER BY stop_id")
    return jsonify({"success": True, "stops": rows})


@stops_bp.route("/api/stops/<int:stop_id>", methods=["GET"])
def get_stop(stop_id):
    row = query_one("SELECT * FROM bus_stop WHERE stop_id = %s", (stop_id,))
    if not row:
        return jsonify({"success": False, "error": "Stop not found"}), 404
    return jsonify({"success": True, "stop": row})


@stops_bp.route("/api/stops/by-token/<token>", methods=["GET"])
def get_stop_by_token(token):
    """Called when a passenger scans a QR code."""
    row = query_one("SELECT * FROM bus_stop WHERE qr_token = %s", (token,))
    if not row:
        return jsonify({"success": False, "error": "Invalid QR token"}), 404

    # Also return buses serving this stop
    buses = query(
        """
        SELECT b.bus_id, b.bus_number, b.occupancy_status, b.is_active,
               r.route_name, rs.scheduled_time
          FROM route_stop rs
          JOIN bus b ON b.route_id = rs.route_id
          JOIN route r ON r.route_id = rs.route_id
         WHERE rs.stop_id = %s
         ORDER BY rs.scheduled_time
        """,
        (row["stop_id"],),
    )
    for bus in buses:
        if bus.get("scheduled_time") is not None:
            bus["scheduled_time"] = str(bus["scheduled_time"])

    return jsonify({"success": True, "stop": row, "buses": buses})


@stops_bp.route("/api/stops", methods=["POST"])
def create_stop():
    data = request.get_json(force=True, silent=True) or {}
    required = ["name", "village", "latitude", "longitude"]
    if not all(k in data for k in required):
        return jsonify({"success": False, "error": f"Required: {required}"}), 400

    import uuid
    token = data.get("qr_token") or f"qr-{uuid.uuid4().hex[:8]}"
    stop_id = execute(
        "INSERT INTO bus_stop (name, village, latitude, longitude, qr_token) VALUES (%s,%s,%s,%s,%s)",
        (data["name"], data["village"], data["latitude"], data["longitude"], token),
    )
    _generate_qr_image(token)
    return jsonify({"success": True, "stop_id": stop_id, "qr_token": token}), 201


@stops_bp.route("/api/stops/<int:stop_id>/qr", methods=["GET"])
def get_qr(stop_id):
    """Download the QR code PNG for a stop."""
    row = query_one("SELECT qr_token FROM bus_stop WHERE stop_id = %s", (stop_id,))
    if not row:
        return jsonify({"success": False, "error": "Stop not found"}), 404

    token = row["qr_token"]
    url = QR_STOP_URL.format(token=token)
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png", download_name=f"qr-stop-{stop_id}.png")


@stops_bp.route("/api/stops/nearby", methods=["GET"])
def nearby_stops():
    """
    Nearby Bus Stop Finder (Supporting Feature).
    GET /api/stops/nearby?lat=8.90&lng=77.54&radius=5000
    Returns stops within `radius` metres, sorted by distance.
    """
    lat    = request.args.get("lat",    type=float)
    lng    = request.args.get("lng",    type=float)
    radius = request.args.get("radius", type=float, default=5000)

    if lat is None or lng is None:
        return jsonify({"success": False, "error": "lat and lng required"}), 400

    all_stops = query("SELECT stop_id, name, village, latitude, longitude FROM bus_stop")
    nearby = []
    for s in all_stops:
        dist = haversine(lat, lng, float(s["latitude"]), float(s["longitude"]))
        if dist <= radius:
            s["distance_m"] = round(dist)
            nearby.append(s)

    nearby.sort(key=lambda x: x["distance_m"])
    return jsonify({"success": True, "stops": nearby})


@stops_bp.route("/api/stops/<int:stop_id>", methods=["DELETE"])
def delete_stop(stop_id):
    execute("DELETE FROM bus_stop WHERE stop_id = %s", (stop_id,))
    return jsonify({"success": True})
