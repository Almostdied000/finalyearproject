"""
DevOps Server Log Anomaly Detector - Synthetic Log Generator
Generates realistic Apache-style server logs with injected anomalies.
Anomaly types: DDoS bursts, error spikes, path traversal, slow responses.
"""
import random
import string
from datetime import datetime, timedelta

import config


def _random_ip(is_anomaly=False):
    """Generate a random IP address. Anomalous IPs come from narrow ranges."""
    if is_anomaly and random.random() < 0.7:
        # DDoS-like: traffic from a few IP ranges
        return f"10.0.{random.randint(1, 3)}.{random.randint(1, 255)}"
    return f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"


def _random_user_agent(is_anomaly=False):
    """Generate a random user agent string."""
    normal_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 Safari/17.0",
        "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    ]
    anomaly_agents = [
        "python-requests/2.28.0",
        "curl/7.88.1",
        "sqlmap/1.7",
        "Nikto/2.1.6",
        "-",
        "() { :; }; /bin/bash -c 'cat /etc/passwd'",
    ]
    if is_anomaly and random.random() < 0.5:
        return random.choice(anomaly_agents)
    return random.choice(normal_agents)


def _generate_normal_entry(timestamp):
    """Generate a single normal log entry."""
    ip = _random_ip(is_anomaly=False)
    method = random.choice(config.HTTP_METHODS)
    endpoint = random.choice(config.NORMAL_ENDPOINTS)
    status = random.choice(config.NORMAL_STATUS_CODES)
    size = random.randint(200, 50000)
    response_time = random.randint(10, 500)  # ms, normal range
    user_agent = _random_user_agent(is_anomaly=False)
    referrer = random.choice(["https://www.google.com", "https://example.com", "-"])

    return _format_log(ip, timestamp, method, endpoint, status, size, referrer, user_agent, response_time)


def _generate_anomaly_entry(timestamp, anomaly_type=None):
    """
    Generate an anomalous log entry.
    Types: ddos, error_spike, path_traversal, slow_response
    """
    if anomaly_type is None:
        anomaly_type = random.choice(["ddos", "error_spike", "path_traversal", "slow_response"])

    ip = _random_ip(is_anomaly=True)
    user_agent = _random_user_agent(is_anomaly=True)
    referrer = "-"

    if anomaly_type == "ddos":
        method = "GET"
        endpoint = random.choice(config.NORMAL_ENDPOINTS)
        status = random.choice([200, 503, 429])
        size = random.randint(0, 500)
        response_time = random.randint(1, 50)  # Very fast, automated

    elif anomaly_type == "error_spike":
        method = random.choice(["GET", "POST", "PUT", "DELETE"])
        endpoint = random.choice(config.NORMAL_ENDPOINTS + config.ANOMALY_ENDPOINTS)
        status = random.choice(config.ANOMALY_STATUS_CODES)
        size = random.randint(0, 1000)
        response_time = random.randint(100, 2000)

    elif anomaly_type == "path_traversal":
        method = "GET"
        endpoint = random.choice(config.ANOMALY_ENDPOINTS)
        status = random.choice([400, 403, 404, 500])
        size = random.randint(0, 500)
        response_time = random.randint(50, 300)

    else:  # slow_response
        method = random.choice(["GET", "POST"])
        endpoint = random.choice(config.NORMAL_ENDPOINTS)
        status = random.choice([200, 504, 408])
        size = random.randint(200, 50000)
        response_time = random.randint(5000, 30000)  # Very slow

    return _format_log(ip, timestamp, method, endpoint, status, size, referrer, user_agent, response_time)


def _format_log(ip, timestamp, method, endpoint, status, size, referrer, user_agent, response_time):
    """Format a single log line in Apache Combined Log Format + response time."""
    ts_str = timestamp.strftime("%d/%b/%Y:%H:%M:%S +0000")
    return f'{ip} - - [{ts_str}] "{method} {endpoint} HTTP/1.1" {status} {size} "{referrer}" "{user_agent}" {response_time}'


def generate_logs(output_path=None, num_lines=None, anomaly_ratio=None):
    """
    Generate synthetic server log file.

    Args:
        output_path: Path to write the log file (default: from config).
        num_lines: Number of log lines to generate (default: from config).
        anomaly_ratio: Fraction of anomalous entries (default: from config).

    Returns:
        tuple: (total_lines, anomaly_count, output_path)
    """
    output_path = output_path or config.RAW_LOG_FILE
    num_lines = num_lines or config.LOG_LINES
    anomaly_ratio = anomaly_ratio or config.ANOMALY_RATIO

    num_anomalies = int(num_lines * anomaly_ratio)
    num_normal = num_lines - num_anomalies

    # Generate timestamps spanning ~7 days
    start_time = datetime(2025, 1, 1, 0, 0, 0)
    end_time = start_time + timedelta(days=7)
    total_seconds = int((end_time - start_time).total_seconds())

    print(f"[LOG GENERATOR] Generating {num_lines} log entries ({num_anomalies} anomalies)...")

    lines = []

    # ── Normal entries ─────────────────────────────────
    for _ in range(num_normal):
        ts = start_time + timedelta(seconds=random.randint(0, total_seconds))
        lines.append((_generate_normal_entry(ts), ts))

    # ── Anomalous entries ──────────────────────────────
    # Cluster anomalies into bursts for realism
    burst_count = max(1, num_anomalies // 50)
    anomalies_per_burst = num_anomalies // burst_count

    for b in range(burst_count):
        burst_start = start_time + timedelta(seconds=random.randint(0, total_seconds))
        anomaly_type = random.choice(["ddos", "error_spike", "path_traversal", "slow_response"])

        count = anomalies_per_burst if b < burst_count - 1 else num_anomalies - (b * anomalies_per_burst)
        for _ in range(count):
            ts = burst_start + timedelta(seconds=random.randint(0, 300))  # Burst within 5 min
            lines.append((_generate_anomaly_entry(ts, anomaly_type), ts))

    # Sort by timestamp
    lines.sort(key=lambda x: x[1])

    # Write to file
    with open(output_path, "w", encoding="utf-8") as f:
        for line, _ in lines:
            f.write(line + "\n")

    print(f"[LOG GENERATOR] Written {len(lines)} lines to {output_path}")
    return len(lines), num_anomalies, output_path


if __name__ == "__main__":
    generate_logs()
