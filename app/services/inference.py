"""
Inference service for IDS.
Uses the model loader to classify flows and prepare alert data.
"""
import logging
from app.services import model_loader

logger = logging.getLogger(__name__)

def predict_flow(features, model_name='random_forest_tuned'):
    """
    Predict on a single flow's features.
    
    Args:
        features: dict or list of features (aligned with FEATURE_MAPPING)
        model_name: string identifier for the model to use
    
    Returns:
        dict: {
            'prediction': 'BENIGN' or 'DDoS' or 'Attack' (for IF),
            'confidence': float (probability or anomaly score),
            'model_used': model_name,
            'is_anomaly': bool (only for Isolation Forest),
            'raw_prediction': raw model output
        }
    """
    try:
        result = model_loader.predict(features, model_name)
        # result already contains 'prediction', 'confidence', 'model_used'
        # Add raw prediction for debugging
        result['raw_prediction'] = result.get('prediction')
        return result
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        # Return a default benign prediction on error
        return {
            'prediction': 'BENIGN',
            'confidence': 0.0,
            'model_used': model_name,
            'is_anomaly': False,
            'raw_prediction': None,
            'error': str(e)
        }

def predict_batch(flow_list, model_name='random_forest_tuned'):
    """
    Predict on multiple flows.
    
    Args:
        flow_list: list of feature dicts or lists
        model_name: model name
    
    Returns:
        list of prediction dicts
    """
    results = []
    for features in flow_list:
        results.append(predict_flow(features, model_name))
    return results

# Convenience function to get feature names
def get_feature_names():
    return model_loader.get_feature_names()