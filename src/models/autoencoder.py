"""
Autoencoder — Claims Pattern Anomaly Detection
Learns normal claims patterns and flags deviations as potential fraud.
Useful when labeled fraud data is scarce.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from google.cloud import bigquery
from sklearn.preprocessing import StandardScaler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    "billing_velocity_7d",
    "billing_velocity_30d",
    "peer_ratio",
    "upcoding_score",
    "after_hours_pct",
    "duplicate_claim_count",
    "shared_address_count",
    "identity_mismatch_score",
]


def build_autoencoder(input_dim: int, encoding_dim: int = 8):
    """Build a simple autoencoder for anomaly detection."""
    try:
        import tensorflow as tf
        from tensorflow import keras

        encoder = keras.Sequential([
            keras.layers.Dense(32, activation="relu", input_shape=(input_dim,)),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(encoding_dim, activation="relu"),
        ])

        decoder = keras.Sequential([
            keras.layers.Dense(16, activation="relu", input_shape=(encoding_dim,)),
            keras.layers.Dense(32, activation="relu"),
            keras.layers.Dense(input_dim, activation="sigmoid"),
        ])

        autoencoder = keras.Sequential([encoder, decoder])
        autoencoder.compile(optimizer="adam", loss="mse")
        return autoencoder

    except ImportError:
        logger.warning("TensorFlow not installed. Using sklearn-based reconstruction error.")
        return None


def train_autoencoder(project: str, dataset: str, output_dir: str = "models/"):
    """Train autoencoder on normal claims patterns."""
    client = bigquery.Client(project=project)

    sql = f"""
    SELECT {', '.join(FEATURE_COLUMNS)}
    FROM `{project}.{dataset}.fraud_features`
    WHERE billing_velocity_7d IS NOT NULL
    """

    df = client.query(sql).to_dataframe().fillna(0)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[FEATURE_COLUMNS])

    model = build_autoencoder(len(FEATURE_COLUMNS))
    if model is None:
        logger.info("Skipping autoencoder training (TensorFlow not available)")
        return None

    logger.info("Training autoencoder on %d records", len(X_scaled))
    model.fit(X_scaled, X_scaled, epochs=50, batch_size=64, validation_split=0.1, verbose=0)

    # Compute reconstruction error
    reconstructed = model.predict(X_scaled)
    mse = np.mean((X_scaled - reconstructed) ** 2, axis=1)

    threshold = np.percentile(mse, 95)
    anomalies = mse > threshold

    logger.info("Reconstruction error threshold (P95): %.6f", threshold)
    logger.info("Anomalies flagged: %d (%.1f%%)", anomalies.sum(), anomalies.mean() * 100)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    model.save(str(output_path / "autoencoder"))
    logger.info("Model saved to %s", output_path)

    return model, threshold
