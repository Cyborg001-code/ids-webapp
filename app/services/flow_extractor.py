"""
Flow extraction and feature computation for IDS.
Supports three aggregation modes:
- '5tuple': bidirectional 5‑tuple (src_ip, src_port, dst_ip, dst_port, proto)
- 'ignore_src_port': (src_ip, dst_ip, dst_port, proto) – for port‑based DDoS
- 'dst_only': (dst_ip, dst_port, proto) – for full DDoS (many sources)
"""
import logging
import statistics
from collections import defaultdict
from scapy.all import rdpcap
from scapy.layers.inet import IP, TCP, UDP
import pickle
import os
from app.config import Config

logger = logging.getLogger(__name__)

# ---------- PCAP Reader ----------
def read_pcap_basic(pcap_path):
    """Read PCAP, extract basic packet info."""
    try:
        packets = rdpcap(pcap_path)
        logger.info(f"Read {len(packets)} packets from {pcap_path}")
    except Exception as e:
        logger.error(f"Failed to read PCAP: {e}")
        return []
    
    packet_data = []
    for pkt in packets:
        if IP not in pkt:
            continue
        src_ip = pkt[IP].src
        dst_ip = pkt[IP].dst
        proto = pkt[IP].proto
        pkt_len = len(pkt)
        timestamp = pkt.time
        src_port = dst_port = None
        tcp_flags = None
        if TCP in pkt:
            src_port = pkt[TCP].sport
            dst_port = pkt[TCP].dport
            tcp_flags = pkt[TCP].flags
        elif UDP in pkt:
            src_port = pkt[UDP].sport
            dst_port = pkt[UDP].dport
        packet_data.append({
            'src_ip': src_ip,
            'dst_ip': dst_ip,
            'proto': proto,
            'length': pkt_len,
            'timestamp': timestamp,
            'src_port': src_port,
            'dst_port': dst_port,
            'tcp_flags': tcp_flags
        })
    logger.info(f"Extracted {len(packet_data)} IP packets")
    return packet_data


# ---------- Aggregation Functions ----------
def aggregate_flows(packet_list):
    """Original 5‑tuple aggregation (bidirectional)."""
    flows = {}
    for pkt in packet_list:
        src_ip, dst_ip, src_port, dst_port, proto = (
            pkt['src_ip'], pkt['dst_ip'],
            pkt.get('src_port'), pkt.get('dst_port'),
            pkt['proto']
        )
        length, timestamp = pkt['length'], pkt['timestamp']
        # Normalize bidirectional
        if (src_ip > dst_ip) or (src_ip == dst_ip and (src_port or 0) > (dst_port or 0)):
            key_src_ip, key_dst_ip = dst_ip, src_ip
            key_src_port, key_dst_port = dst_port, src_port
        else:
            key_src_ip, key_dst_ip = src_ip, dst_ip
            key_src_port, key_dst_port = src_port, dst_port
        key = (key_src_ip, key_dst_ip, key_src_port or 0, key_dst_port or 0, proto)
        if key not in flows:
            flows[key] = {
                'src_ip': key_src_ip, 'dst_ip': key_dst_ip,
                'src_port': key_src_port, 'dst_port': key_dst_port,
                'proto': proto,
                'start_time': timestamp, 'end_time': timestamp,
                'packet_count': 0, 'byte_count': 0
            }
        flow = flows[key]
        flow['packet_count'] += 1
        flow['byte_count'] += length
        flow['start_time'] = min(flow['start_time'], timestamp)
        flow['end_time'] = max(flow['end_time'], timestamp)
    return list(flows.values())


def aggregate_flows_by_dst(packet_list):
    """Aggregate by (src_ip, dst_ip, dst_port, proto) – ignores source port."""
    flows = {}
    for pkt in packet_list:
        src_ip, dst_ip, dst_port, proto = (
            pkt['src_ip'], pkt['dst_ip'],
            pkt.get('dst_port') or 0, pkt['proto']
        )
        length, timestamp = pkt['length'], pkt['timestamp']
        key = (src_ip, dst_ip, dst_port, proto)
        if key not in flows:
            flows[key] = {
                'src_ip': src_ip, 'dst_ip': dst_ip,
                'src_port': 0,  # ignored
                'dst_port': dst_port,
                'proto': proto,
                'start_time': timestamp, 'end_time': timestamp,
                'packet_count': 0, 'byte_count': 0
            }
        flow = flows[key]
        flow['packet_count'] += 1
        flow['byte_count'] += length
        flow['start_time'] = min(flow['start_time'], timestamp)
        flow['end_time'] = max(flow['end_time'], timestamp)
    return list(flows.values())


def aggregate_by_dst_only(packet_list):
    """Aggregate by (dst_ip, dst_port, proto) – ignores source IP and port."""
    flows = {}
    for pkt in packet_list:
        dst_ip = pkt['dst_ip']
        dst_port = pkt.get('dst_port') or 0
        proto = pkt['proto']
        length = pkt['length']
        timestamp = pkt['timestamp']
        key = (dst_ip, dst_port, proto)
        if key not in flows:
            flows[key] = {
                'src_ip': '0.0.0.0',      # aggregated, no single source
                'dst_ip': dst_ip,
                'src_port': 0,
                'dst_port': dst_port,
                'proto': proto,
                'start_time': timestamp,
                'end_time': timestamp,
                'packet_count': 0,
                'byte_count': 0
            }
        flow = flows[key]
        flow['packet_count'] += 1
        flow['byte_count'] += length
        flow['start_time'] = min(flow['start_time'], timestamp)
        flow['end_time'] = max(flow['end_time'], timestamp)
    return list(flows.values())


# ---------- Feature Computation ----------
def compute_flow_features(packet_list, flows, group_by='5tuple'):
    """
    Compute features for each flow.
    group_by must match the aggregation mode:
    - '5tuple'       : uses bidirectional 5‑tuple keys
    - 'ignore_src_port' : uses (src_ip, dst_ip, dst_port, proto)
    - 'dst_only'     : uses (dst_ip, dst_port, proto)
    """
    # Group packets by the same key used in aggregation
    flow_packets = defaultdict(list)
    for pkt in packet_list:
        src_ip, dst_ip, src_port, dst_port, proto = (
            pkt['src_ip'], pkt['dst_ip'],
            pkt.get('src_port'), pkt.get('dst_port'),
            pkt['proto']
        )
        if group_by == 'dst_only':
            key = (dst_ip, dst_port or 0, proto)
        elif group_by == 'ignore_src_port':
            key = (src_ip, dst_ip, dst_port or 0, proto)
        else:  # '5tuple' (default)
            if (src_ip > dst_ip) or (src_ip == dst_ip and (src_port or 0) > (dst_port or 0)):
                key_src_ip, key_dst_ip = dst_ip, src_ip
                key_src_port, key_dst_port = dst_port, src_port
            else:
                key_src_ip, key_dst_ip = src_ip, dst_ip
                key_src_port, key_dst_port = src_port, dst_port
            key = (key_src_ip, key_dst_ip, key_src_port or 0, key_dst_port or 0, proto)
        flow_packets[key].append(pkt)

    enhanced_flows = []
    for flow in flows:
        # Reconstruct the key used for this flow
        if group_by == 'dst_only':
            key = (flow['dst_ip'], flow.get('dst_port') or 0, flow['proto'])
        elif group_by == 'ignore_src_port':
            key = (flow['src_ip'], flow['dst_ip'], flow.get('dst_port') or 0, flow['proto'])
        else:
            key = (flow['src_ip'], flow['dst_ip'], flow.get('src_port') or 0, flow.get('dst_port') or 0, flow['proto'])
        
        pkts = flow_packets.get(key, [])
        if not pkts:
            continue  # should not happen if logic is consistent

        pkts_sorted = sorted(pkts, key=lambda x: x['timestamp'])
        timestamps = [p['timestamp'] for p in pkts_sorted]
        lengths = [p['length'] for p in pkts_sorted]

        duration = max(timestamps) - min(timestamps) if len(timestamps) > 1 else 0
        packet_count = flow['packet_count']
        byte_count = flow['byte_count']

        packet_rate = packet_count / duration if duration > 0 else packet_count
        byte_rate = byte_count / duration if duration > 0 else byte_count
        avg_packet_size = byte_count / packet_count if packet_count > 0 else 0

        # Interarrival times
        interarrival_times = []
        if len(timestamps) > 1:
            for i in range(1, len(timestamps)):
                interarrival_times.append(timestamps[i] - timestamps[i-1])
        interarrival_mean = statistics.mean(interarrival_times) if interarrival_times else 0
        interarrival_std = statistics.stdev(interarrival_times) if len(interarrival_times) > 1 else 0

        # TCP flags
        syn_count = ack_count = rst_count = fin_count = 0
        if flow['proto'] == 6:
            for p in pkts_sorted:
                flags = p.get('tcp_flags')
                if flags is not None:
                    if flags & 0x02: syn_count += 1
                    if flags & 0x10: ack_count += 1
                    if flags & 0x04: rst_count += 1
                    if flags & 0x01: fin_count += 1

        enhanced = flow.copy()
        enhanced.update({
            'duration': duration,
            'packet_rate': packet_rate,
            'byte_rate': byte_rate,
            'avg_packet_size': avg_packet_size,
            'interarrival_mean': interarrival_mean,
            'interarrival_std': interarrival_std,
            'tcp_syn_count': syn_count,
            'tcp_ack_count': ack_count,
            'tcp_rst_count': rst_count,
            'tcp_fin_count': fin_count,
        })
        enhanced_flows.append(enhanced)

    return enhanced_flows

# ---------- Scaler for Feature Normalization ----------
_scaler = None

def get_scaler():
    global _scaler
    if _scaler is not None:
        return _scaler
    # Try full scaler first
    scaler_path_full = os.path.join(Config.MODELS_FOLDER, 'scaler_full.pkl')
    scaler_path = os.path.join(Config.MODELS_FOLDER, 'scaler.pkl')
    if os.path.exists(scaler_path_full):
        with open(scaler_path_full, 'rb') as f:
            _scaler = pickle.load(f)
        logger.info("✅ Loaded full scaler from training data")
    elif os.path.exists(scaler_path):
        with open(scaler_path, 'rb') as f:
            _scaler = pickle.load(f)
        logger.info("✅ Loaded scaler from training data")
    else:
        logger.warning("⚠️ Scaler not found – using identity scaling")
        _scaler = None
    return _scaler

def scale_features(feature_dict):
    """
    Apply the trained scaler to a feature dict.
    Returns a new dict with scaled values.
    """
    scaler = get_scaler()
    if scaler is None:
        return feature_dict  # no scaling
    # Get feature names in correct order
    from app.services.inference import get_feature_names
    feature_names = get_feature_names()
    import numpy as np
    # Build array in correct order
    values = np.array([[feature_dict.get(name, 0) for name in feature_names]])
    scaled = scaler.transform(values)
    # Map back to dict
    scaled_dict = {name: scaled[0][i] for i, name in enumerate(feature_names)}
    # Preserve IP/port info (not scaled)
    for key in ['src_ip', 'dst_ip', 'src_port', 'dst_port', 'proto']:
        if key in feature_dict:
            scaled_dict[key] = feature_dict[key]
    return scaled_dict