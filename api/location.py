# =============================================================
# api/location.py — GPS Location Ingestion & Retrieval
#
# POST /api/location       — store a single GPS ping (driver or passenger)
# GET  /api/location?bus_id=X   — aggregated position for one bus
# GET  /api/location?all=1      — positions for ALL active buses
# =============================================================

from flask import Blueprint, request, jsonify, session
from database import execute, query_one
from engine.crowd_gps import get_aggregated_position, get_all_aggregated_positions
from engine.confidence import compute_confidence, confidence_label
from engine.deviation import check_and_flag_deviation

location_bp = Blueprint("location", __name__)


@location_bp.route("/api/location", methods=["POST"])
def ingest_location():
    """
    Accept a GPS ping from the driver's or passenger's mobile browser.

    Expected JSON body:
      { "bus_id": 1, "latitude": 8.90, "longitude": 77.54,
        "source_type": "driver_ping",       -- or "passenger_ping"
        "accuracy_radius": 12.5,            -- metres (from device)
        "speed_kmh": 40.0,                  -- optional
        "heading": 180.0 }                  -- optional degrees
    """
    data = request.get_json(force=True, silent=True) or {}

    bus_id      = data.get("bus_id")
    lat         = data.get("latitude")
    lng         = data.get("longitude")
    source_type = data.get("source_type", "driver_ping")
    accuracy    = data.get("accuracy_radius")
    speed       = data.get("speed_kmh")
    heading     = data.get("heading")

    if not all([bus_id, lat, lng]):
        return jsonify({"success": False, "error": "bus_id, latitude, longitude required"}), 400

    if source_type not in ("driver_ping", "passenger_ping"):
        source_type = "driver_ping"

    # Store raw ping
    ping_id = execute(
        """
        INSERT INTO location
          (bus_id, latitude, longitude, source_type, accuracy_radius, speed_kmh, heading)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (bus_id, lat, lng, source_type, accuracy, speed, heading),
    )

    # Run deviation check on every new ping (Innovation #3)
    dev_result = check_and_flag_deviation(int(bus_id), float(lat), float(lng))

    # Compute confidence for this ping position (Innovation #2)
    confidence = compute_confidence(
        bus_id=int(bus_id),
        latitude=float(lat),
        longitude=float(lng),
        last_ping_age_seconds=0,
        avg_accuracy_radius=float(accuracy) if accuracy else None,
    )

    # Update confidence score on the stored ping
    execute(
        "UPDATE location SET confidence_score = %s WHERE id = %s",
        (confidence, ping_id),
    )

    return jsonify({
        "success":      True,
        "ping_id":      ping_id,
        "confidence":   confidence,
        "deviation":    dev_result,
    })


@location_bp.route("/api/location", methods=["GET"])
def get_location():
    """
    Return the current aggregated position + confidence score for a bus
    (or all active buses).
    """
    bus_id = request.args.get("bus_id")
    all_buses = request.args.get("all")

    if all_buses:
        positions = get_all_aggregated_positions()
        result = []
        for bid, pos in positions.items():
            # Fetch bus metadata
            bus = query_one(
                """
                SELECT b.bus_number, b.occupancy_status,
                       r.route_name, r.start_place, r.destination
                  FROM bus b JOIN route r ON b.route_id = r.route_id
                 WHERE b.bus_id = %s
                """,
                (bid,),
            )
            # Compute confidence
            avg_acc = None
            if pos["raw_pings"]:
                radii = [p.get("accuracy_radius") for p in pos["raw_pings"] if p.get("accuracy_radius")]
                if radii:
                    avg_acc = sum(radii) / len(radii)

            conf = compute_confidence(
                bus_id=int(bid),
                latitude=pos["latitude"],
                longitude=pos["longitude"],
                last_ping_age_seconds=pos["last_ping_age_seconds"],
                avg_accuracy_radius=avg_acc,
            )
            entry = {
                "bus_id":           bid,
                "latitude":         pos["latitude"],
                "longitude":        pos["longitude"],
                "confidence":       conf,
                "confidence_label": confidence_label(conf),
                "total_pings":      pos["total_pings"],
                "driver_pings":     pos["driver_ping_count"],
                "passenger_pings":  pos["passenger_ping_count"],
                "age_seconds":      pos["last_ping_age_seconds"],
            }
            if bus:
                entry.update(bus)
            result.append(entry)

        return jsonify({"success": True, "buses": result})

    if not bus_id:
        return jsonify({"success": False, "error": "Provide bus_id or all=1"}), 400

    pos = get_aggregated_position(int(bus_id))
    if not pos:
        # No live data — return scheduled info (Innovation #5: graceful fallback)
        scheduled = query_one(
            """
            SELECT rs.stop_id, rs.scheduled_time, bs.name AS stop_name
              FROM route_stop rs
              JOIN bus b ON b.route_id = rs.route_id
              JOIN bus_stop bs ON bs.stop_id = rs.stop_id
             WHERE b.bus_id = %s
             ORDER BY rs.stop_order ASC
             LIMIT 1
            """,
            (bus_id,),
        )
        return jsonify({
            "success":        False,
            "live":           False,
            "fallback":       "scheduled",
            "scheduled_info": scheduled,
            "message":        "No live GPS data — showing scheduled timetable",
        })

    avg_acc = None
    if pos["raw_pings"]:
        radii = [p.get("accuracy_radius") for p in pos["raw_pings"] if p.get("accuracy_radius")]
        if radii:
            avg_acc = sum(radii) / len(radii)

    conf = compute_confidence(
        bus_id=int(bus_id),
        latitude=pos["latitude"],
        longitude=pos["longitude"],
        last_ping_age_seconds=pos["last_ping_age_seconds"],
        avg_accuracy_radius=avg_acc,
    )

    return jsonify({
        "success":          True,
        "live":             True,
        "bus_id":           bus_id,
        "latitude":         pos["latitude"],
        "longitude":        pos["longitude"],
        "confidence":       conf,
        "confidence_label": confidence_label(conf),
        "total_pings":      pos["total_pings"],
        "driver_pings":     pos["driver_ping_count"],
        "passenger_pings":  pos["passenger_ping_count"],
        "age_seconds":      pos["last_ping_age_seconds"],
    })
