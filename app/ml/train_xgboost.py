#!/usr/bin/env python
"""
Train an XGBoost classifier on the CIC-IDS2017 dataset.
Saves the model and evaluation metrics.
"""
import os
import pickle
import numpy as np
import pandas as pd
from xgboost import XGBClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)
from app.config import Config
from app.ml.train_baseline import load_splits, clean_infinite_values

def train_xgboost(X_train, y_train_enc):
    """
    Train XGBoost with reasonable parameters.
    """
    print("\n🚀 Training XGBoost classifier...")
    model = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        random_state=42,
        eval_metric='logloss',
        n_jobs=-1
    )
    model.fit(X_train, y_train_enc)
    print("✅ XGBoost training complete.")
    return model

def evaluate_model(model, X_test, y_test_enc, label_encoder, model_name="XGBoost"):
    """Evaluate and print metrics."""
    print(f"\n📊 Evaluating {model_name} on test set...")
    y_pred_enc = model.predict(X_test)
    y_pred = label_encoder.inverse_transform(y_pred_enc)
    y_test_orig = label_encoder.inverse_transform(y_test_enc)
    
    accuracy = accuracy_score(y_test_orig, y_pred)
    precision_macro = precision_score(y_test_orig, y_pred, average='macro', zero_division=0)
    recall_macro = recall_score(y_test_orig, y_pred, average='macro', zero_division=0)
    f1_macro = f1_score(y_test_orig, y_pred, average='macro', zero_division=0)
    precision_weighted = precision_score(y_test_orig, y_pred, average='weighted', zero_division=0)
    recall_weighted = recall_score(y_test_orig, y_pred, average='weighted', zero_division=0)
    f1_weighted = f1_score(y_test_orig, y_pred, average='weighted', zero_division=0)
    
    cm = confusion_matrix(y_test_orig, y_pred)
    
    print("="*50)
    print(f"         {model_name.upper()} EVALUATION")
    print("="*50)
    print(f"Accuracy:  {accuracy:.4f}")
    print("\n--- Macro Average ---")
    print(f"Precision: {precision_macro:.4f}")
    print(f"Recall:    {recall_macro:.4f}")
    print(f"F1-score:  {f1_macro:.4f}")
    print("\n--- Weighted Average ---")
    print(f"Precision: {precision_weighted:.4f}")
    print(f"Recall:    {recall_weighted:.4f}")
    print(f"F1-score:  {f1_weighted:.4f}")
    print("\n" + "-"*50)
    print("Per-class metrics:")
    print(classification_report(y_test_orig, y_pred, zero_division=0))
    print("\nConfusion matrix (counts):")
    print(pd.DataFrame(cm, index=sorted(set(y_test_orig)), columns=sorted(set(y_test_orig))))
    
    return y_pred

def save_model(model, label_encoder, filename='xgboost_model.pkl'):
    """Save model and label encoder to data/models/."""
    model_path = os.path.join(Config.MODELS_FOLDER, filename)
    os.makedirs(Config.MODELS_FOLDER, exist_ok=True)
    with open(model_path, 'wb') as f:
        pickle.dump((model, label_encoder), f)  # Save tuple
    print(f"\n✅ Model and label encoder saved to {model_path}")
    return model_path

if __name__ == "__main__":
    print("="*50)
    print("🚀 XGBOOST TRAINING")
    print("="*50)
    
    X_train, X_test, y_train, y_test = load_splits()
    X_train = clean_infinite_values(X_train)
    X_test = clean_infinite_values(X_test)
    print("✅ Infinite values cleaned.")
    
    # Encode labels
    le = LabelEncoder()
    y_train_enc = le.fit_transform(y_train)
    y_test_enc = le.transform(y_test)
    print(f"✅ Label classes: {le.classes_}")
    
    model = train_xgboost(X_train, y_train_enc)
    y_pred = evaluate_model(model, X_test, y_test_enc, le, model_name="XGBoost")
    save_model(model, le, 'xgboost_model.pkl')
    print("\n✅ XGBoost training complete!")