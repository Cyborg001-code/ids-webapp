"""
Centralized model loader for IDS inference.
Loads all trained models at startup and provides prediction functions.
"""
import os
import pickle
import logging
import pandas as pd
import numpy as np
from app.config import Config
from app.ml.feature_align import FEATURE_MAPPING

logger = logging.getLogger(__name__)

# Global model cache
_models = {}
_model_names = ['random_forest_baseline', 'random_forest_tuned', 'xgboost_model', 'isolation_forest']

def load_models():
    """Load all trained models from data/models/ into global cache."""
    global _models
    models_dir = Config.MODELS_FOLDER
    
    if not os.path.exists(models_dir):
        logger.warning(f"Models directory not found: {models_dir}")
        return {}
    
    loaded = {}
    
    # 1. Random Forest Baseline
    rf_baseline_path = os.path.join(models_dir, 'random_forest_baseline.pkl')
    if os.path.exists(rf_baseline_path):
        with open(rf_baseline_path, 'rb') as f:
            loaded['random_forest_baseline'] = pickle.load(f)
        logger.info("✅ Loaded Random Forest Baseline")
    
    # 2. Random Forest Tuned
    rf_tuned_path = os.path.join(models_dir, 'random_forest_tuned.pkl')
    if os.path.exists(rf_tuned_path):
        with open(rf_tuned_path, 'rb') as f:
            loaded['random_forest_tuned'] = pickle.load(f)
        logger.info("✅ Loaded Random Forest Tuned")
    
    # 3. XGBoost (tuple: model, label_encoder)
    xgb_path = os.path.join(models_dir, 'xgboost_model.pkl')
    if os.path.exists(xgb_path):
        with open(xgb_path, 'rb') as f:
            loaded['xgboost'] = pickle.load(f)  # (model, encoder)
        logger.info("✅ Loaded XGBoost")
    
    # 4. Isolation Forest
    if_path = os.path.join(models_dir, 'isolation_forest.pkl')
    if os.path.exists(if_path):
        with open(if_path, 'rb') as f:
            loaded['isolation_forest'] = pickle.load(f)
        logger.info("✅ Loaded Isolation Forest")

    # 5. Random Forest Full (optional)
    rf_full_path = os.path.join(models_dir, 'random_forest_tuned_full.pkl')
    if os.path.exists(rf_full_path):
        with open(rf_full_path, 'rb') as f:
            loaded['random_forest_tuned_full'] = pickle.load(f)
        logger.info("✅ Loaded Random Forest Full")
    
    _models = loaded
    return loaded

def get_model(name='random_forest_tuned'):
    """Retrieve a model by name."""
    if not _models:
        load_models()
    return _models.get(name)

def get_feature_names():
    """Return list of feature names (aligned with training)."""
    return list(FEATURE_MAPPING.keys())

def predict(features, model_name='random_forest_tuned'):
    """
    Run prediction on a single flow's features.
    
    Args:
        features: dict or list of feature values in correct order.
        model_name: 'random_forest_baseline', 'random_forest_tuned', 'xgboost', 'isolation_forest'
    
    Returns:
        dict: {
            'prediction': class label (e.g., 'BENIGN', 'DDoS') or anomaly status,
            'confidence': probability (for supervised) or anomaly score (for IF),
            'model_used': model_name
        }
    """
    if not _models:
        load_models()
    
    model = _models.get(model_name)
    if model is None:
        raise ValueError(f"Model '{model_name}' not found. Available: {list(_models.keys())}")
    
    # Convert features to DataFrame with proper column order
    feature_names = get_feature_names()
    
    if isinstance(features, dict):
        # Ensure all keys exist
        df = pd.DataFrame([{k: features.get(k, 0) for k in feature_names}])
    elif isinstance(features, (list, tuple)):
        # Assume order matches feature_names
        df = pd.DataFrame([features], columns=feature_names)
    else:
        raise TypeError("features must be dict or list/tuple")
    
    # Handle Isolation Forest separately
    if model_name == 'isolation_forest':
        pred = model.predict(df)[0]  # -1 = anomaly, 1 = normal
        score = model.decision_function(df)[0]
        # Convert to readable format
        is_anomaly = pred == -1
        prediction = 'Attack' if is_anomaly else 'Benign'
        return {
            'prediction': prediction,
            'confidence': float(score),
            'model_used': model_name,
            'is_anomaly': bool(is_anomaly)
        }
    
    # Supervised models (RF, XGBoost)
    if model_name == 'xgboost':
        # XGBoost expects encoded labels; we need the encoder to decode
        xgb_model, encoder = model
        pred_enc = xgb_model.predict(df)[0]
        prediction = encoder.inverse_transform([pred_enc])[0]
        # Get probabilities (for confidence)
        probs = xgb_model.predict_proba(df)[0]
        confidence = float(max(probs))
    else:
        # Random Forest
        prediction = model.predict(df)[0]
        probs = model.predict_proba(df)[0]
        confidence = float(max(probs))
    
    return {
        'prediction': prediction,
        'confidence': confidence,
        'model_used': model_name
    }

# Auto-load models when this module is imported
load_models()