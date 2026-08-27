# api/buses.py — Bus CRUD API
from flask import Blueprint, request, jsonify
from database import query, query_one, execute

buses_bp = Blueprint("buses", __name__)


@buses_bp.route("/api/buses", methods=["GET"])
def list_buses():
    rows = query(
        """
        SELECT b.bus_id, b.bus_number, b.occupancy_status, b.is_active,
               r.route_name, r.start_place, r.destination,
               d.name AS driver_name, d.phone AS driver_phone
          FROM bus b
          JOIN route r ON b.route_id = r.route_id
          LEFT JOIN driver d ON b.driver_id = d.driver_id
         ORDER BY b.bus_id
        """
    )
    return jsonify({"success": True, "buses": rows})


@buses_bp.route("/api/buses/<int:bus_id>", methods=["GET"])
def get_bus(bus_id):
    row = query_one(
        """
        SELECT b.*, r.route_name, r.start_place, r.destination,
               d.name AS driver_name
          FROM bus b
          JOIN route r ON b.route_id = r.route_id
          LEFT JOIN driver d ON b.driver_id = d.driver_id
         WHERE b.bus_id = %s
        """,
        (bus_id,),
    )
    if not row:
        return jsonify({"success": False, "error": "Bus not found"}), 404
    return jsonify({"success": True, "bus": row})


@buses_bp.route("/api/buses", methods=["POST"])
def create_bus():
    data = request.get_json(force=True, silent=True) or {}
    required = ["bus_number", "route_id"]
    if not all(k in data for k in required):
        return jsonify({"success": False, "error": "bus_number and route_id required"}), 400

    bus_id = execute(
        "INSERT INTO bus (bus_number, route_id, driver_id) VALUES (%s, %s, %s)",
        (data["bus_number"], data["route_id"], data.get("driver_id")),
    )
    return jsonify({"success": True, "bus_id": bus_id}), 201


@buses_bp.route("/api/buses/<int:bus_id>", methods=["PUT"])
def update_bus(bus_id):
    data = request.get_json(force=True, silent=True) or {}
    fields, vals = [], []
    for col in ["bus_number", "route_id", "driver_id", "occupancy_status", "is_active"]:
        if col in data:
            fields.append(f"{col} = %s")
            vals.append(data[col])
    if not fields:
        return jsonify({"success": False, "error": "No fields to update"}), 400
    vals.append(bus_id)
    execute(f"UPDATE bus SET {', '.join(fields)} WHERE bus_id = %s", tuple(vals))
    return jsonify({"success": True})


@buses_bp.route("/api/buses/<int:bus_id>", methods=["DELETE"])
def delete_bus(bus_id):
    execute("DELETE FROM bus WHERE bus_id = %s", (bus_id,))
    return jsonify({"success": True})


@buses_bp.route("/api/buses/<int:bus_id>/occupancy", methods=["POST"])
def update_occupancy(bus_id):
    """Driver sets occupancy: Empty / Moderate / Full."""
    data = request.get_json(force=True, silent=True) or {}
    status = data.get("occupancy_status", "").strip()
    if status not in ("Empty", "Moderate", "Full"):
        return jsonify({"success": False, "error": "Invalid status"}), 400
    execute("UPDATE bus SET occupancy_status = %s WHERE bus_id = %s", (status, bus_id))
    return jsonify({"success": True, "occupancy_status": status})


@buses_bp.route("/api/buses/<int:bus_id>/trip/start", methods=["POST"])
def start_trip(bus_id):
    """Driver starts a trip — marks bus active and creates trip record."""
    bus = query_one("SELECT driver_id FROM bus WHERE bus_id = %s", (bus_id,))
    if not bus:
        return jsonify({"success": False, "error": "Bus not found"}), 404
    execute("UPDATE bus SET is_active = 1 WHERE bus_id = %s", (bus_id,))
    trip_id = execute(
        "INSERT INTO trip (bus_id, driver_id, status) VALUES (%s, %s, 'active')",
        (bus_id, bus["driver_id"]),
    )
    return jsonify({"success": True, "trip_id": trip_id})


@buses_bp.route("/api/buses/<int:bus_id>/trip/end", methods=["POST"])
def end_trip(bus_id):
    """Driver ends a trip."""
    execute("UPDATE bus SET is_active = 0 WHERE bus_id = %s", (bus_id,))
    execute(
        """
        UPDATE trip SET status = 'completed', end_time = NOW()
         WHERE bus_id = %s AND status = 'active'
        """,
        (bus_id,),
    )
    return jsonify({"success": True})
