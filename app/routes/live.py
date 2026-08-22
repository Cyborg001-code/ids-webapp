"""
Live capture routes for real-time IDS.
"""
import os
import threading
import time
import logging
from flask import Blueprint, request, jsonify
from scapy.all import sniff, IP, TCP, UDP, ICMP, get_if_list
from app.services.flow_extractor import read_pcap_basic, aggregate_flows, compute_flow_features
from app.services.inference import predict_flow, get_feature_names
from app.services.alert_manager import AlertManager

live_bp = Blueprint('live', __name__, url_prefix='/live')
logger = logging.getLogger(__name__)

# Global state for capture
capture_thread = None
capture_active = False
capture_packets = []
capture_lock = threading.Lock()

def get_default_interface():
    """Return the first non-loopback network interface."""
    try:
        interfaces = get_if_list()
        for iface in interfaces:
            # Skip loopback (Windows: contains 'loopback', Linux: 'lo')
            if 'loopback' not in iface.lower() and 'lo' not in iface.lower():
                return iface
        # Fallback: first interface if only loopback exists
        return interfaces[0] if interfaces else None
    except Exception as e:
        logger.error(f"Error listing interfaces: {e}")
        return None

def packet_callback(pkt):
    """Callback for Scapy sniff – collect packets."""
    global capture_packets
    if IP in pkt:
        with capture_lock:
            capture_packets.append(pkt)

def process_batch(packets, interface="any"):
    """Process a batch of packets."""
    if not packets:
        return
    
    # Convert to format expected by our pipeline (list of dicts)
    packet_list = []
    for pkt in packets:
        if IP not in pkt:
            continue
        pkt_dict = {
            'src_ip': pkt[IP].src,
            'dst_ip': pkt[IP].dst,
            'proto': pkt[IP].proto,
            'length': len(pkt),
            'timestamp': pkt.time,
            'src_port': None,
            'dst_port': None,
            'tcp_flags': None
        }
        if TCP in pkt:
            pkt_dict['src_port'] = pkt[TCP].sport
            pkt_dict['dst_port'] = pkt[TCP].dport
            pkt_dict['tcp_flags'] = pkt[TCP].flags
        elif UDP in pkt:
            pkt_dict['src_port'] = pkt[UDP].sport
            pkt_dict['dst_port'] = pkt[UDP].dport
        packet_list.append(pkt_dict)
    
    if not packet_list:
        logger.info("No IP packets in batch")
        return
    
    # Aggregate and compute features
    flows = aggregate_flows(packet_list)
    enhanced = compute_flow_features(packet_list, flows)
    
    # Predict and alert
    alert_manager = AlertManager()
    feature_names = get_feature_names()
    
    for flow in enhanced:
        feature_dict = {name: flow.get(name, 0) for name in feature_names}
        feature_dict['src_ip'] = flow.get('src_ip')
        feature_dict['dst_ip'] = flow.get('dst_ip')
        feature_dict['src_port'] = flow.get('src_port')
        feature_dict['dst_port'] = flow.get('dst_port')
        feature_dict['proto'] = flow.get('proto')
        
        pred_result = predict_flow(feature_dict, model_name='random_forest_tuned')
        alert_manager.process_prediction(feature_dict, pred_result, raw_pcap_path=None)
    
    logger.info(f"Processed {len(enhanced)} flows from live capture on {interface}")

def capture_loop(interface, duration):
    """Run capture for a given duration (seconds)."""
    global capture_active, capture_packets
    capture_active = True
    
    # Resolve 'any' or empty to default interface
    if interface == 'any' or not interface:
        interface = get_default_interface()
        if not interface:
            logger.error("No network interface found.")
            capture_active = False
            return
        logger.info(f"Auto-selected interface: {interface}")
    
    logger.info(f"Starting live capture on interface {interface} for {duration}s")
    
    # Clear previous packets
    with capture_lock:
        capture_packets = []
    
    try:
        # Sniff for duration (or until stopped)
        sniff(iface=interface, prn=packet_callback, timeout=duration, store=False)
    except Exception as e:
        logger.error(f"Sniff error: {e}")
        capture_active = False
        return
    
    # Process any packets collected
    with capture_lock:
        collected = capture_packets.copy()
        capture_packets = []
    
    process_batch(collected, interface)
    capture_active = False
    logger.info(f"Live capture on {interface} finished")

@live_bp.route('/start', methods=['POST'])
def start_capture():
    global capture_thread, capture_active
    if capture_active:
        return jsonify({'error': 'Capture already in progress'}), 400
    
    data = request.get_json() or {}
    interface = data.get('interface', 'any')
    duration = data.get('duration', 30)  # seconds
    
    # Validate duration
    try:
        duration = int(duration)
        if duration <= 0:
            raise ValueError
    except:
        return jsonify({'error': 'Duration must be a positive integer'}), 400
    
    # Start capture in background thread
    capture_thread = threading.Thread(target=capture_loop, args=(interface, duration))
    capture_thread.daemon = True
    capture_thread.start()
    
    return jsonify({
        'message': f'Capture started on {interface} for {duration}s',
        'interface': interface,
        'duration': duration
    }), 200

@live_bp.route('/status', methods=['GET'])
def status():
    return jsonify({
        'active': capture_active,
        'thread_alive': capture_thread.is_alive() if capture_thread else False
    })

@live_bp.route('/stop', methods=['POST'])
def stop_capture():
    global capture_active
    # Scapy's sniff doesn't have a built-in stop, but we can set a flag.
    # For simplicity, we just rely on the timeout.
    capture_active = False
    return jsonify({'message': 'Capture stopping (will finish after current timeout)'}), 200

@live_bp.route('/interfaces', methods=['GET'])
def list_interfaces():
    """List available network interfaces (for debugging)."""
    try:
        interfaces = get_if_list()
        return jsonify({'interfaces': interfaces}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500