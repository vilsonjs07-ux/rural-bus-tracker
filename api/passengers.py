# api/passengers.py — Passenger registration and login
import bcrypt
from flask import Blueprint, request, jsonify, session
from database import query_one, execute

passengers_bp = Blueprint("passengers", __name__)


@passengers_bp.route("/api/passengers/register", methods=["POST"])
def register():
    data = request.get_json(force=True, silent=True) or {}
    if not all(k in data for k in ["name", "phone", "password"]):
        return jsonify({"success": False, "error": "name, phone, password required"}), 400

    existing = query_one("SELECT id FROM passenger WHERE phone = %s", (data["phone"],))
    if existing:
        return jsonify({"success": False, "error": "Phone already registered"}), 409

    pw_hash = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt()).decode()
    pid = execute(
        "INSERT INTO passenger (name, phone, password_hash) VALUES (%s,%s,%s)",
        (data["name"], data["phone"], pw_hash),
    )
    return jsonify({"success": True, "passenger_id": pid}), 201


@passengers_bp.route("/api/passengers/login", methods=["POST"])
def login():
    data = request.get_json(force=True, silent=True) or {}
    phone    = data.get("phone", "").strip()
    password = data.get("password", "")

    row = query_one("SELECT * FROM passenger WHERE phone = %s", (phone,))
    if not row or not bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
        return jsonify({"success": False, "error": "Invalid credentials"}), 401

    session["role"]         = "passenger"
    session["passenger_id"] = row["id"]
    session["name"]         = row["name"]
    return jsonify({"success": True, "name": row["name"], "passenger_id": row["id"]})


@passengers_bp.route("/api/passengers/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True})
