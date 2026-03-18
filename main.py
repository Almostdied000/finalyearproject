"""
DevOps Server Log Anomaly Detector - CLI Entry Point
Commands: generate, train, predict, dashboard
"""
import argparse
import sys
import os

import config


def cmd_generate(args):
    """Generate synthetic server logs."""
    from log_generator import generate_logs
    total, anomalies, path = generate_logs(
        num_lines=args.lines,
        anomaly_ratio=args.anomaly_ratio,
    )
    print(f"\nGenerated {total} log lines ({anomalies} anomalies)")
    print(f"  Output: {path}")


def cmd_train(args):
    """Parse logs, extract features, and train ML models."""
    from log_parser import parse_log_file, extract_features, save_features
    from anomaly_detector import AnomalyDetector

    # Parse raw logs
    log_path = args.log_file or config.RAW_LOG_FILE
    if not os.path.exists(log_path):
        print(f"✗ Log file not found: {log_path}")
        print("  Run 'python main.py generate' first to create synthetic logs.")
        sys.exit(1)

    raw_df = parse_log_file(log_path)
    features_df = extract_features(raw_df)
    save_features(features_df)

    # Train models
    detector = AnomalyDetector()
    detector.train(features_df)
    detector.save_models()

    print(f"\nTraining complete. Models saved to {config.MODEL_DIR}")


def cmd_predict(args):
    """Run anomaly detection on parsed features."""
    from log_parser import load_features
    from anomaly_detector import AnomalyDetector

    if not os.path.exists(config.PARSED_CSV):
        print(f"✗ Features file not found: {config.PARSED_CSV}")
        print("  Run 'python main.py train' first.")
        sys.exit(1)

    features_df = load_features()

    detector = AnomalyDetector()
    detector.load_models()

    results = detector.predict(features_df)
    results.to_csv(config.ANOMALY_RESULTS_CSV, index=False)

    # Print summary
    comparison = detector.get_model_comparison(results)
    print("\n══════════════════════════════════════")
    print("  ANOMALY DETECTION RESULTS")
    print("══════════════════════════════════════")
    print(f"  Total time windows:   {len(results)}")
    for model, count in comparison.items():
        print(f"  {model:.<25s} {count} anomalies")
    print(f"\n  Results saved to: {config.ANOMALY_RESULTS_CSV}")


def cmd_dashboard(args):
    """Launch the Flask web dashboard."""
    from app import app
    port = args.port or config.FLASK_PORT
    print(f"\n🌐 Starting dashboard at http://localhost:{port}")
    print("   Press Ctrl+C to stop.\n")
    app.run(host=config.FLASK_HOST, port=port, debug=config.FLASK_DEBUG)


def main():
    parser = argparse.ArgumentParser(
        description="DevOps Server Log Anomaly Detector",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py generate              Generate 50,000 synthetic log lines
  python main.py generate --lines 100000  Generate 100k lines
  python main.py train                  Parse logs and train ML models
  python main.py predict                Run anomaly detection
  python main.py dashboard              Launch web dashboard at localhost:5000
  python main.py dashboard --port 8080  Launch on custom port

Typical workflow:
  1. python main.py generate
  2. python main.py train
  3. python main.py predict
  4. python main.py dashboard
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Generate
    gen_parser = subparsers.add_parser("generate", help="Generate synthetic server logs")
    gen_parser.add_argument("--lines", type=int, default=config.LOG_LINES,
                           help=f"Number of log lines (default: {config.LOG_LINES})")
    gen_parser.add_argument("--anomaly-ratio", type=float, default=config.ANOMALY_RATIO,
                           help=f"Fraction of anomalous entries (default: {config.ANOMALY_RATIO})")

    # Train
    train_parser = subparsers.add_parser("train", help="Parse logs and train anomaly detection models")
    train_parser.add_argument("--log-file", type=str, default=None,
                             help="Path to log file (default: generated logs)")

    # Predict
    subparsers.add_parser("predict", help="Run anomaly detection on trained models")

    # Dashboard
    dash_parser = subparsers.add_parser("dashboard", help="Launch web dashboard")
    dash_parser.add_argument("--port", type=int, default=None,
                            help=f"Port number (default: {config.FLASK_PORT})")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    commands = {
        "generate": cmd_generate,
        "train": cmd_train,
        "predict": cmd_predict,
        "dashboard": cmd_dashboard,
    }

    commands[args.command](args)


if __name__ == "__main__":
    main()
