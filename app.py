# =============================================================
# app.py — Flask Application Entry Point
#
# Registers all API blueprints and serves HTML templates for the
# three user-role frontends: Passenger, Driver, and Admin.
# =============================================================

from flask import Flask, render_template, session, redirect, url_for, request, jsonify
import bcrypt
from config import SECRET_KEY, DEBUG, PORT, ADMIN_USERNAME, ADMIN_PASSWORD
from database import close_db, query, query_one

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# ── Register database teardown ────────────────────────────────────────────────
app.teardown_appcontext(close_db)

# ── Register API blueprints ───────────────────────────────────────────────────
from api.location   import location_bp
from api.buses      import buses_bp
from api.routes_api import routes_bp
from api.drivers    import drivers_bp
from api.alerts     import alerts_bp
from api.eta        import eta_bp
from api.feedback   import feedback_bp
from api.stops      import stops_bp
from api.passengers import passengers_bp
from api.weather    import weather_bp
from api.sms        import sms_bp

for bp in [location_bp, buses_bp, routes_bp, drivers_bp, alerts_bp,
           eta_bp, feedback_bp, stops_bp, passengers_bp, weather_bp, sms_bp]:
    app.register_blueprint(bp)

# ══════════════════════════════════════════════════════════════════════════════
# Page Routes — render HTML templates
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    """Landing page — role selector."""
    return render_template("index.html")


# ── Passenger pages ────────────────────────────────────────────────────────────
@app.route("/passenger/")
@app.route("/passenger/map")
def passenger_map():
    return render_template("passenger/index.html")


@app.route("/passenger/stop")
def passenger_stop():
    """Opened when passenger scans a QR code at a bus stop."""
    token = request.args.get("token", "")
    return render_template("passenger/stop.html", token=token)


@app.route("/passenger/nearby")
def passenger_nearby():
    return render_template("passenger/nearby.html")


# ── Driver pages ───────────────────────────────────────────────────────────────
@app.route("/driver/")
@app.route("/driver/app")
def driver_app():
    return render_template("driver/index.html")


# ── Admin pages ────────────────────────────────────────────────────────────────
def admin_required(f):
    """Decorator: redirect to admin login if not authenticated as admin."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["role"]  = "admin"
            session["name"]  = "Administrator"
            return redirect(url_for("admin_dashboard"))
        error = "Invalid credentials"
    return render_template("admin/login.html", error=error)


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin/")
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    # Quick stats for the dashboard cards
    stats = {
        "total_buses":   (query_one("SELECT COUNT(*) AS c FROM bus") or {}).get("c", 0),
        "active_buses":  (query_one("SELECT COUNT(*) AS c FROM bus WHERE is_active=1") or {}).get("c", 0),
        "total_routes":  (query_one("SELECT COUNT(*) AS c FROM route") or {}).get("c", 0),
        "total_drivers": (query_one("SELECT COUNT(*) AS c FROM driver") or {}).get("c", 0),
        "active_alerts": (query_one("SELECT COUNT(*) AS c FROM alert WHERE is_active=1") or {}).get("c", 0),
    }
    return render_template("admin/index.html", stats=stats)


@app.route("/admin/buses")
@admin_required
def admin_buses():
    buses = query(
        """
        SELECT b.bus_id, b.bus_number, b.occupancy_status, b.is_active,
               r.route_name, d.name AS driver_name
          FROM bus b
          JOIN route r ON b.route_id = r.route_id
          LEFT JOIN driver d ON b.driver_id = d.driver_id
         ORDER BY b.bus_id
        """
    )
    routes  = query("SELECT route_id, route_name FROM route ORDER BY route_id")
    drivers = query("SELECT driver_id, name FROM driver ORDER BY driver_id")
    return render_template("admin/buses.html", buses=buses, routes=routes, drivers=drivers)


@app.route("/admin/routes")
@admin_required
def admin_routes():
    routes = query("SELECT route_id, route_name, start_place, destination, distance_km FROM route ORDER BY route_id")
    return render_template("admin/routes.html", routes=routes)


@app.route("/admin/drivers")
@admin_required
def admin_drivers():
    drivers = query("SELECT driver_id, name, phone FROM driver ORDER BY driver_id")
    return render_template("admin/drivers.html", drivers=drivers)


@app.route("/admin/stops")
@admin_required
def admin_stops():
    stops = query("SELECT * FROM bus_stop ORDER BY stop_id")
    return render_template("admin/stops.html", stops=stops)


@app.route("/admin/alerts")
@admin_required
def admin_alerts():
    alerts = query(
        """
        SELECT a.id, b.bus_number, a.alert_type, a.message, a.is_active, a.created_at
          FROM alert a JOIN bus b ON b.bus_id = a.bus_id
         ORDER BY a.created_at DESC LIMIT 100
        """
    )
    for a in alerts:
        if a.get("created_at"):
            a["created_at"] = str(a["created_at"])
    return render_template("admin/alerts.html", alerts=alerts)


@app.route("/admin/trips")
@admin_required
def admin_trips():
    trips = query(
        """
        SELECT t.trip_id, b.bus_number, d.name AS driver_name,
               t.start_time, t.end_time, t.status
          FROM trip t
          JOIN bus b ON b.bus_id = t.bus_id
          JOIN driver d ON d.driver_id = t.driver_id
         ORDER BY t.start_time DESC LIMIT 100
        """
    )
    for t in trips:
        for k in ["start_time", "end_time"]:
            if t.get(k):
                t[k] = str(t[k])
    return render_template("admin/trips.html", trips=trips)


# ══════════════════════════════════════════════════════════════════════════════
# Run
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=DEBUG, port=PORT, host="0.0.0.0")
