#!/usr/bin/env python
"""
Generate a comprehensive evaluation report comparing all models.
"""
import os
import pickle
import pandas as pd
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from app.config import Config
from app.ml.train_baseline import load_splits, clean_infinite_values

def load_model_generic(path):
    with open(path, 'rb') as f:
        return pickle.load(f)

def evaluate_supervised(model, X_test, y_test):
    """Evaluate a supervised model (RF, XGBoost) that outputs string labels directly."""
    y_pred = model.predict(X_test)
    return {
        'accuracy': accuracy_score(y_test, y_pred),
        'precision_macro': precision_score(y_test, y_pred, average='macro', zero_division=0),
        'recall_macro': recall_score(y_test, y_pred, average='macro', zero_division=0),
        'f1_macro': f1_score(y_test, y_pred, average='macro', zero_division=0),
        'precision_weighted': precision_score(y_test, y_pred, average='weighted', zero_division=0),
        'recall_weighted': recall_score(y_test, y_pred, average='weighted', zero_division=0),
        'f1_weighted': f1_score(y_test, y_pred, average='weighted', zero_division=0),
    }

def evaluate_isolation_forest(model, X_test, y_test):
    """Evaluate Isolation Forest (binary anomaly detection)."""
    y_pred_anomaly = model.predict(X_test)
    y_pred_binary = (y_pred_anomaly == -1).astype(int)
    y_test_binary = (y_test != 'BENIGN').astype(int)
    scores = model.decision_function(X_test)
    anomaly_prob = 1 - (scores - scores.min()) / (scores.max() - scores.min())
    auc = roc_auc_score(y_test_binary, anomaly_prob)
    return {
        'accuracy': accuracy_score(y_test_binary, y_pred_binary),
        'precision_macro': precision_score(y_test_binary, y_pred_binary, average='macro', zero_division=0),
        'recall_macro': recall_score(y_test_binary, y_pred_binary, average='macro', zero_division=0),
        'f1_macro': f1_score(y_test_binary, y_pred_binary, average='macro', zero_division=0),
        'precision_weighted': precision_score(y_test_binary, y_pred_binary, average='weighted', zero_division=0),
        'recall_weighted': recall_score(y_test_binary, y_pred_binary, average='weighted', zero_division=0),
        'f1_weighted': f1_score(y_test_binary, y_pred_binary, average='weighted', zero_division=0),
        'auc_roc': auc,
    }

if __name__ == "__main__":
    print("="*50)
    print("📊 FINAL EVALUATION REPORT")
    print("="*50)
    
    X_train, X_test, y_train, y_test = load_splits()
    X_train = clean_infinite_values(X_train)
    X_test = clean_infinite_values(X_test)
    
    results = {}
    
    # 1. Random Forest Baseline
    rf_baseline_path = os.path.join(Config.MODELS_FOLDER, 'random_forest_baseline.pkl')
    if os.path.exists(rf_baseline_path):
        model = load_model_generic(rf_baseline_path)
        results['RF Baseline'] = evaluate_supervised(model, X_test, y_test)
    
    # 2. Random Forest Tuned
    rf_tuned_path = os.path.join(Config.MODELS_FOLDER, 'random_forest_tuned.pkl')
    if os.path.exists(rf_tuned_path):
        model = load_model_generic(rf_tuned_path)
        results['RF Tuned'] = evaluate_supervised(model, X_test, y_test)
    
    # 3. XGBoost (tuple: model, encoder) – need to decode predictions
    xgb_path = os.path.join(Config.MODELS_FOLDER, 'xgboost_model.pkl')
    if os.path.exists(xgb_path):
        with open(xgb_path, 'rb') as f:
            model, le = pickle.load(f)
        y_pred_enc = model.predict(X_test)
        y_pred = le.inverse_transform(y_pred_enc)
        # Manually compute metrics (since evaluate_supervised would call predict again)
        results['XGBoost'] = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision_macro': precision_score(y_test, y_pred, average='macro', zero_division=0),
            'recall_macro': recall_score(y_test, y_pred, average='macro', zero_division=0),
            'f1_macro': f1_score(y_test, y_pred, average='macro', zero_division=0),
            'precision_weighted': precision_score(y_test, y_pred, average='weighted', zero_division=0),
            'recall_weighted': recall_score(y_test, y_pred, average='weighted', zero_division=0),
            'f1_weighted': f1_score(y_test, y_pred, average='weighted', zero_division=0),
        }
    
    # 4. Isolation Forest
    if_path = os.path.join(Config.MODELS_FOLDER, 'isolation_forest.pkl')
    if os.path.exists(if_path):
        model = load_model_generic(if_path)
        results['Isolation Forest'] = evaluate_isolation_forest(model, X_test, y_test)
    
    # Create DataFrame
    df = pd.DataFrame(results).T
    df = df.round(4)
    print("\n📈 Model Comparison:\n")
    print(df)
    
    # Save to CSV
    report_path = os.path.join(Config.DATA_DIR, 'processed', 'model_comparison.csv')
    df.to_csv(report_path)
    print(f"\n✅ Report saved to {report_path}")
    print("\n✅ Evaluation report complete!")