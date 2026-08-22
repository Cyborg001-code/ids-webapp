#!/usr/bin/env python
"""
Explore the CIC-IDS2017 dataset.
Usage: python -m app.ml.explore_data
"""
import os
import pandas as pd
from app.config import Config

def explore_dataset(csv_path):
    """Load and inspect the dataset."""
    print("📊 Exploring CIC-IDS2017 Dataset")
    print("=" * 50)
    
    # Check if file exists
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return
    
    # Estimate file size
    file_size = os.path.getsize(csv_path) / (1024 * 1024)  # MB
    print(f"📁 File size: {file_size:.2f} MB")
    
    # Load only first 1000 rows for fast inspection (or load all if small)
    print("\n⏳ Loading dataset (first 5000 rows for inspection)...")
    try:
        df = pd.read_csv(csv_path, nrows=5000, low_memory=False)
        # Strip leading/trailing spaces from column names
        df.columns = df.columns.str.strip()
        print(f"✅ Loaded {len(df)} rows (sample)")
    except Exception as e:
        print(f"❌ Error loading CSV: {e}")
        return
    
    # Basic info
    print(f"\n📋 Dataset shape: {df.shape[0]} rows, {df.shape[1]} columns")
    
    # Show column names
    print("\n📝 First 20 columns:")
    for i, col in enumerate(df.columns[:20]):
        print(f"   {i+1:2d}. {col}")
    
    # Check for 'Label' column
    if 'Label' in df.columns:
        print("\n🏷️ Labels found in column: 'Label'")
        label_counts = df['Label'].value_counts()
        print("   Distribution (sample):")
        for label, count in label_counts.items():
            print(f"      {label}: {count} ({count/len(df)*100:.1f}%)")
    else:
        print("\n⚠️ No 'Label' column found. Check column names:")
        print(df.columns[:10].tolist())  # show first 10
    
    # Data types
    print("\n📊 Data types (first 10 columns):")
    for col in df.columns[:10]:
        print(f"   {col}: {df[col].dtype}")
    
    # Sample rows
    print("\n🔍 First 3 rows (transposed for readability):")
    print(df.iloc[:3].T.head(10))  # Show first 3 rows, first 10 columns transposed
    
    print("\n" + "=" * 50)
    print("✅ Exploration complete!")

if __name__ == "__main__":
    # Build path to the CSV file
    csv_file = "cicids2017.csv"
    file_path = os.path.join(Config.RAW_DATA_FOLDER, csv_file)
    
    # If you renamed it, adjust here:
    # file_path = os.path.join(Config.RAW_DATA_FOLDER, "cicids2017.csv")
    
    explore_dataset(file_path)