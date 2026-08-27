# =============================================================
# config.py — Application-wide configuration constants
#
# Edit DB_* to match your MySQL setup.
# All thresholds drive the innovative engine modules.
# =============================================================

import os
from dotenv import load_dotenv

load_dotenv()

# ── Database ──────────────────────────────────────────────────────────────────
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_NAME = os.getenv("DB_NAME", "rural_bus_tracker")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "admin123")          # Default XAMPP root has no password

# ── Flask ──────────────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "rbt-super-secret-key-change-in-prod")
DEBUG      = os.getenv("DEBUG", "true").lower() == "true"
PORT       = int(os.getenv("PORT", 5000))

# ── Auth ──────────────────────────────────────────────────────────────────────
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"   # Change before production

# ── GPS Aggregation (engine/crowd_gps.py) ─────────────────────────────────────
GPS_WINDOW_SECONDS   = 60     # Consider pings within last N seconds
GPS_CLUSTER_RADIUS_M = 200    # Cluster radius in metres for outlier removal
GPS_MIN_PINGS        = 1      # Minimum pings required to report position

# ── Confidence Scoring (engine/confidence.py) ─────────────────────────────────
CONF_WEIGHT_RECENCY     = 0.40   # 40% weight for ping recency
CONF_WEIGHT_ACCURACY    = 0.30   # 30% weight for device GPS accuracy
CONF_WEIGHT_CONFORMANCE = 0.30   # 30% weight for route conformance
CONF_DECAY_SECONDS      = 300    # Score decays to 0 after 5 minutes of silence

# ── Route Deviation Detection (engine/deviation.py) ───────────────────────────
DEVIATION_THRESHOLD_M  = 250    # Alert if bus > 250 m from expected path
DEVIATION_CONSEC_PINGS = 3      # Consecutive off-route pings before alert fires

# ── ETA Predictor (engine/eta_predictor.py) ───────────────────────────────────
ETA_DEFAULT_SPEED_KMH = 35      # Fallback average speed (km/h) when no recent pings
ETA_FEEDBACK_WINDOW_H = 168     # Hours of feedback history to consider (7 days)
ETA_MAX_DELAY_FACTOR  = 2.0     # Cap delay multiplier at 2× base ETA

# ── Weather API (open-meteo.com — free, no API key needed) ────────────────────
WEATHER_API_URL     = "https://api.open-meteo.com/v1/forecast"
WEATHER_CACHE_SECS  = 600       # Cache weather response for 10 minutes

# ── SMS / Twilio sandbox ──────────────────────────────────────────────────────
SMS_ENABLED        = False                              # Set True with real creds
TWILIO_ACCOUNT_SID = "ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
TWILIO_AUTH_TOKEN  = "your_auth_token_here"
TWILIO_FROM_NUMBER = "+1415XXXXXXX"

# ── App base URL (used for QR code generation) ────────────────────────────────
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:5000")
QR_STOP_URL  = APP_BASE_URL + "/passenger/stop/{token}"

# ── Static QR code output directory ──────────────────────────────────────────
QR_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "static", "qr")
