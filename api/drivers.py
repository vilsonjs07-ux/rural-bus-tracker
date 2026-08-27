# api/drivers.py — Driver CRUD + Auth
import bcrypt
from flask import Blueprint, request, jsonify, session
from database import query, query_one, execute

drivers_bp = Blueprint("drivers", __name__)


@drivers_bp.route("/api/drivers", methods=["GET"])
def list_drivers():
    rows = query("SELECT driver_id, name, phone FROM driver ORDER BY driver_id")
    return jsonify({"success": True, "drivers": rows})


@drivers_bp.route("/api/drivers/<int:driver_id>", methods=["GET"])
def get_driver(driver_id):
    row = query_one("SELECT driver_id, name, phone FROM driver WHERE driver_id = %s", (driver_id,))
    if not row:
        return jsonify({"success": False, "error": "Not found"}), 404
    return jsonify({"success": True, "driver": row})


@drivers_bp.route("/api/drivers", methods=["POST"])
def create_driver():
    data = request.get_json(force=True, silent=True) or {}
    if not all(k in data for k in ["name", "phone", "password"]):
        return jsonify({"success": False, "error": "name, phone, password required"}), 400
    pw_hash = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt()).decode()
    driver_id = execute(
        "INSERT INTO driver (name, phone, password_hash) VALUES (%s, %s, %s)",
        (data["name"], data["phone"], pw_hash),
    )
    return jsonify({"success": True, "driver_id": driver_id}), 201


@drivers_bp.route("/api/drivers/<int:driver_id>", methods=["PUT"])
def update_driver(driver_id):
    data = request.get_json(force=True, silent=True) or {}
    fields, vals = [], []
    for col in ["name", "phone"]:
        if col in data:
            fields.append(f"{col} = %s")
            vals.append(data[col])
    if "password" in data:
        pw_hash = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt()).decode()
        fields.append("password_hash = %s")
        vals.append(pw_hash)
    if not fields:
        return jsonify({"success": False, "error": "Nothing to update"}), 400
    vals.append(driver_id)
    execute(f"UPDATE driver SET {', '.join(fields)} WHERE driver_id = %s", tuple(vals))
    return jsonify({"success": True})


@drivers_bp.route("/api/drivers/<int:driver_id>", methods=["DELETE"])
def delete_driver(driver_id):
    execute("DELETE FROM driver WHERE driver_id = %s", (driver_id,))
    return jsonify({"success": True})


@drivers_bp.route("/api/drivers/login", methods=["POST"])
def driver_login():
    data = request.get_json(force=True, silent=True) or {}
    phone = data.get("phone", "").strip()
    password = data.get("password", "")

    row = query_one("SELECT * FROM driver WHERE phone = %s", (phone,))
    if not row:
        return jsonify({"success": False, "error": "Invalid credentials"}), 401
    if not bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
        return jsonify({"success": False, "error": "Invalid credentials"}), 401

    session["role"]      = "driver"
    session["driver_id"] = row["driver_id"]
    session["name"]      = row["name"]

    # Get assigned bus
    bus = query_one("SELECT bus_id, bus_number FROM bus WHERE driver_id = %s", (row["driver_id"],))
    return jsonify({
        "success":    True,
        "driver_id":  row["driver_id"],
        "name":       row["name"],
        "bus":        bus,
    })


@drivers_bp.route("/api/drivers/register", methods=["POST"])
def driver_register():
    data = request.get_json(force=True, silent=True) or {}
    name     = (data.get("name") or "").strip()
    phone    = (data.get("phone") or "").strip()
    password = data.get("password") or ""
    bus_id   = data.get("bus_id")

    if not name or not phone or not password:
        return jsonify({"success": False, "error": "Name, phone, and password are required"}), 400

    # Check if driver with phone already exists
    existing = query_one("SELECT driver_id FROM driver WHERE phone = %s", (phone,))
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    if existing:
        # Update existing driver's info
        driver_id = existing["driver_id"]
        execute(
            "UPDATE driver SET name = %s, password_hash = %s WHERE driver_id = %s",
            (name, pw_hash, driver_id),
        )
    else:
        driver_id = execute(
            "INSERT INTO driver (name, phone, password_hash) VALUES (%s, %s, %s)",
            (name, phone, pw_hash),
        )

    # Assign bus if selected
    if bus_id:
        # Unassign bus from other drivers if needed, and assign to this driver
        execute("UPDATE bus SET driver_id = %s, is_active = 1 WHERE bus_id = %s", (driver_id, bus_id))

    session["role"]      = "driver"
    session["driver_id"] = driver_id
    session["name"]      = name

    bus = query_one("SELECT bus_id, bus_number FROM bus WHERE driver_id = %s", (driver_id,))
    return jsonify({
        "success":   True,
        "driver_id": driver_id,
        "name":      name,
        "bus":       bus,
    })


@drivers_bp.route("/api/drivers/available-buses", methods=["GET"])
def available_buses():
    buses = query(
        """
        SELECT b.bus_id, b.bus_number, r.route_name, r.start_place, r.destination, d.name AS current_driver
          FROM bus b
          JOIN route r ON b.route_id = r.route_id
          LEFT JOIN driver d ON b.driver_id = d.driver_id
         ORDER BY b.bus_id
        """
    )
    return jsonify({"success": True, "buses": buses})


@drivers_bp.route("/api/drivers/logout", methods=["POST"])
def driver_logout():
    session.clear()
    return jsonify({"success": True})

