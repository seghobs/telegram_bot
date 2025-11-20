from models import db, TelegramAccount, Group, Operation, Setting

def init_db(app):
    """Initialize database with app context"""
    db.init_app(app)
    
    with app.app_context():
        db.create_all()
        init_default_settings()

def init_default_settings():
    """Create default settings if not exists"""
    defaults = [
        {'key': 'default_wait_time', 'value': '3', 'description': 'Default wait time between operations (seconds)'},
        {'key': 'max_members_per_operation', 'value': '100', 'description': 'Maximum members to process per operation'},
        {'key': 'enable_notifications', 'value': 'true', 'description': 'Enable toast notifications'},
    ]
    
    for default in defaults:
        existing = Setting.query.filter_by(key=default['key']).first()
        if not existing:
            setting = Setting(**default)
            db.session.add(setting)
    
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Error initializing settings: {e}")

def get_setting(key, default=None):
    """Get setting value by key"""
    setting = Setting.query.filter_by(key=key).first()
    return setting.value if setting else default

def set_setting(key, value, description=None):
    """Set or update setting"""
    setting = Setting.query.filter_by(key=key).first()
    if setting:
        setting.value = value
        if description:
            setting.description = description
    else:
        setting = Setting(key=key, value=value, description=description)
        db.session.add(setting)
    
    db.session.commit()
    return setting
