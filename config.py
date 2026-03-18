"""
DevOps Server Log Anomaly Detector - Configuration
Central configuration for file paths, model hyperparameters, and log patterns.
"""
import os

# ─── Project Paths ──────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODEL_DIR = os.path.join(BASE_DIR, "models")

RAW_LOG_FILE = os.path.join(DATA_DIR, "server_logs.log")
PARSED_CSV = os.path.join(DATA_DIR, "parsed_features.csv")
ANOMALY_RESULTS_CSV = os.path.join(DATA_DIR, "anomaly_results.csv")

# Create directories if they don't exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)

# ─── Log Generator Settings ────────────────────────────────────
LOG_LINES = 50_000              # Total log lines to generate
ANOMALY_RATIO = 0.05            # 5% anomalous log entries
LOG_FORMAT = "combined"         # Apache Combined Log Format

# Normal traffic patterns
NORMAL_STATUS_CODES = [200, 200, 200, 200, 200, 201, 204, 301, 302, 304]
ANOMALY_STATUS_CODES = [400, 401, 403, 404, 404, 500, 502, 503]

NORMAL_ENDPOINTS = [
    "/", "/index.html", "/about", "/contact", "/api/v1/users",
    "/api/v1/products", "/api/v1/orders", "/dashboard", "/login",
    "/static/css/style.css", "/static/js/app.js", "/images/logo.png",
    "/api/v1/health", "/api/v1/status", "/docs", "/favicon.ico",
]

ANOMALY_ENDPOINTS = [
    "/admin", "/wp-admin", "/phpmyadmin", "/.env", "/etc/passwd",
    "/api/v1/../../etc/shadow", "/shell.php", "/cmd.exe",
    "/api/v1/users?id=1 OR 1=1", "/backup.sql", "/debug/vars",
]

HTTP_METHODS = ["GET", "GET", "GET", "GET", "POST", "PUT", "DELETE", "HEAD"]

# ─── Log Parser Settings ───────────────────────────────────────
TIME_WINDOW_MINUTES = 5          # Aggregate features per 5-min window
LOG_REGEX = (
    r'(?P<ip>\d+\.\d+\.\d+\.\d+) - - '
    r'\[(?P<timestamp>[^\]]+)\] '
    r'"(?P<method>\w+) (?P<endpoint>[^\s]+) HTTP/[^"]+" '
    r'(?P<status>\d+) (?P<bytes>\d+) '
    r'"(?P<referrer>[^"]*)" "(?P<user_agent>[^"]*)" '
    r'(?P<response_time>\d+)'
)

# ─── Anomaly Detector Settings ─────────────────────────────────
# Isolation Forest
IF_CONTAMINATION = 0.05
IF_N_ESTIMATORS = 200
IF_RANDOM_STATE = 42

# Local Outlier Factor
LOF_N_NEIGHBORS = 20
LOF_CONTAMINATION = 0.05

# Autoencoder
AE_ENCODING_DIM = 8
AE_EPOCHS = 50
AE_BATCH_SIZE = 32
AE_VALIDATION_SPLIT = 0.1
AE_THRESHOLD_PERCENTILE = 95    # Reconstruction error percentile for anomaly

# Ensemble
ENSEMBLE_THRESHOLD = 2           # At least 2 of 3 models must agree

# ─── Feature Columns ──────────────────────────────────────────
FEATURE_COLUMNS = [
    "request_count",
    "error_rate",
    "avg_response_time",
    "max_response_time",
    "unique_ips",
    "bytes_transferred",
    "get_ratio",
    "post_ratio",
    "status_4xx_rate",
    "status_5xx_rate",
    "unique_endpoints",
    "requests_per_ip",
]

# ─── Flask Settings ────────────────────────────────────────────
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = True
