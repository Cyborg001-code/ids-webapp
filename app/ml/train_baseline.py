#!/usr/bin/env python
"""
Train a baseline Random Forest classifier on the CIC-IDS2017 dataset.
Saves the model and evaluation metrics.
"""
import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)
from app.config import Config

def clean_infinite_values(X):
    """Replace infinite values with column min/max finite."""
    X_clean = X.copy()
    for col in X_clean.columns:
        finite_vals = X_clean[col][np.isfinite(X_clean[col])]
        if len(finite_vals) == 0:
            # If all are inf, set column to 0
            X_clean[col] = 0
        else:
            max_val = finite_vals.max()
            min_val = finite_vals.min()
            # Replace inf with max, -inf with min
            X_clean[col] = X_clean[col].replace([np.inf, -np.inf], [max_val, min_val])
    return X_clean

def load_splits():
    """Load train/test splits from pickle files."""
    data_dir = os.path.join(Config.DATA_DIR, 'processed')
    
    with open(os.path.join(data_dir, 'X_train.pkl'), 'rb') as f:
        X_train = pickle.load(f)
    with open(os.path.join(data_dir, 'X_test.pkl'), 'rb') as f:
        X_test = pickle.load(f)
    with open(os.path.join(data_dir, 'y_train.pkl'), 'rb') as f:
        y_train = pickle.load(f)
    with open(os.path.join(data_dir, 'y_test.pkl'), 'rb') as f:
        y_test = pickle.load(f)
    
    print(f"✅ Loaded training set: {X_train.shape[0]} samples, {X_train.shape[1]} features")
    print(f"✅ Loaded test set: {X_test.shape[0]} samples")
    return X_train, X_test, y_train, y_test

def train_random_forest(X_train, y_train):
    """Train a Random Forest with default parameters."""
    print("\n🌲 Training Random Forest (default parameters)...")
    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        n_jobs=-1  # use all CPU cores
    )
    model.fit(X_train, y_train)
    print("✅ Training complete.")
    return model

def evaluate_model(model, X_test, y_test):
    """Evaluate the model and print metrics."""
    print("\n📊 Evaluating on test set...")
    y_pred = model.predict(X_test)
    
    # Compute metrics
    accuracy = accuracy_score(y_test, y_pred)
    precision_macro = precision_score(y_test, y_pred, average='macro', zero_division=0)
    recall_macro = recall_score(y_test, y_pred, average='macro', zero_division=0)
    f1_macro = f1_score(y_test, y_pred, average='macro', zero_division=0)
    
    precision_weighted = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    recall_weighted = recall_score(y_test, y_pred, average='weighted', zero_division=0)
    f1_weighted = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    cm_percent = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis] * 100
    
    # Print results
    print("\n" + "="*50)
    print("           RANDOM FOREST EVALUATION")
    print("="*50)
    print(f"Accuracy:  {accuracy:.4f}")
    print("\n--- Macro Average (unweighted) ---")
    print(f"Precision: {precision_macro:.4f}")
    print(f"Recall:    {recall_macro:.4f}")
    print(f"F1-score:  {f1_macro:.4f}")
    print("\n--- Weighted Average ---")
    print(f"Precision: {precision_weighted:.4f}")
    print(f"Recall:    {recall_weighted:.4f}")
    print(f"F1-score:  {f1_weighted:.4f}")
    
    # Show per-class metrics
    print("\n" + "-"*50)
    print("Per-class metrics (weighted):")
    print(classification_report(y_test, y_pred, zero_division=0))
    
    # Confusion matrix
    print("\n--- Confusion Matrix (counts) ---")
    print(pd.DataFrame(cm, index=y_test.unique(), columns=y_test.unique()))
    
    print("\n--- Confusion Matrix (percentages by true class) ---")
    cm_df = pd.DataFrame(cm_percent, index=y_test.unique(), columns=y_test.unique())
    print(cm_df.round(2))
    
    return y_pred

def save_model(model):
    """Save the trained model to data/models/."""
    model_path = os.path.join(Config.MODELS_FOLDER, 'random_forest_baseline.pkl')
    os.makedirs(Config.MODELS_FOLDER, exist_ok=True)
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    print(f"\n✅ Model saved to {model_path}")
    return model_path

if __name__ == "__main__":
    print("="*50)
    print("🚀 BASELINE RANDOM FOREST TRAINING")
    print("="*50)
    
    # Load data
    X_train, X_test, y_train, y_test = load_splits()
    
    # Clean infinite values
    X_train = clean_infinite_values(X_train)
    X_test = clean_infinite_values(X_test)
    print("✅ Infinite values cleaned.")
    
    # Train
    model = train_random_forest(X_train, y_train)
    
    # Evaluate
    y_pred = evaluate_model(model, X_test, y_test)
    
    # Save model
    save_model(model)
    
    print("\n✅ Baseline training complete!")