import os
from dotenv import load_dotenv

# Load environment variables from .env file (if it exists)
load_dotenv()

class Config:
    """Base configuration."""
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

    # Paths
    BASE_DIR = os.path.abspath(os.path.dirname(__file__) + '/..')
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    UPLOAD_FOLDER = os.path.join(DATA_DIR, 'uploads')
    MODELS_FOLDER = os.path.join(DATA_DIR, 'models')
    RAW_DATA_FOLDER = os.path.join(DATA_DIR, 'raw')
    LOGS_FOLDER = os.path.join(BASE_DIR, 'logs')

    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        f'sqlite:///{os.path.join(DATA_DIR, "ids.db")}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Upload limits
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500 MB

    # Model settings
    DEFAULT_MODEL = 'random_forest'  # or 'xgboost'
    ANOMALY_THRESHOLD = 0.6  # for Isolation Forest anomaly score

    # Alert settings
    ALERT_RETENTION_DAYS = 30

    # Logging
    LOG_FILE = os.path.join(LOGS_FOLDER, 'ids_app.log')
    LOG_LEVEL = 'INFO'

    # Live capture settings
    PCAP_SNAPLEN = 65535
    PCAP_TIMEOUT = 30  # seconds

    # Security
    WTF_CSRF_ENABLED = True