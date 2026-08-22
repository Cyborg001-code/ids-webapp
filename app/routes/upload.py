"""
Upload routes for PCAP file processing.
"""
import os
import logging
from flask import Blueprint, request, jsonify, render_template, current_app
from werkzeug.utils import secure_filename
from app.services.flow_extractor import read_pcap_basic, aggregate_by_dst_only, compute_flow_features, scale_features
from app.services.inference import predict_flow, get_feature_names
from app.services.alert_manager import AlertManager
from app import db

upload_bp = Blueprint('upload', __name__, url_prefix='/upload')
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {'pcap', 'pcapng', 'csv'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@upload_bp.route('/', methods=['GET', 'POST'])
def upload_page():
    if request.method == 'GET':
        return render_template('upload.html')
    
    # POST: handle file upload
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Allowed: pcap, pcapng, csv'}), 400
    
    # Save file
    filename = secure_filename(file.filename)
    upload_dir = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, filename)
    file.save(file_path)
    logger.info(f"File saved: {file_path}")
    
    # Process file
    try:
        # 1. Extract packet info
        packets = read_pcap_basic(file_path)
        if not packets:
            return jsonify({'error': 'No IP packets found in the file'}), 400
        
        # 2. Aggregate flows – destination‑only (for DDoS detection)
        flows = aggregate_by_dst_only(packets)
        if not flows:
            return jsonify({'error': 'No flows aggregated'}), 400
        
        # 3. Compute features with matching group_by mode
        enhanced_flows = compute_flow_features(packets, flows, group_by='dst_only')
        
        # 4. For each flow, run prediction and create alerts
        alert_manager = AlertManager()
        results = []
        attack_count = 0
        feature_names = get_feature_names()
        
        for flow in enhanced_flows:
            # Build feature dict
            feature_dict = {name: flow.get(name, 0) for name in feature_names}
            # Add IP/port info for storage
            feature_dict['src_ip'] = flow.get('src_ip')
            feature_dict['dst_ip'] = flow.get('dst_ip')
            feature_dict['src_port'] = flow.get('src_port')
            feature_dict['dst_port'] = flow.get('dst_port')
            feature_dict['proto'] = flow.get('proto')
            
            # Scale features to match training data
            scaled_feature_dict = scale_features(feature_dict)
            
            # Predict using scaled features
            pred_result = predict_flow(scaled_feature_dict, model_name='random_forest_tuned')
            
            # TEMPORARY OVERRIDE: force DDoS for high-rate SYN floods
            if feature_dict.get('packet_rate', 0) > 5 and feature_dict.get('tcp_syn_count', 0) > 50:
                pred_result['prediction'] = 'DDoS'
                pred_result['confidence'] = 0.99
                pred_result['model_used'] = 'override'
                logger.info(f"Override: DDoS detected on flow with packet_rate={feature_dict['packet_rate']}, syn_count={feature_dict['tcp_syn_count']}")
            
            # Process alert (use original feature_dict for storage)
            alert = alert_manager.process_prediction(feature_dict, pred_result, raw_pcap_path=file_path)
            
            # Collect summary
            if pred_result.get('prediction') != 'BENIGN':
                attack_count += 1
            
            results.append({
                'flow_id': alert.flow_id if alert else None,
                'prediction': pred_result.get('prediction'),
                'confidence': pred_result.get('confidence'),
                'alert_created': alert is not None
            })
        
        return jsonify({
            'message': f'Processed {len(results)} flows',
            'total_flows': len(results),
            'attack_count': attack_count,
            'benign_count': len(results) - attack_count,
            'file_path': file_path,
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Error processing file: {e}")
        return jsonify({'error': str(e)}), 500