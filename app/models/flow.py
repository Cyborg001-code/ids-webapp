from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, BigInteger, Text
from app import db  # we'll set up db in __init__.py later

class Flow(db.Model):
    __tablename__ = 'flows'
    
    id = Column(Integer, primary_key=True)
    src_ip = Column(String(45), nullable=False)
    dst_ip = Column(String(45), nullable=False)
    src_port = Column(Integer)
    dst_port = Column(Integer)
    proto = Column(Integer)  # 6=TCP, 17=UDP, 1=ICMP, etc.
    duration = Column(Float)
    packet_count = Column(Integer)
    byte_count = Column(BigInteger)
    packet_rate = Column(Float)
    byte_rate = Column(Float)
    avg_packet_size = Column(Float)
    interarrival_mean = Column(Float)
    interarrival_std = Column(Float)
    tcp_syn_count = Column(Integer)
    tcp_ack_count = Column(Integer)
    tcp_rst_count = Column(Integer)
    tcp_fin_count = Column(Integer)
    timestamp = Column(DateTime, default=datetime.utcnow)
    raw_pcap_path = Column(String(255))  # path to original PCAP file (optional)
    
    # Relationship with Alert (one-to-many)
    alerts = db.relationship('Alert', backref='flow', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'src_ip': self.src_ip,
            'dst_ip': self.dst_ip,
            'src_port': self.src_port,
            'dst_port': self.dst_port,
            'proto': self.proto,
            'duration': self.duration,
            'packet_count': self.packet_count,
            'byte_count': self.byte_count,
            'packet_rate': self.packet_rate,
            'byte_rate': self.byte_rate,
            'avg_packet_size': self.avg_packet_size,
            'interarrival_mean': self.interarrival_mean,
            'interarrival_std': self.interarrival_std,
            'tcp_syn_count': self.tcp_syn_count,
            'tcp_ack_count': self.tcp_ack_count,
            'tcp_rst_count': self.tcp_rst_count,
            'tcp_fin_count': self.tcp_fin_count,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'raw_pcap_path': self.raw_pcap_path,
        }