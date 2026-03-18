"""
DevOps Server Log Anomaly Detector - Log Parser & Feature Extraction
Parses raw Apache-style log files and extracts time-windowed features for ML.
"""
import re
from datetime import datetime
from collections import defaultdict

import pandas as pd
import numpy as np

import config


def parse_log_file(log_path=None):
    """
    Parse a raw log file into a list of structured dictionaries.

    Args:
        log_path: Path to the log file (default: from config).

    Returns:
        pd.DataFrame with columns: ip, timestamp, method, endpoint, status, bytes, response_time, etc.
    """
    log_path = log_path or config.RAW_LOG_FILE
    pattern = re.compile(config.LOG_REGEX)

    records = []
    parse_errors = 0

    print(f"[LOG PARSER] Parsing log file: {log_path}")

    with open(log_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            match = pattern.match(line.strip())
            if match:
                data = match.groupdict()
                try:
                    data["timestamp"] = datetime.strptime(
                        data["timestamp"], "%d/%b/%Y:%H:%M:%S %z"
                    )
                except ValueError:
                    data["timestamp"] = datetime.strptime(
                        data["timestamp"], "%d/%b/%Y:%H:%M:%S +0000"
                    )
                data["status"] = int(data["status"])
                data["bytes"] = int(data["bytes"])
                data["response_time"] = int(data["response_time"])
                records.append(data)
            else:
                parse_errors += 1

    df = pd.DataFrame(records)
    print(f"[LOG PARSER] Parsed {len(df)} entries ({parse_errors} parse errors)")
    return df


def extract_features(df, window_minutes=None):
    """
    Aggregate raw log entries into time-window features for anomaly detection.

    Features per window:
    - request_count: Total requests
    - error_rate: Fraction of 4xx/5xx responses
    - avg_response_time: Mean response time (ms)
    - max_response_time: Max response time (ms)
    - unique_ips: Count of distinct source IPs
    - bytes_transferred: Total bytes transferred
    - get_ratio: Fraction of GET requests
    - post_ratio: Fraction of POST requests
    - status_4xx_rate: Rate of 4xx status codes
    - status_5xx_rate: Rate of 5xx status codes
    - unique_endpoints: Count of distinct endpoints hit
    - requests_per_ip: Avg requests per unique IP

    Args:
        df: DataFrame from parse_log_file
        window_minutes: Time window size in minutes (default: from config)

    Returns:
        pd.DataFrame with one row per time window and feature columns.
    """
    window_minutes = window_minutes or config.TIME_WINDOW_MINUTES

    if df.empty:
        print("[LOG PARSER] WARNING: No data to extract features from.")
        return pd.DataFrame(columns=["window_start"] + config.FEATURE_COLUMNS)

    # Create time windows
    df = df.copy()
    df["window_start"] = df["timestamp"].dt.floor(f"{window_minutes}min")

    features_list = []

    for window, group in df.groupby("window_start"):
        n = len(group)
        errors = group[group["status"] >= 400]
        status_4xx = group[(group["status"] >= 400) & (group["status"] < 500)]
        status_5xx = group[group["status"] >= 500]
        gets = group[group["method"] == "GET"]
        posts = group[group["method"] == "POST"]
        unique_ips = group["ip"].nunique()

        features = {
            "window_start": window,
            "request_count": n,
            "error_rate": len(errors) / n if n > 0 else 0,
            "avg_response_time": group["response_time"].mean(),
            "max_response_time": group["response_time"].max(),
            "unique_ips": unique_ips,
            "bytes_transferred": group["bytes"].sum(),
            "get_ratio": len(gets) / n if n > 0 else 0,
            "post_ratio": len(posts) / n if n > 0 else 0,
            "status_4xx_rate": len(status_4xx) / n if n > 0 else 0,
            "status_5xx_rate": len(status_5xx) / n if n > 0 else 0,
            "unique_endpoints": group["endpoint"].nunique(),
            "requests_per_ip": n / unique_ips if unique_ips > 0 else 0,
        }
        features_list.append(features)

    result = pd.DataFrame(features_list)
    result = result.sort_values("window_start").reset_index(drop=True)

    print(f"[LOG PARSER] Extracted features for {len(result)} time windows")
    return result


def save_features(features_df, output_path=None):
    """Save extracted features to CSV."""
    output_path = output_path or config.PARSED_CSV
    features_df.to_csv(output_path, index=False)
    print(f"[LOG PARSER] Features saved to {output_path}")
    return output_path


def load_features(input_path=None):
    """Load previously saved features from CSV."""
    input_path = input_path or config.PARSED_CSV
    df = pd.read_csv(input_path, parse_dates=["window_start"])
    print(f"[LOG PARSER] Loaded {len(df)} feature rows from {input_path}")
    return df


if __name__ == "__main__":
    df = parse_log_file()
    features = extract_features(df)
    save_features(features)
    print(features.head(10))
    print(f"\nFeature Statistics:\n{features[config.FEATURE_COLUMNS].describe()}")
