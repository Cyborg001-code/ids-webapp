#!/usr/bin/env python
"""
Split the aligned dataset into train and test sets.
Saves to data/processed/ as pickle files for fast loading.
"""
import os
import pandas as pd
from sklearn.model_selection import train_test_split
import pickle
from app.config import Config
from app.ml.feature_align import align_features

def load_and_split(sample_size=None, test_size=0.2, random_state=42):
    """
    Load the dataset, align features, and split.
    
    Args:
        sample_size: If provided, use only this many rows (for memory).
        test_size: Proportion of test set.
        random_state: Seed for reproducibility.
    
    Returns:
        X_train, X_test, y_train, y_test (DataFrames/Series)
    """
    # Path to the raw CSV
    csv_path = os.path.join(Config.RAW_DATA_FOLDER, "cicids2017.csv")
    
    print(f"📁 Loading dataset from: {csv_path}")
    
    # Read the CSV (optionally limit rows)
    if sample_size:
        df = pd.read_csv(csv_path, nrows=sample_size, low_memory=False)
    else:
        df = pd.read_csv(csv_path, low_memory=False)
    
    print(f"✅ Loaded {len(df)} rows")
    
    # Align features (this also strips column names)
    df_aligned = align_features(df)
    
    # Drop rows with missing values (if any) – we'll handle this properly later
    initial_len = len(df_aligned)
    df_aligned = df_aligned.dropna()
    if len(df_aligned) < initial_len:
        print(f"⚠️ Dropped {initial_len - len(df_aligned)} rows with missing values")
    
    # Separate features and labels
    X = df_aligned.drop(columns=['Label'])
    y = df_aligned['Label']
    
    # Print class distribution
    print(f"\n📊 Full dataset class distribution:")
    print(y.value_counts())
    
    # Stratified split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=test_size,
        random_state=random_state,
        stratify=y
    )
    
    print(f"\n📊 Train set size: {len(X_train)} ({len(X_train)/len(X)*100:.1f}%)")
    print(f"   Test set size: {len(X_test)} ({len(X_test)/len(X)*100:.1f}%)")
    
    print("\n📊 Train set class distribution:")
    print(y_train.value_counts(normalize=True))
    print("\n📊 Test set class distribution:")
    print(y_test.value_counts(normalize=True))
    
    return X_train, X_test, y_train, y_test

def save_splits(X_train, X_test, y_train, y_test, folder='data/processed/'):
    """Save the splits to pickle files."""
    os.makedirs(folder, exist_ok=True)
    
    # Combine into dictionaries for easy saving
    splits = {
        'X_train': X_train,
        'X_test': X_test,
        'y_train': y_train,
        'y_test': y_test
    }
    
    for name, data in splits.items():
        path = os.path.join(folder, f"{name}.pkl")
        with open(path, 'wb') as f:
            pickle.dump(data, f)
        print(f"✅ Saved {name} to {path}")

if __name__ == "__main__":
    # For first test, use a smaller sample (e.g., 50,000 rows) to save time
    # Change to None to load the entire dataset
    SAMPLE_SIZE = 50000  # Use 50k rows for quick testing; set to None for full dataset
    
    print("=" * 50)
    print("📦 CIC-IDS2017 Train/Test Split")
    print("=" * 50)
    
    X_train, X_test, y_train, y_test = load_and_split(sample_size=SAMPLE_SIZE)
    
    save_splits(X_train, X_test, y_train, y_test)
    
    print("\n✅ Split complete!")