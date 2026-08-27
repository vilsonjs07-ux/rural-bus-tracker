# api/eta.py — ETA endpoint
from flask import Blueprint, request, jsonify
from engine.eta_predictor import compute_eta

eta_bp = Blueprint("eta", __name__)


@eta_bp.route("/api/eta", methods=["GET"])
def get_eta():
    """
    GET /api/eta?bus_id=1&stop_id=5
    Returns ETA in minutes, distance, speed, delay factor, and source.
    """
    bus_id  = request.args.get("bus_id",  type=int)
    stop_id = request.args.get("stop_id", type=int)

    if not bus_id or not stop_id:
        return jsonify({"success": False, "error": "bus_id and stop_id required"}), 400

    result = compute_eta(bus_id, stop_id)
    return jsonify({"success": True, **result})
