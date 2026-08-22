#!/usr/bin/env python
"""
Train Isolation Forest for anomaly detection.
Trains only on benign traffic, then evaluates on test set.
"""
import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from app.config import Config
from app.ml.train_baseline import load_splits, clean_infinite_values

def train_isolation_forest(X_train_benign, contamination='auto'):
    """
    Train Isolation Forest on benign data only.
    """
    print("\n🌲 Training Isolation Forest (anomaly detection)...")
    model = IsolationForest(
        contamination=contamination,
        random_state=42,
        n_estimators=100,
        max_samples='auto',
        n_jobs=-1
    )
    model.fit(X_train_benign)
    print("✅ Isolation Forest training complete.")
    return model

def evaluate_anomaly(model, X_test, y_test):
    """
    Evaluate anomaly detection: predict -1 (anomaly) and 1 (normal).
    Convert to binary: anomaly = attack.
    """
    print("\n📊 Evaluating Isolation Forest on test set...")
    # Predict: -1 = anomaly (attack), 1 = normal (benign)
    y_pred_anomaly = model.predict(X_test)
    # Convert to binary labels: 1 for attack (anomaly), 0 for benign
    y_pred_binary = (y_pred_anomaly == -1).astype(int)
    # Ground truth: 1 for attack, 0 for benign
    y_test_binary = (y_test != 'BENIGN').astype(int)
    
    # Compute metrics (binary classification)
    print(classification_report(y_test_binary, y_pred_binary, target_names=['Benign', 'Attack']))
    cm = confusion_matrix(y_test_binary, y_pred_binary)
    print("\nConfusion matrix (Benign=0, Attack=1):")
    print(pd.DataFrame(cm, index=['Benign', 'Attack'], columns=['Pred Benign', 'Pred Attack']))
    
    # AUC-ROC
    # Get anomaly scores (lower = more anomalous)
    scores = model.decision_function(X_test)
    # Convert to probability-like (invert and normalize)
    anomaly_prob = 1 - (scores - scores.min()) / (scores.max() - scores.min())
    auc = roc_auc_score(y_test_binary, anomaly_prob)
    print(f"\nAUC-ROC: {auc:.4f}")
    
    return y_pred_binary

def save_model(model, filename='isolation_forest.pkl'):
    """Save Isolation Forest model."""
    model_path = os.path.join(Config.MODELS_FOLDER, filename)
    os.makedirs(Config.MODELS_FOLDER, exist_ok=True)
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    print(f"\n✅ Model saved to {model_path}")
    return model_path

if __name__ == "__main__":
    print("="*50)
    print("🌲 ISOLATION FOREST (ANOMALY DETECTION)")
    print("="*50)
    
    X_train, X_test, y_train, y_test = load_splits()
    X_train = clean_infinite_values(X_train)
    X_test = clean_infinite_values(X_test)
    print("✅ Infinite values cleaned.")
    
    # Filter only benign training data
    train_benign_mask = y_train == 'BENIGN'
    X_train_benign = X_train[train_benign_mask]
    print(f"✅ Using {len(X_train_benign)} benign samples for training.")
    
    # Set contamination to expected outlier proportion (approx attack rate in test)
    # We'll use 'auto' which estimates based on data, but we can also set manually
    contamination_ratio = 0.05  # assume 5% attacks – adjust if needed
    model = train_isolation_forest(X_train_benign, contamination=contamination_ratio)
    
    # Evaluate on test set (includes both benign and attack)
    y_pred = evaluate_anomaly(model, X_test, y_test)
    
    # Save model
    save_model(model, 'isolation_forest.pkl')
    print("\n✅ Isolation Forest training complete!")