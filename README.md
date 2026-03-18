# DevOps Server Log Anomaly Detector

A **Data Science** project that analyzes DevOps server logs to detect anomalies using Machine Learning. Built as a Final Year BCA project.

---

## 🎯 Project Overview

This system generates synthetic server logs (Apache Combined format), extracts time-windowed features, and uses an **ensemble of three ML models** to detect anomalous patterns:

| Model | Technique | Type |
|-------|-----------|------|
| **Isolation Forest** | Tree-based isolation | Unsupervised |
| **Local Outlier Factor (LOF)** | Density-based outlier detection | Unsupervised |
| **Autoencoder** | Neural network reconstruction error | Deep Learning |

An **ensemble voting** mechanism combines all three models — a time window is flagged as anomalous only when at least 2 out of 3 models agree.

### Anomaly Types Detected
- 🔴 **DDoS-like traffic bursts** — sudden spike in requests from narrow IP ranges
- 🟠 **Error rate spikes** — unusual increase in 4xx/5xx HTTP status codes
- 🟡 **Path traversal attacks** — requests to suspicious endpoints (e.g., `/etc/passwd`)
- 🔵 **Slow response anomalies** — abnormally high server response times

---

## 🏗 Architecture

```
finalyearproject/
├── main.py                 # CLI entry point (generate/train/predict/dashboard)
├── app.py                  # Flask web dashboard + REST API
├── config.py               # Central configuration
├── log_generator.py        # Synthetic log generator
├── log_parser.py           # Log parsing & feature extraction
├── anomaly_detector.py     # ML models (IF, LOF, Autoencoder)
├── requirements.txt        # Python dependencies
├── templates/
│   └── dashboard.html      # Web dashboard template
├── static/
│   ├── css/style.css       # Dashboard styles (dark theme)
│   └── js/dashboard.js     # Chart.js visualizations
├── data/                   # Generated logs & processed data
├── models/                 # Saved trained models
└── README.md               # This file
```

---

## ⚙ Installation

### Prerequisites
- Python 3.9 or higher
- pip package manager

### Setup

```bash
# 1. Navigate to project directory
cd finalyearproject

# 2. (Optional) Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 🚀 Usage

### Quick Start (CLI)

```bash
# Step 1: Generate synthetic server logs (50,000 lines)
python main.py generate

# Step 2: Parse logs and train ML models
python main.py train

# Step 3: Run anomaly detection
python main.py predict

# Step 4: Launch web dashboard
python main.py dashboard
```

Then open **http://localhost:5000** in your browser.

### Web Dashboard

The dashboard provides:
- **Overview cards** — Total requests, anomaly count, error rate, avg response time
- **Anomaly Timeline** — Interactive time-series chart with anomaly markers
- **Model Comparison** — Side-by-side comparison of all three models
- **Feature Radar** — Normal vs anomalous feature comparison
- **Anomaly Table** — Detailed list of all detected anomalies
- **File Upload** — Upload and analyze your own server logs

### CLI Options

```bash
# Generate with custom settings
python main.py generate --lines 100000 --anomaly-ratio 0.1

# Train on custom log file
python main.py train --log-file /path/to/your/server.log

# Launch dashboard on custom port
python main.py dashboard --port 8080
```

---

## 📊 Features Extracted

For each 5-minute time window, the following 12 features are extracted:

| # | Feature | Description |
|---|---------|-------------|
| 1 | `request_count` | Total number of HTTP requests |
| 2 | `error_rate` | Fraction of 4xx + 5xx responses |
| 3 | `avg_response_time` | Mean server response time (ms) |
| 4 | `max_response_time` | Maximum response time in window |
| 5 | `unique_ips` | Count of unique source IP addresses |
| 6 | `bytes_transferred` | Total bytes served |
| 7 | `get_ratio` | Fraction of GET requests |
| 8 | `post_ratio` | Fraction of POST requests |
| 9 | `status_4xx_rate` | Rate of client error responses |
| 10 | `status_5xx_rate` | Rate of server error responses |
| 11 | `unique_endpoints` | Count of distinct URLs accessed |
| 12 | `requests_per_ip` | Average requests per unique IP |

---

## 🔬 Model Details

### Isolation Forest
- **Algorithm**: Randomly partitions data using trees; anomalies require fewer splits to isolate
- **Parameters**: 200 estimators, 5% contamination
- **Strength**: Fast, handles high-dimensional data

### Local Outlier Factor (LOF)
- **Algorithm**: Measures local density deviation of data points relative to neighbors
- **Parameters**: 20 neighbors, 5% contamination
- **Strength**: Detects local anomalies missed by global methods

### Autoencoder
- **Architecture**: Input → 32 → 16 → 8 (bottleneck) → 16 → 32 → Output
- **Training**: 50 epochs, MSE loss, Adam optimizer
- **Detection**: Anomalies have high reconstruction error (>95th percentile)
- **Strength**: Learns complex non-linear patterns

### Ensemble
- **Method**: Majority voting — at least 2/3 models must agree
- **Combined Score**: Normalized average of individual model scores

---

## 🌐 REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats` | Summary statistics |
| GET | `/api/anomalies` | List of anomalous time windows |
| GET | `/api/timeline` | Time-series data for charts |
| GET | `/api/model_comparison` | Per-model anomaly counts |
| GET | `/api/feature_distribution` | Normal vs anomaly feature stats |
| POST | `/api/generate` | Generate logs, train, and predict |
| POST | `/api/detect` | Upload custom log file for analysis |

---

## 🛠 Technologies Used

- **Python 3.x** — Core programming language
- **Flask** — Web framework for dashboard
- **pandas / NumPy** — Data processing
- **scikit-learn** — Isolation Forest, LOF, StandardScaler
- **TensorFlow / Keras** — Autoencoder neural network
- **Chart.js** — Interactive web visualizations
- **HTML / CSS / JavaScript** — Frontend dashboard

---

## 📝 License

This project is developed as a Final Year BCA project for educational purposes.
