"""
Feature alignment between our internal features and CIC-IDS2017 dataset columns.
"""
import pandas as pd

# Mapping: our internal feature name -> CIC-IDS2017 column name
FEATURE_MAPPING = {
    # Flow duration (in microseconds in dataset, we'll convert to seconds later)
    'duration': 'Flow Duration',
    
    # Packet counts
    'packet_count': 'Total Fwd Packets',  # We'll sum forward + backward
    'byte_count': 'Total Length of Fwd Packets',  # We'll sum forward + backward
    
    # Packet rates (already in dataset)
    'packet_rate': 'Flow Packets/s',
    'byte_rate': 'Flow Bytes/s',
    
    # Average packet size
    'avg_packet_size': 'Average Packet Size',
    
    # Interarrival times
    'interarrival_mean': 'Flow IAT Mean',
    'interarrival_std': 'Flow IAT Std',
    
    # TCP flags
    'tcp_syn_count': 'SYN Flag Count',
    'tcp_ack_count': 'ACK Flag Count',
    'tcp_rst_count': 'RST Flag Count',
    'tcp_fin_count': 'FIN Flag Count',
}

def align_features(df, include_label=True):
    """
    Align dataset columns to our internal feature set.
    
    Args:
        df: DataFrame with CIC-IDS2017 columns
        include_label: Whether to keep the 'Label' column
    
    Returns:
        DataFrame with columns renamed to our internal names,
        plus 'Label' if requested.
    """
    # Create a copy to avoid modifying original
    df_aligned = df.copy()
    
    # Strip spaces from column names (handles the leading space issue)
    df_aligned.columns = df_aligned.columns.str.strip()
    
    # Build list of columns to keep
    columns_to_keep = []
    
    for our_name, dataset_name in FEATURE_MAPPING.items():
        if dataset_name in df_aligned.columns:
            columns_to_keep.append(dataset_name)
        else:
            print(f"⚠️ Warning: Dataset column '{dataset_name}' not found")
    
    # Add label column if requested
    if include_label and 'Label' in df_aligned.columns:
        columns_to_keep.append('Label')
    
    # Select only these columns
    df_selected = df_aligned[columns_to_keep]
    
    # Rename columns to our internal names (except 'Label')
    rename_map = {v: k for k, v in FEATURE_MAPPING.items() if v in columns_to_keep}
    if include_label and 'Label' in df_aligned.columns:
        rename_map['Label'] = 'Label'  # keep as 'Label'
    
    df_selected = df_selected.rename(columns=rename_map)
    
    # Special handling: packet_count and byte_count need to be sum of forward + backward
    if 'Total Fwd Packets' in df_aligned.columns and 'Total Backward Packets' in df_aligned.columns:
        df_selected['packet_count'] = df_aligned['Total Fwd Packets'] + df_aligned['Total Backward Packets']
    
    if 'Total Length of Fwd Packets' in df_aligned.columns and 'Total Length of Bwd Packets' in df_aligned.columns:
        df_selected['byte_count'] = df_aligned['Total Length of Fwd Packets'] + df_aligned['Total Length of Bwd Packets']
    
    # Convert duration from microseconds to seconds (our pipeline uses seconds)
    if 'duration' in df_selected.columns:
        df_selected['duration'] = df_selected['duration'] / 1_000_000.0
    
    return df_selected


def get_aligned_features():
    """Return list of feature names after alignment."""
    return list(FEATURE_MAPPING.keys())


def get_feature_mapping():
    """Return the feature mapping dictionary."""
    return FEATURE_MAPPING.copy()


if __name__ == "__main__":
    # Quick self-test
    print("Testing feature alignment...")
    sample_data = {
        ' Flow Duration': [1000000, 2000000],
        ' Total Fwd Packets': [10, 20],
        ' Total Backward Packets': [5, 10],
        ' Total Length of Fwd Packets': [100, 200],
        ' Total Length of Bwd Packets': [50, 100],
        ' Flow Packets/s': [15, 30],
        ' Flow Bytes/s': [150, 300],
        ' Average Packet Size': [10, 10],
        ' Flow IAT Mean': [0.01, 0.02],
        ' Flow IAT Std': [0.005, 0.01],
        ' SYN Flag Count': [1, 2],
        ' ACK Flag Count': [2, 3],
        ' RST Flag Count': [0, 1],
        ' FIN Flag Count': [0, 0],
        ' Label': ['BENIGN', 'DDoS']
    }
    df_test = pd.DataFrame(sample_data)
    print(f"Original shape: {df_test.shape}")
    
    df_aligned = align_features(df_test)
    print(f"Aligned shape: {df_aligned.shape}")
    print(f"Columns: {df_aligned.columns.tolist()}")
    print("\nAligned sample:")
    print(df_aligned.head())
    print("\n✅ Test complete!")