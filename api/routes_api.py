# api/routes_api.py — Route CRUD (polyline stored as JSON)
import json
from flask import Blueprint, request, jsonify
from database import query, query_one, execute

routes_bp = Blueprint("routes_api", __name__)


@routes_bp.route("/api/routes", methods=["GET"])
def list_routes():
    rows = query("SELECT route_id, route_name, start_place, destination, distance_km FROM route ORDER BY route_id")
    return jsonify({"success": True, "routes": rows})


@routes_bp.route("/api/routes/<int:route_id>", methods=["GET"])
def get_route(route_id):
    row = query_one("SELECT * FROM route WHERE route_id = %s", (route_id,))
    if not row:
        return jsonify({"success": False, "error": "Route not found"}), 404
    if row.get("path_polyline"):
        try:
            row["path_polyline"] = json.loads(row["path_polyline"])
        except Exception:
            pass
    return jsonify({"success": True, "route": row})


@routes_bp.route("/api/routes/<int:route_id>/stops", methods=["GET"])
def get_route_stops(route_id):
    rows = query(
        """
        SELECT bs.stop_id, bs.name, bs.village, bs.latitude, bs.longitude,
               rs.stop_order, rs.scheduled_time
          FROM route_stop rs
          JOIN bus_stop bs ON bs.stop_id = rs.stop_id
         WHERE rs.route_id = %s
         ORDER BY rs.stop_order
        """,
        (route_id,),
    )
    # Convert timedelta to string for JSON serialization
    for r in rows:
        if r.get("scheduled_time") is not None:
            r["scheduled_time"] = str(r["scheduled_time"])
    return jsonify({"success": True, "stops": rows})


@routes_bp.route("/api/routes", methods=["POST"])
def create_route():
    data = request.get_json(force=True, silent=True) or {}
    required = ["route_name", "start_place", "destination", "path_polyline"]
    if not all(k in data for k in required):
        return jsonify({"success": False, "error": "route_name, start_place, destination, path_polyline required"}), 400

    polyline = data["path_polyline"]
    if isinstance(polyline, list):
        polyline = json.dumps(polyline)

    route_id = execute(
        "INSERT INTO route (route_name, start_place, destination, distance_km, path_polyline) VALUES (%s,%s,%s,%s,%s)",
        (data["route_name"], data["start_place"], data["destination"],
         data.get("distance_km", 0), polyline),
    )
    return jsonify({"success": True, "route_id": route_id}), 201


@routes_bp.route("/api/routes/<int:route_id>", methods=["PUT"])
def update_route(route_id):
    data = request.get_json(force=True, silent=True) or {}
    fields, vals = [], []
    for col in ["route_name", "start_place", "destination", "distance_km"]:
        if col in data:
            fields.append(f"{col} = %s")
            vals.append(data[col])
    if "path_polyline" in data:
        pl = data["path_polyline"]
        fields.append("path_polyline = %s")
        vals.append(json.dumps(pl) if isinstance(pl, list) else pl)
    if not fields:
        return jsonify({"success": False, "error": "Nothing to update"}), 400
    vals.append(route_id)
    execute(f"UPDATE route SET {', '.join(fields)} WHERE route_id = %s", tuple(vals))
    return jsonify({"success": True})


@routes_bp.route("/api/routes/<int:route_id>", methods=["DELETE"])
def delete_route(route_id):
    execute("DELETE FROM route WHERE route_id = %s", (route_id,))
    return jsonify({"success": True})
