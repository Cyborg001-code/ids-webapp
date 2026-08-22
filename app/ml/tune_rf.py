#!/usr/bin/env python
"""
Hyperparameter tuning for Random Forest using RandomizedSearchCV.
"""
import os
import pickle
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import RandomizedSearchCV
from sklearn.metrics import classification_report, confusion_matrix
from app.config import Config
from app.ml.train_baseline import load_splits, clean_infinite_values

def tune_random_forest(X_train, y_train):
    """
    Perform randomized search for best Random Forest parameters.
    """
    print("\n🔍 Tuning Random Forest hyperparameters...")
    
    rf = RandomForestClassifier(random_state=42, n_jobs=-1)
    
    param_dist = {
        'n_estimators': [50, 100, 200, 300],
        'max_depth': [10, 20, 30, None],
        'min_samples_split': [2, 5, 10],
        'min_samples_leaf': [1, 2, 4],
        'max_features': ['sqrt', 'log2', None],
        'class_weight': ['balanced', 'balanced_subsample', None]
    }
    
    random_search = RandomizedSearchCV(
        rf,
        param_distributions=param_dist,
        n_iter=20,
        cv=3,
        scoring='f1_macro',
        random_state=42,
        n_jobs=-1,
        verbose=1
    )
    
    random_search.fit(X_train, y_train)
    
    print(f"✅ Best parameters: {random_search.best_params_}")
    print(f"✅ Best cross-validation score: {random_search.best_score_:.4f}")
    
    return random_search.best_estimator_

if __name__ == "__main__":
    print("="*50)
    print("🔧 RANDOM FOREST HYPERPARAMETER TUNING")
    print("="*50)
    
    X_train, X_test, y_train, y_test = load_splits()
    X_train = clean_infinite_values(X_train)
    X_test = clean_infinite_values(X_test)
    print("✅ Infinite values cleaned.")
    
    best_model = tune_random_forest(X_train, y_train)
    
    print("\n📊 Evaluating tuned model on test set...")
    y_pred = best_model.predict(X_test)
    print(classification_report(y_test, y_pred, zero_division=0))
    print("\nConfusion matrix:")
    print(confusion_matrix(y_test, y_pred))
    
    # Save tuned model
    model_path = os.path.join(Config.MODELS_FOLDER, 'random_forest_tuned.pkl')
    os.makedirs(Config.MODELS_FOLDER, exist_ok=True)
    with open(model_path, 'wb') as f:
        pickle.dump(best_model, f)
    print(f"\n✅ Model saved to {model_path}")
    print("\n✅ Tuning complete!")