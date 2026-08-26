import os
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, f1_score, recall_score, precision_score, confusion_matrix

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS_DIR = os.path.join(BASE_DIR, "models")
DATA_DIR = os.path.join(BASE_DIR, "data")

def load_dataset_records(dataset_ids: List[str]) -> pd.DataFrame:
    """
    Explicitly loads only selected dataset IDs.
    Never silently auto-merges unselected CSVs.
    """
    frames = []
    
    if "brazil_proxy_v1" in dataset_ids:
        brazil_csv = os.path.join(DATA_DIR, "brazil", "incidents.csv")
        if os.path.exists(brazil_csv):
            df = pd.read_csv(brazil_csv)
            # Map Brazilian proxy 'Potential Accident Level' to binary SIF potential:
            # IV and V are considered High Potential / SIF-potential; I, II, III are Non-SIF
            texts = df["Description"].astype(str).tolist()
            labels = ["SIF-potential" if str(lvl).strip().upper() in ["IV", "V", "4", "5"] else "Non-SIF-potential" 
                      for lvl in df["Potential Accident Level"]]
            frames.append(pd.DataFrame({
                "text": texts,
                "label": labels,
                "dataset_id": "brazil_proxy_v1",
                "source_country": "Brazil",
                "source_type": "real_public_proxy"
            }))

    if "synthetic_oil_gas_v1" in dataset_ids:
        synthetic_csv = os.path.join(DATA_DIR, "synthetic", "oil_gas_scenarios.csv")
        if os.path.exists(synthetic_csv):
            df = pd.read_csv(synthetic_csv)
            texts = df["incident_text"].astype(str).tolist()
            labels = df["expected_sif_potential"].astype(str).tolist()
            frames.append(pd.DataFrame({
                "text": texts,
                "label": labels,
                "dataset_id": "synthetic_oil_gas_v1",
                "source_country": "India",
                "source_type": "synthetic"
            }))

    if not frames:
        raise ValueError(f"No valid data found for selected dataset IDs: {dataset_ids}")

    combined = pd.concat(frames, ignore_index=True)
    return combined


def train_sif_classifier(
    target_name: str,
    dataset_ids: List[str],
    random_seed: int = 42,
    c_param: float = 1.0
) -> Dict[str, Any]:
    """
    Trains an explainable TF-IDF + Logistic Regression baseline classifier.
    Preprocesses strictly on train split to prevent data leakage.
    Saves model artifact, training manifest, and evaluation metrics.
    """
    df = load_dataset_records(dataset_ids)
    
    X = [str(t) for t in df["text"].tolist()]
    y = [str(l) for l in df["label"].tolist()]

    # Stratified Train/Test Split (80/20) if possible
    stratify = y if len(set(y)) > 1 and min(pd.Series(y).value_counts()) >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=random_seed, stratify=stratify
    )

    # Scikit-learn Pipeline
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True
        )),
        ("clf", LogisticRegression(
            C=c_param,
            class_weight="balanced",
            random_state=random_seed,
            max_iter=1000
        ))
    ])

    pipeline.fit(X_train, y_train)

    # Evaluation
    y_pred = pipeline.predict(X_test)
    labels_order = ["SIF-potential", "Non-SIF-potential"]
    
    # Calculate metrics
    macro_f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    sif_recall = float(recall_score(y_test, y_pred, pos_label="SIF-potential", average="binary", zero_division=0)) if "SIF-potential" in y_test else 0.0
    nonsif_precision = float(precision_score(y_test, y_pred, pos_label="Non-SIF-potential", average="binary", zero_division=0)) if "Non-SIF-potential" in y_test else 0.0
    
    cm = confusion_matrix(y_test, y_pred, labels=labels_order).tolist()

    metrics = {
        "macro_f1": round(macro_f1, 4),
        "sif_recall": round(sif_recall, 4),
        "nonsif_precision": round(nonsif_precision, 4),
        "test_sample_size": len(y_test),
        "train_sample_size": len(y_train),
        "confusion_matrix": cm,
        "classes": labels_order
    }

    # Versioned Directory
    model_dir = os.path.join(MODELS_DIR, f"{target_name}_v1")
    os.makedirs(model_dir, exist_ok=True)
    
    artifact_path = os.path.join(model_dir, "model_pipeline.joblib")
    joblib.dump(pipeline, artifact_path)

    # Training Manifest
    manifest = {
        "model_name": target_name,
        "version": "1.0.0",
        "dataset_ids": dataset_ids,
        "model_type": "TF-IDF + Balanced Logistic Regression",
        "hyperparameters": {
            "ngram_range": [1, 2],
            "max_features": 5000,
            "C": c_param,
            "random_seed": random_seed
        },
        "metrics": metrics,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "notes": f"Trained on explicit datasets: {dataset_ids}. Provenance preserved."
    }

    manifest_path = os.path.join(model_dir, "training_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    return manifest
