from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from app import db

class Alert(db.Model):
    __tablename__ = 'alerts'
    
    id = Column(Integer, primary_key=True)
    flow_id = Column(Integer, ForeignKey('flows.id'), nullable=False)
    attack_type = Column(String(50))  # 'BENIGN', 'DDoS', 'PortScan', etc.
    confidence = Column(Float)  # probability or anomaly score
    model_used = Column(String(50))  # 'random_forest', 'xgboost', 'isolation_forest'
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_anomaly = Column(Integer, default=0)  # 0=benign, 1=attack (for Isolation Forest)
    severity = Column(String(20))  # 'low', 'medium', 'high' (we'll derive)
    
    def to_dict(self):
        return {
            'id': self.id,
            'flow_id': self.flow_id,
            'attack_type': self.attack_type,
            'confidence': self.confidence,
            'model_used': self.model_used,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'is_anomaly': self.is_anomaly,
            'severity': self.severity,
        }