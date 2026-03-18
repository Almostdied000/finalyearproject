"""
DevOps Server Log Anomaly Detector - ML Anomaly Detection Models
Implements Isolation Forest, Local Outlier Factor, and Autoencoder
with ensemble voting for robust anomaly detection.
"""
import os
import warnings
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix
import joblib

import config

warnings.filterwarnings("ignore", category=UserWarning)


class AnomalyDetector:
    """
    Ensemble anomaly detector combining:
    1. Isolation Forest (tree-based)
    2. Local Outlier Factor (density-based)
    3. Autoencoder (neural network reconstruction error)
    """

    def __init__(self):
        self.scaler = StandardScaler()
        self.isolation_forest = None
        self.lof = None
        self.autoencoder = None
        self.ae_threshold = None
        self.is_trained = False
        self.feature_columns = config.FEATURE_COLUMNS

    def _build_autoencoder(self, input_dim):
        """Build a simple autoencoder using Keras."""
        try:
            from tensorflow import keras
            from tensorflow.keras import layers

            encoding_dim = config.AE_ENCODING_DIM

            # Encoder
            inputs = keras.Input(shape=(input_dim,))
            encoded = layers.Dense(32, activation="relu")(inputs)
            encoded = layers.Dropout(0.2)(encoded)
            encoded = layers.Dense(16, activation="relu")(encoded)
            encoded = layers.Dense(encoding_dim, activation="relu")(encoded)

            # Decoder
            decoded = layers.Dense(16, activation="relu")(encoded)
            decoded = layers.Dense(32, activation="relu")(decoded)
            decoded = layers.Dense(input_dim, activation="sigmoid")(decoded)

            autoencoder = keras.Model(inputs, decoded)
            autoencoder.compile(optimizer="adam", loss="mse")

            return autoencoder

        except ImportError:
            print("[DETECTOR] WARNING: TensorFlow not available. Autoencoder will be skipped.")
            return None

    def train(self, features_df):
        """
        Train all three anomaly detection models.

        Args:
            features_df: DataFrame with feature columns from log_parser.
        """
        print("[DETECTOR] ═══════════════════════════════════════")
        print("[DETECTOR] Training anomaly detection models...")
        print("[DETECTOR] ═══════════════════════════════════════")

        X = features_df[self.feature_columns].values

        # Scale features
        X_scaled = self.scaler.fit_transform(X)

        # 1. Isolation Forest
        print("\n[DETECTOR] 1/3 Training Isolation Forest...")
        self.isolation_forest = IsolationForest(
            n_estimators=config.IF_N_ESTIMATORS,
            contamination=config.IF_CONTAMINATION,
            random_state=config.IF_RANDOM_STATE,
            n_jobs=-1,
        )
        self.isolation_forest.fit(X_scaled)
        print("[DETECTOR] Isolation Forest trained.")

        # 2. Local Outlier Factor
        print("[DETECTOR] 2/3 Training Local Outlier Factor...")
        self.lof = LocalOutlierFactor(
            n_neighbors=config.LOF_N_NEIGHBORS,
            contamination=config.LOF_CONTAMINATION,
            novelty=True,
        )
        self.lof.fit(X_scaled)
        print("[DETECTOR] Local Outlier Factor trained.")

        # 3. Autoencoder
        print("[DETECTOR] 3/3 Training Autoencoder...")
        self.autoencoder = self._build_autoencoder(X_scaled.shape[1])
        if self.autoencoder is not None:
            self.autoencoder.fit(
                X_scaled, X_scaled,
                epochs=config.AE_EPOCHS,
                batch_size=config.AE_BATCH_SIZE,
                validation_split=config.AE_VALIDATION_SPLIT,
                verbose=0,
            )
            # Calculate reconstruction error threshold
            reconstructions = self.autoencoder.predict(X_scaled, verbose=0)
            mse = np.mean(np.power(X_scaled - reconstructions, 2), axis=1)
            self.ae_threshold = np.percentile(mse, config.AE_THRESHOLD_PERCENTILE)
            print(f"[DETECTOR] Autoencoder trained. Threshold MSE: {self.ae_threshold:.6f}")
        else:
            print("[DETECTOR] WARNING: Autoencoder skipped (TensorFlow not available).")

        self.is_trained = True
        print("\n[DETECTOR] All models trained successfully!")

    def predict(self, features_df):
        """
        Run anomaly detection using ensemble voting.

        Args:
            features_df: DataFrame with feature columns.

        Returns:
            DataFrame with added prediction columns:
            - if_anomaly, lof_anomaly, ae_anomaly: Per-model predictions (1=anomaly, 0=normal)
            - ensemble_anomaly: Final ensemble prediction
            - anomaly_score: Combined anomaly score
        """
        if not self.is_trained:
            raise RuntimeError("Models not trained. Call train() first.")

        X = features_df[self.feature_columns].values
        X_scaled = self.scaler.transform(X)

        result = features_df.copy()

        # Isolation Forest: -1 = anomaly, 1 = normal
        if_pred = self.isolation_forest.predict(X_scaled)
        result["if_anomaly"] = (if_pred == -1).astype(int)
        if_scores = -self.isolation_forest.score_samples(X_scaled)
        result["if_score"] = if_scores

        # LOF: -1 = anomaly, 1 = normal
        lof_pred = self.lof.predict(X_scaled)
        result["lof_anomaly"] = (lof_pred == -1).astype(int)
        lof_scores = -self.lof.score_samples(X_scaled)
        result["lof_score"] = lof_scores

        # Autoencoder: reconstruction error
        if self.autoencoder is not None:
            reconstructions = self.autoencoder.predict(X_scaled, verbose=0)
            mse = np.mean(np.power(X_scaled - reconstructions, 2), axis=1)
            result["ae_anomaly"] = (mse > self.ae_threshold).astype(int)
            result["ae_score"] = mse
        else:
            result["ae_anomaly"] = 0
            result["ae_score"] = 0.0

        # Ensemble voting
        vote_sum = result["if_anomaly"] + result["lof_anomaly"] + result["ae_anomaly"]
        result["ensemble_anomaly"] = (vote_sum >= config.ENSEMBLE_THRESHOLD).astype(int)

        # Combined anomaly score (normalized average)
        score_cols = ["if_score", "lof_score", "ae_score"]
        for col in score_cols:
            col_min = result[col].min()
            col_max = result[col].max()
            if col_max > col_min:
                result[f"{col}_norm"] = (result[col] - col_min) / (col_max - col_min)
            else:
                result[f"{col}_norm"] = 0.0

        result["anomaly_score"] = (
            result["if_score_norm"] + result["lof_score_norm"] + result["ae_score_norm"]
        ) / 3

        n_anomalies = result["ensemble_anomaly"].sum()
        print(f"[DETECTOR] Detected {n_anomalies}/{len(result)} anomalous windows ({n_anomalies / len(result) * 100:.1f}%)")

        return result

    def get_model_comparison(self, result_df):
        """Get per-model anomaly counts for comparison."""
        return {
            "Isolation Forest": int(result_df["if_anomaly"].sum()),
            "Local Outlier Factor": int(result_df["lof_anomaly"].sum()),
            "Autoencoder": int(result_df["ae_anomaly"].sum()),
            "Ensemble": int(result_df["ensemble_anomaly"].sum()),
        }

    def save_models(self, model_dir=None):
        """Save trained models to disk."""
        model_dir = model_dir or config.MODEL_DIR
        os.makedirs(model_dir, exist_ok=True)

        joblib.dump(self.scaler, os.path.join(model_dir, "scaler.pkl"))
        joblib.dump(self.isolation_forest, os.path.join(model_dir, "isolation_forest.pkl"))
        joblib.dump(self.lof, os.path.join(model_dir, "lof.pkl"))
        joblib.dump(self.ae_threshold, os.path.join(model_dir, "ae_threshold.pkl"))

        if self.autoencoder is not None:
            self.autoencoder.save(os.path.join(model_dir, "autoencoder.keras"))

        print(f"[DETECTOR] Models saved to {model_dir}")

    def load_models(self, model_dir=None):
        """Load trained models from disk."""
        model_dir = model_dir or config.MODEL_DIR

        self.scaler = joblib.load(os.path.join(model_dir, "scaler.pkl"))
        self.isolation_forest = joblib.load(os.path.join(model_dir, "isolation_forest.pkl"))
        self.lof = joblib.load(os.path.join(model_dir, "lof.pkl"))
        self.ae_threshold = joblib.load(os.path.join(model_dir, "ae_threshold.pkl"))

        ae_path = os.path.join(model_dir, "autoencoder.keras")
        if os.path.exists(ae_path):
            try:
                from tensorflow import keras
                self.autoencoder = keras.models.load_model(ae_path)
            except ImportError:
                print("[DETECTOR] WARNING: TensorFlow not available. Autoencoder not loaded.")
                self.autoencoder = None
        else:
            self.autoencoder = None

        self.is_trained = True
        print(f"[DETECTOR] Models loaded from {model_dir}")


if __name__ == "__main__":
    from log_parser import load_features

    features = load_features()
    detector = AnomalyDetector()
    detector.train(features)
    results = detector.predict(features)
    detector.save_models()

    print("\n── Model Comparison ──")
    for model, count in detector.get_model_comparison(results).items():
        print(f"  {model}: {count} anomalies")

    results.to_csv(config.ANOMALY_RESULTS_CSV, index=False)
    print(f"\nResults saved to {config.ANOMALY_RESULTS_CSV}")
