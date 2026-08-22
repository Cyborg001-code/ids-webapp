from sqlalchemy import Column, Integer, String, Float, Boolean
from app import db

class Config(db.Model):
    __tablename__ = 'config'
    
    id = Column(Integer, primary_key=True, default=1)  # single row
    default_model = Column(String(50), default='random_forest_tuned')
    anomaly_threshold = Column(Float, default=0.5)  # for Isolation Forest
    alert_retention_days = Column(Integer, default=30)
    live_capture_timeout = Column(Integer, default=30)  # seconds
    enable_supervised = Column(Boolean, default=True)
    enable_anomaly = Column(Boolean, default=False)