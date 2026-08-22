"""
Alert Manager for IDS.
Handles storage of flows and alerts based on predictions.
"""
import logging
from datetime import datetime
from app import db
from app.models import Flow, Alert, Config
from app.services import inference

logger = logging.getLogger(__name__)

class AlertManager:
    """Manage flow and alert creation based on predictions."""
    
    def __init__(self):
        # Load config from database (or use defaults)
        self.config = self._load_config()
        self.anomaly_threshold = self.config.anomaly_threshold if self.config else 0.5
        self.supervised_enabled = self.config.enable_supervised if self.config else True
        self.anomaly_enabled = self.config.enable_anomaly if self.config else False
    
    def _load_config(self):
        """Load configuration from DB, or create default if none."""
        try:
            config = Config.query.first()
            if config is None:
                # Create default config
                config = Config()
                db.session.add(config)
                db.session.commit()
                logger.info("Created default configuration.")
            return config
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return None
    
    def process_prediction(self, features, prediction_result, raw_pcap_path=None):
        """
        Process a flow and its prediction, store in DB, and create alerts if needed.
        
        Args:
            features: dict of flow features (aligned with FEATURE_MAPPING)
            prediction_result: dict from inference.predict_flow()
            raw_pcap_path: optional path to the PCAP file
        
        Returns:
            Alert object if created, else None
        """
        # Create Flow record
        flow = Flow(
            src_ip=features.get('src_ip', '0.0.0.0'),
            dst_ip=features.get('dst_ip', '0.0.0.0'),
            src_port=features.get('src_port'),
            dst_port=features.get('dst_port'),
            proto=features.get('proto'),
            duration=features.get('duration', 0),
            packet_count=features.get('packet_count', 0),
            byte_count=features.get('byte_count', 0),
            packet_rate=features.get('packet_rate', 0),
            byte_rate=features.get('byte_rate', 0),
            avg_packet_size=features.get('avg_packet_size', 0),
            interarrival_mean=features.get('interarrival_mean', 0),
            interarrival_std=features.get('interarrival_std', 0),
            tcp_syn_count=features.get('tcp_syn_count', 0),
            tcp_ack_count=features.get('tcp_ack_count', 0),
            tcp_rst_count=features.get('tcp_rst_count', 0),
            tcp_fin_count=features.get('tcp_fin_count', 0),
            raw_pcap_path=raw_pcap_path
        )
        db.session.add(flow)
        db.session.flush()  # get flow.id without committing yet
        
        # Determine if we need to create an alert
        alert = None
        
        # 1. Supervised rule (if enabled)
        if self.supervised_enabled and prediction_result.get('model_used') != 'isolation_forest':
            pred = prediction_result.get('prediction')
            if pred and pred != 'BENIGN':
                confidence = prediction_result.get('confidence', 0)
                alert = self._create_alert(
                    flow_id=flow.id,
                    attack_type=pred,
                    confidence=confidence,
                    model_used=prediction_result.get('model_used'),
                    is_anomaly=False
                )
        
        # 2. Anomaly rule (if enabled)
        if self.anomaly_enabled and prediction_result.get('is_anomaly') is not None:
            is_anomaly = prediction_result.get('is_anomaly', False)
            if is_anomaly:
                score = prediction_result.get('confidence', 0)
                # Check if score exceeds threshold
                if score >= self.anomaly_threshold:
                    alert = self._create_alert(
                        flow_id=flow.id,
                        attack_type='Anomaly',
                        confidence=score,
                        model_used=prediction_result.get('model_used', 'isolation_forest'),
                        is_anomaly=True
                    )
        
        db.session.commit()
        return alert
    
    def _create_alert(self, flow_id, attack_type, confidence, model_used, is_anomaly=False):
        """Helper to create an Alert record."""
        # Determine severity based on confidence and attack type
        severity = self._determine_severity(attack_type, confidence)
        
        alert = Alert(
            flow_id=flow_id,
            attack_type=attack_type,
            confidence=confidence,
            model_used=model_used,
            is_anomaly=1 if is_anomaly else 0,
            severity=severity
        )
        db.session.add(alert)
        logger.info(f"Alert created: {attack_type} (conf={confidence:.2f}, severity={severity})")
        return alert
    
    def _determine_severity(self, attack_type, confidence):
        """Determine severity based on attack type and confidence."""
        # High confidence attacks are severe
        if confidence > 0.9:
            return 'high'
        elif confidence > 0.7:
            return 'medium'
        else:
            return 'low'
    
    def get_recent_alerts(self, limit=100):
        """Retrieve recent alerts from DB."""
        try:
            alerts = Alert.query.order_by(Alert.timestamp.desc()).limit(limit).all()
            return [a.to_dict() for a in alerts]
        except Exception as e:
            logger.error(f"Error retrieving alerts: {e}")
            return []
    
    def get_recent_flows(self, limit=100):
        """Retrieve recent flows from DB."""
        try:
            flows = Flow.query.order_by(Flow.timestamp.desc()).limit(limit).all()
            return [f.to_dict() for f in flows]
        except Exception as e:
            logger.error(f"Error retrieving flows: {e}")
            return []