#!/usr/bin/env python
"""
Analyze and visualize feature importance from trained models.
"""
import os
import pickle
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from app.config import Config
from app.ml.train_baseline import load_splits, clean_infinite_values
from app.ml.feature_align import get_aligned_features

def load_model(model_path):
    """Load a trained model from pickle."""
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    return model

def extract_rf_importance(model, feature_names):
    """Extract Random Forest feature importance."""
    importances = model.feature_importances_
    importance_df = pd.DataFrame({
        'feature': feature_names,
        'importance': importances
    }).sort_values('importance', ascending=False)
    return importance_df

def extract_xgb_importance(model, feature_names):
    """Extract XGBoost feature importance (weight = frequency)."""
    importances = model.feature_importances_
    importance_df = pd.DataFrame({
        'feature': feature_names,
        'importance': importances
    }).sort_values('importance', ascending=False)
    return importance_df

def plot_importance(importance_df, title="Feature Importance", top_n=12):
    """Plot feature importance as a horizontal bar chart."""
    top_features = importance_df.head(top_n)
    
    plt.figure(figsize=(10, 6))
    plt.barh(top_features['feature'], top_features['importance'])
    plt.xlabel('Importance')
    plt.title(title)
    plt.gca().invert_yaxis()  # Highest at top
    plt.tight_layout()
    
    # Save plot
    plot_path = os.path.join(Config.DATA_DIR, 'processed', 'feature_importance.png')
    plt.savefig(plot_path, dpi=150)
    print(f"✅ Plot saved to {plot_path}")
    plt.show()

def save_importance_csv(importance_df, model_name):
    """Save importance to CSV."""
    csv_path = os.path.join(Config.DATA_DIR, 'processed', f'feature_importance_{model_name}.csv')
    importance_df.to_csv(csv_path, index=False)
    print(f"✅ Importance CSV saved to {csv_path}")

if __name__ == "__main__":
    print("="*50)
    print("📊 FEATURE IMPORTANCE ANALYSIS")
    print("="*50)
    
    feature_names = get_aligned_features()
    print(f"📋 Features: {feature_names}")
    
    # Load tuned Random Forest model
    rf_path = os.path.join(Config.MODELS_FOLDER, 'random_forest_tuned.pkl')
    if os.path.exists(rf_path):
        rf_model = load_model(rf_path)
        rf_imp = extract_rf_importance(rf_model, feature_names)
        print("\n🌲 Random Forest Feature Importance:")
        print(rf_imp)
        plot_importance(rf_imp, title="Random Forest Feature Importance")
        save_importance_csv(rf_imp, 'random_forest')
    else:
        print("⚠️ Random Forest tuned model not found.")
    
    # Load XGBoost model (tuple: model, label_encoder)
    xgb_path = os.path.join(Config.MODELS_FOLDER, 'xgboost_model.pkl')
    if os.path.exists(xgb_path):
        with open(xgb_path, 'rb') as f:
            xgb_model, _ = pickle.load(f)
        xgb_imp = extract_xgb_importance(xgb_model, feature_names)
        print("\n🚀 XGBoost Feature Importance:")
        print(xgb_imp)
        plot_importance(xgb_imp, title="XGBoost Feature Importance")
        save_importance_csv(xgb_imp, 'xgboost')
    else:
        print("⚠️ XGBoost model not found.")
    
    print("\n✅ Feature importance analysis complete!")