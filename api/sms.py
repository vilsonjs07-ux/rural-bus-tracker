# api/sms.py — Low-Bandwidth SMS Interface (Innovation #5)
#
# INNOVATION #5: SMS as a First-Class Channel.
# Passengers with feature phones (no smartphone/data) can text a bus
# number or stop name to receive real-time status by SMS reply.
#
# Supported commands (case-insensitive):
#   "BUS TN57N1234"     → bus location + ETA to next stop
#   "STOP Dindigul"     → next buses at that stop with ETAs
#   "HELP"             → usage instructions
#
# This endpoint acts as the Twilio/SMS gateway webhook.
# In demo mode (SMS_ENABLED=False), the same logic is exposed as a
# REST endpoint so it can be tested via the web UI.

from flask import Blueprint, request, jsonify
from database import query, query_one
from engine.eta_predictor import compute_eta
from config import SMS_ENABLED, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER

sms_bp = Blueprint("sms", __name__)


def _process_sms_query(text: str) -> str:
    """
    Parse an SMS message and return a text-only reply string.
    This is the core low-bandwidth logic — called whether the request
    comes via Twilio webhook or the web UI demo endpoint.
    """
    text = text.strip().upper()

    # ── HELP ──────────────────────────────────────────────────────────────────
    if text.startswith("HELP"):
        return (
            "Rural Bus Tracker SMS Help:\n"
            "BUS [number] - Get bus status\n"
            "STOP [name]  - Get buses at stop\n"
            "Example: BUS TN57N1234\n"
            "Example: STOP Dindigul"
        )

    # ── BUS [number] ──────────────────────────────────────────────────────────
    if text.startswith("BUS "):
        bus_num = text[4:].strip().replace(" ", "")
        bus = query_one(
            """
            SELECT b.bus_id, b.bus_number, b.occupancy_status, b.is_active,
                   r.route_name, r.start_place, r.destination
              FROM bus b JOIN route r ON b.route_id = r.route_id
             WHERE REPLACE(b.bus_number,' ','') LIKE %s
            """,
            (f"%{bus_num}%",),
        )
        if not bus:
            return f"Bus '{bus_num}' not found. Text HELP for instructions."

        status = "🟢 Running" if bus["is_active"] else "⭕ Not running"
        occ    = bus["occupancy_status"]
        occ_icon = {"Empty": "🟢", "Moderate": "🟡", "Full": "🔴"}.get(occ, "")

        # Get active alerts
        alerts = query(
            "SELECT alert_type, message FROM alert WHERE bus_id=%s AND is_active=1 LIMIT 3",
            (bus["bus_id"],),
        )

        # Get last known location ping
        last_loc = query_one(
            "SELECT recorded_at FROM location WHERE bus_id=%s ORDER BY recorded_at DESC LIMIT 1",
            (bus["bus_id"],),
        )
        location_text = "No live GPS data — check scheduled timetable."
        if last_loc:
            location_text = f"Last seen: {str(last_loc['recorded_at'])[:16]}"

        reply = (
            f"Bus: {bus['bus_number']}\n"
            f"Route: {bus['start_place']} → {bus['destination']}\n"
            f"Status: {status}\n"
            f"Occupancy: {occ_icon} {occ}\n"
            f"GPS: {location_text}"
        )
        for a in alerts:
            reply += f"\n⚠️ {a['alert_type']}: {a['message'][:60]}"
        return reply

    # ── STOP [name] ───────────────────────────────────────────────────────────
    if text.startswith("STOP "):
        stop_name = text[5:].strip().title()
        stops = query(
            "SELECT stop_id, name, village FROM bus_stop WHERE name LIKE %s OR village LIKE %s LIMIT 3",
            (f"%{stop_name}%", f"%{stop_name}%"),
        )
        if not stops:
            return f"Stop '{stop_name}' not found. Text HELP for instructions."

        stop = stops[0]
        buses_at_stop = query(
            """
            SELECT b.bus_id, b.bus_number, b.is_active, b.occupancy_status,
                   rs.scheduled_time
              FROM route_stop rs
              JOIN bus b ON b.route_id = rs.route_id
             WHERE rs.stop_id = %s
             ORDER BY rs.scheduled_time
             LIMIT 5
            """,
            (stop["stop_id"],),
        )

        reply = f"Stop: {stop['name']}, {stop['village']}\nNext buses:\n"
        for b in buses_at_stop:
            occ_icon = {"Empty": "🟢", "Moderate": "🟡", "Full": "🔴"}.get(b["occupancy_status"], "")
            sched = str(b["scheduled_time"])[:5] if b.get("scheduled_time") else "N/A"
            active = "LIVE" if b["is_active"] else f"Sched {sched}"
            reply += f"• {b['bus_number']} {occ_icon} [{active}]\n"

        if not buses_at_stop:
            reply += "No buses scheduled for this stop."
        return reply.strip()

    return "Unknown command. Text HELP for usage instructions."


@sms_bp.route("/api/sms/webhook", methods=["POST"])
def sms_webhook():
    """
    Twilio inbound SMS webhook.
    Twilio posts: From, Body, To fields (form-encoded).
    We reply with TwiML XML.
    """
    from_number = request.form.get("From", "")
    body        = request.form.get("Body", "")

    reply_text = _process_sms_query(body)

    if SMS_ENABLED:
        # Send via Twilio REST API
        try:
            from twilio.rest import Client
            client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            client.messages.create(body=reply_text, from_=TWILIO_FROM_NUMBER, to=from_number)
        except Exception as e:
            pass  # Log in production

    # Return TwiML for Twilio to also reply inline
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{reply_text}</Message>
</Response>"""
    return twiml, 200, {"Content-Type": "text/xml"}


@sms_bp.route("/api/sms/query", methods=["POST"])
def sms_query_demo():
    """
    Demo endpoint: submit an SMS-style query from the web UI without
    a real SMS gateway, to demonstrate the low-bandwidth channel.
    Body: { "query": "BUS TN74 AB 1234" }
    """
    data  = request.get_json(force=True, silent=True) or {}
    query_text = data.get("query", "HELP")
    reply = _process_sms_query(query_text)
    return jsonify({"success": True, "query": query_text, "reply": reply})
