"""
Dashboard routes for IDS visualization.
"""
import logging
from datetime import datetime, timedelta
from collections import defaultdict
from flask import Blueprint, render_template, jsonify, request
from app import db
from app.models import Alert, Flow, Config
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')
logger = logging.getLogger(__name__)

@dashboard_bp.route('/')
def index():
    return render_template('dashboard.html')

@dashboard_bp.route('/api/stats')
def stats():
    total_flows = db.session.query(func.count(Flow.id)).scalar() or 0
    total_alerts = db.session.query(func.count(Alert.id)).scalar() or 0
    yesterday = datetime.utcnow() - timedelta(days=1)
    recent_alerts = db.session.query(func.count(Alert.id)).filter(Alert.timestamp >= yesterday).scalar() or 0
    
    top_ips = db.session.query(
        Flow.src_ip,
        func.count(Alert.id).label('count')
    ).join(Alert, Alert.flow_id == Flow.id)\
     .group_by(Flow.src_ip)\
     .order_by(func.count(Alert.id).desc())\
     .limit(5).all()
    top_attackers = [{'ip': ip, 'count': cnt} for ip, cnt in top_ips]
    
    return jsonify({
        'total_flows': total_flows,
        'total_alerts': total_alerts,
        'recent_alerts_24h': recent_alerts,
        'top_attackers': top_attackers
    })

@dashboard_bp.route('/api/alerts')
def alerts():
    limit = request.args.get('limit', default=50, type=int)
    alerts = db.session.query(Alert, Flow).join(Flow, Alert.flow_id == Flow.id)\
            .order_by(Alert.timestamp.desc())\
            .limit(limit).all()
    data = []
    for alert, flow in alerts:
        data.append({
            'id': alert.id,
            'timestamp': alert.timestamp.isoformat(),
            'attack_type': alert.attack_type,
            'confidence': round(alert.confidence, 4),
            'severity': alert.severity,
            'src_ip': flow.src_ip,
            'dst_ip': flow.dst_ip,
            'src_port': flow.src_port,
            'dst_port': flow.dst_port,
            'proto': flow.proto,
            'model_used': alert.model_used
        })
    return jsonify(data)

@dashboard_bp.route('/api/timeline')
def timeline():
    hours = request.args.get('hours', default=24, type=int)
    time_ago = datetime.utcnow() - timedelta(hours=hours)
    alerts = Alert.query.filter(Alert.timestamp >= time_ago).order_by(Alert.timestamp).all()
    counts = defaultdict(int)
    for alert in alerts:
        bucket = alert.timestamp.replace(minute=0, second=0, microsecond=0)
        counts[bucket] += 1
    sorted_buckets = sorted(counts.keys())
    return jsonify({
        'labels': [b.isoformat() for b in sorted_buckets],
        'values': [counts[b] for b in sorted_buckets]
    })

@dashboard_bp.route('/api/flow_rate')
def flow_rate():
    now = datetime.utcnow()
    start = now - timedelta(seconds=60)
    flows = Flow.query.filter(Flow.timestamp >= start).order_by(Flow.timestamp).all()
    counts = defaultdict(int)
    for f in flows:
        ts = f.timestamp.replace(microsecond=0)
        counts[ts] += 1
    labels = []
    values = []
    for i in range(59, -1, -1):
        t = (now - timedelta(seconds=i)).replace(microsecond=0)
        labels.append(t.isoformat())
        values.append(counts.get(t, 0))
    return jsonify({'labels': labels, 'values': values})