import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Flask application configuration"""
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    # Database - Use simpler URI format
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'sqlite:///telegram.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session
    SESSION_TYPE = 'filesystem'
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours
    
    # Telegram
    basedir = os.path.abspath(os.path.dirname(__file__))
    SESSIONS_DIR = os.path.join(basedir, 'sessions')
    
    # Upload
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # SocketIO
    SOCKETIO_ASYNC_MODE = 'threading'
    
    @staticmethod
    def init_app(app):
        """Initialize application directories"""
        # Get basedir from app root path
        basedir = os.path.abspath(os.path.dirname(__file__))
        sessions_dir = os.path.join(basedir, 'sessions')
        instance_dir = os.path.join(basedir, 'instance')
        
        os.makedirs(sessions_dir, exist_ok=True)
        os.makedirs(instance_dir, exist_ok=True)
