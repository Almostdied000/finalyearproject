"""
DevOps Server Log Anomaly Detector - Flask Web Dashboard
Provides a web UI and REST API for viewing and running anomaly detection.
"""
import os
import json
from datetime import datetime

import pandas as pd
import numpy as np
from flask import Flask, render_template, request, jsonify, redirect, url_for

import config
from log_generator import generate_logs
from log_parser import parse_log_file, extract_features, save_features, load_features
from anomaly_detector import AnomalyDetector

app = Flask(__name__)
detector = AnomalyDetector()


def _load_results():
    """Load the anomaly results CSV if it exists."""
    if os.path.exists(config.ANOMALY_RESULTS_CSV):
        df = pd.read_csv(config.ANOMALY_RESULTS_CSV, parse_dates=["window_start"])
        return df
    return None


def _get_stats(results_df):
    """Compute summary statistics from the results DataFrame."""
    if results_df is None or results_df.empty:
        return {
            "total_windows": 0,
            "anomaly_count": 0,
            "anomaly_rate": 0,
            "avg_response_time": 0,
            "total_requests": 0,
            "avg_error_rate": 0,
        }
    return {
        "total_windows": int(len(results_df)),
        "anomaly_count": int(results_df["ensemble_anomaly"].sum()),
        "anomaly_rate": round(float(results_df["ensemble_anomaly"].mean() * 100), 1),
        "avg_response_time": round(float(results_df["avg_response_time"].mean()), 1),
        "total_requests": int(results_df["request_count"].sum()),
        "avg_error_rate": round(float(results_df["error_rate"].mean() * 100), 2),
    }


# ─── Web Routes ────────────────────────────────────────────────

@app.route("/")
def dashboard():
    """Render the main dashboard page."""
    results = _load_results()
    has_data = results is not None and not results.empty
    stats = _get_stats(results) if has_data else None
    return render_template("dashboard.html", has_data=has_data, stats=stats)


# ─── API Routes ────────────────────────────────────────────────

@app.route("/api/stats")
def api_stats():
    """Return summary statistics as JSON."""
    results = _load_results()
    stats = _get_stats(results)
    return jsonify(stats)


@app.route("/api/anomalies")
def api_anomalies():
    """Return list of anomalous time windows as JSON."""
    results = _load_results()
    if results is None:
        return jsonify([])

    anomalies = results[results["ensemble_anomaly"] == 1].copy()
    anomalies["window_start"] = anomalies["window_start"].dt.strftime("%Y-%m-%d %H:%M")

    cols = ["window_start", "request_count", "error_rate", "avg_response_time",
            "unique_ips", "anomaly_score", "if_anomaly", "lof_anomaly", "ae_anomaly"]
    available_cols = [c for c in cols if c in anomalies.columns]

    records = anomalies[available_cols].round(4).to_dict(orient="records")
    return jsonify(records)


@app.route("/api/timeline")
def api_timeline():
    """Return time-series data for anomaly timeline chart."""
    results = _load_results()
    if results is None:
        return jsonify({"labels": [], "datasets": {}})

    results = results.sort_values("window_start")

    data = {
        "labels": results["window_start"].dt.strftime("%Y-%m-%d %H:%M").tolist(),
        "request_count": results["request_count"].tolist(),
        "error_rate": (results["error_rate"] * 100).round(2).tolist(),
        "avg_response_time": results["avg_response_time"].round(2).tolist(),
        "anomaly_score": results["anomaly_score"].round(4).tolist(),
        "is_anomaly": results["ensemble_anomaly"].tolist(),
    }
    return jsonify(data)


@app.route("/api/model_comparison")
def api_model_comparison():
    """Return per-model anomaly counts."""
    results = _load_results()
    if results is None:
        return jsonify({})

    comparison = {
        "Isolation Forest": int(results["if_anomaly"].sum()),
        "Local Outlier Factor": int(results["lof_anomaly"].sum()),
        "Autoencoder": int(results["ae_anomaly"].sum()),
        "Ensemble": int(results["ensemble_anomaly"].sum()),
    }
    return jsonify(comparison)


@app.route("/api/feature_distribution")
def api_feature_distribution():
    """Return feature statistics for normal vs anomalous windows."""
    results = _load_results()
    if results is None:
        return jsonify({})

    normal = results[results["ensemble_anomaly"] == 0]
    anomalous = results[results["ensemble_anomaly"] == 1]

    distribution = {}
    for feat in config.FEATURE_COLUMNS:
        distribution[feat] = {
            "normal_mean": round(float(normal[feat].mean()), 2) if len(normal) > 0 else 0,
            "normal_std": round(float(normal[feat].std()), 2) if len(normal) > 0 else 0,
            "anomaly_mean": round(float(anomalous[feat].mean()), 2) if len(anomalous) > 0 else 0,
            "anomaly_std": round(float(anomalous[feat].std()), 2) if len(anomalous) > 0 else 0,
        }
    return jsonify(distribution)


@app.route("/api/generate", methods=["POST"])
def api_generate():
    """Generate synthetic logs, extract features, train, and predict."""
    try:
        # Step 1: Generate logs
        total, anomalies, path = generate_logs()

        # Step 2: Parse and extract features
        raw_df = parse_log_file(path)
        features_df = extract_features(raw_df)
        save_features(features_df)

        # Step 3: Train and predict
        detector.train(features_df)
        results = detector.predict(features_df)
        detector.save_models()
        results.to_csv(config.ANOMALY_RESULTS_CSV, index=False)

        return jsonify({
            "success": True,
            "message": f"Generated {total} logs, detected {int(results['ensemble_anomaly'].sum())} anomalous windows.",
            "stats": _get_stats(results),
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/detect", methods=["POST"])
def api_detect():
    """Upload and analyze a custom log file."""
    try:
        if "logfile" not in request.files:
            return jsonify({"success": False, "message": "No file uploaded."}), 400

        file = request.files["logfile"]
        if file.filename == "":
            return jsonify({"success": False, "message": "Empty filename."}), 400

        # Save uploaded file temporarily
        upload_path = os.path.join(config.DATA_DIR, "uploaded_logs.log")
        file.save(upload_path)

        # Parse and extract features
        raw_df = parse_log_file(upload_path)
        if raw_df.empty:
            return jsonify({"success": False, "message": "Could not parse any log entries from the file."}), 400

        features_df = extract_features(raw_df)

        # Load or train models
        model_path = os.path.join(config.MODEL_DIR, "scaler.pkl")
        if os.path.exists(model_path):
            detector.load_models()
        else:
            detector.train(features_df)
            detector.save_models()

        results = detector.predict(features_df)
        results.to_csv(config.ANOMALY_RESULTS_CSV, index=False)

        return jsonify({
            "success": True,
            "message": f"Analyzed {len(features_df)} time windows, detected {int(results['ensemble_anomaly'].sum())} anomalies.",
            "stats": _get_stats(results),
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


if __name__ == "__main__":
    app.run(host=config.FLASK_HOST, port=config.FLASK_PORT, debug=config.FLASK_DEBUG)
