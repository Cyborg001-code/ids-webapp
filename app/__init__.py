from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from app.config import Config as AppConfig
from app.utils.logger import setup_logging

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config.from_object(AppConfig)
    db.init_app(app)
    
    with app.app_context():
        from app.models import Flow, Alert, Config
    
    # Register blueprints
    from app.routes.upload import upload_bp
    from app.routes.live import live_bp
    from app.routes.dashboard import dashboard_bp
    app.register_blueprint(upload_bp)
    app.register_blueprint(live_bp)
    app.register_blueprint(dashboard_bp)
    
    # Setup logging
    with app.app_context():
        setup_logging(app)
    
    @app.route('/')
    def hello():
        from flask import request
        app.logger.info(f"Root route accessed from {request.remote_addr}")
        return 'Hello, IDS!'
    
    return app