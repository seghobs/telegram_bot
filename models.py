from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class TelegramAccount(db.Model):
    """Telegram account credentials and session info"""
    __tablename__ = 'telegram_accounts'
    
    id = db.Column(db.Integer, primary_key=True)
    api_id = db.Column(db.Integer, nullable=False)
    api_hash = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False, unique=True)
    session_name = db.Column(db.String(100), unique=True)
    first_name = db.Column(db.String(100))
    username = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_used = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    operations = db.relationship('Operation', backref='account', lazy=True, cascade='all, delete-orphan')
    groups = db.relationship('Group', backref='account', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<TelegramAccount {self.phone}>'

class Group(db.Model):
    """Saved Telegram groups/channels"""
    __tablename__ = 'groups'
    
    id = db.Column(db.Integer, primary_key=True)
    account_id = db.Column(db.Integer, db.ForeignKey('telegram_accounts.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    username = db.Column(db.String(100))
    group_id = db.Column(db.BigInteger, unique=True)
    link = db.Column(db.String(200))
    member_count = db.Column(db.Integer, default=0)
    is_channel = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Group {self.name}>'

class Operation(db.Model):
    """Transfer operation logs"""
    __tablename__ = 'operations'
    
    id = db.Column(db.Integer, primary_key=True)
    account_id = db.Column(db.Integer, db.ForeignKey('telegram_accounts.id'), nullable=False)
    source_group = db.Column(db.String(200), nullable=False)
    target_group = db.Column(db.String(200), nullable=False)
    total_members = db.Column(db.Integer, default=0)
    processed = db.Column(db.Integer, default=0)
    successful = db.Column(db.Integer, default=0)
    failed = db.Column(db.Integer, default=0)
    skipped = db.Column(db.Integer, default=0)
    wait_time = db.Column(db.Integer, default=3)
    status = db.Column(db.String(20), default='pending')  # pending, running, completed, failed, stopped
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    error_message = db.Column(db.Text)
    
    def __repr__(self):
        return f'<Operation {self.id}: {self.source_group} -> {self.target_group}>'

class Setting(db.Model):
    """Application settings"""
    __tablename__ = 'settings'
    
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    description = db.Column(db.String(200))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Setting {self.key}>'
