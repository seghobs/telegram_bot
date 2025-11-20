from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit
from datetime import datetime
from config import Config
from database import init_db, get_setting, set_setting
from models import db, TelegramAccount, Operation, Group
from telegram_service import telegram_service

app = Flask(__name__)
app.config.from_object(Config)

# Initialize directories FIRST
Config.init_app(app)

# Then initialize database
init_db(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# ==================== ROUTES ====================

@app.route('/')
def index():
    """Landing page"""
    if 'phone' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Telegram login page"""
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    """Main dashboard"""
    if 'phone' not in session:
        return redirect(url_for('login'))
    
    account = TelegramAccount.query.filter_by(phone=session['phone']).first()
    
    # Get statistics
    total_operations = Operation.query.filter_by(account_id=account.id).count()
    successful_ops = Operation.query.filter_by(account_id=account.id, status='completed').count()
    total_transferred = db.session.query(db.func.sum(Operation.successful)).filter_by(account_id=account.id).scalar() or 0
    
    stats = {
        'total_operations': total_operations,
        'successful_operations': successful_ops,
        'total_transferred': total_transferred,
        'saved_groups': Group.query.filter_by(account_id=account.id).count()
    }
    
    return render_template('dashboard.html', account=account, stats=stats)

@app.route('/transfer')
def transfer():
    """Transfer page"""
    if 'phone' not in session:
        return redirect(url_for('login'))
    
    account = TelegramAccount.query.filter_by(phone=session['phone']).first()
    default_wait = get_setting('default_wait_time', '3')
    
    return render_template('transfer.html', account=account, default_wait=default_wait)

@app.route('/groups')
def groups():
    """Groups management page"""
    if 'phone' not in session:
        return redirect(url_for('login'))
    
    account = TelegramAccount.query.filter_by(phone=session['phone']).first()
    saved_groups = Group.query.filter_by(account_id=account.id).all()
    
    return render_template('groups.html', account=account, groups=saved_groups)

@app.route('/history')
def history():
    """Operation history page"""
    if 'phone' not in session:
        return redirect(url_for('login'))
    
    account = TelegramAccount.query.filter_by(phone=session['phone']).first()
    operations = Operation.query.filter_by(account_id=account.id).order_by(Operation.started_at.desc()).all()
    
    return render_template('history.html', account=account, operations=operations)

@app.route('/settings')
def settings():
    """Settings page"""
    if 'phone' not in session:
        return redirect(url_for('login'))
    
    account = TelegramAccount.query.filter_by(phone=session['phone']).first()
    app_settings = {
        'default_wait_time': get_setting('default_wait_time', '3'),
        'max_members_per_operation': get_setting('max_members_per_operation', '100'),
        'enable_notifications': get_setting('enable_notifications', 'true')
    }
    
    return render_template('settings.html', account=account, app_settings=app_settings)

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    return redirect(url_for('index'))

# ==================== API ENDPOINTS ====================

@app.route('/api/send-code', methods=['POST'])
def api_send_code():
    """Send SMS verification code"""
    data = request.json
    api_id = int(data.get('api_id'))
    api_hash = data.get('api_hash')
    phone = data.get('phone')
    
    try:
        telegram_service.send_code(api_id, api_hash, phone)
        
        # Store in session temporarily
        session['temp_api_id'] = api_id
        session['temp_api_hash'] = api_hash
        session['temp_phone'] = phone
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/verify-code', methods=['POST'])
def api_verify_code():
    """Verify SMS code and login"""
    data = request.json
    code = data.get('code')
    password = data.get('password')
    
    api_id = session.get('temp_api_id')
    api_hash = session.get('temp_api_hash')
    phone = session.get('temp_phone')
    
    if not all([api_id, api_hash, phone]):
        return jsonify({'success': False, 'error': 'Session expired'}), 400
    
    result = telegram_service.verify_code(api_id, api_hash, phone, code, password)
    
    if result.get('success'):
        # Clear temp session
        session.pop('temp_api_id', None)
        session.pop('temp_api_hash', None)
        session.pop('temp_phone', None)
        
        # Set permanent session
        session['phone'] = phone
        session['user'] = result['user']
        
    return jsonify(result)

@app.route('/api/groups')
def api_get_groups():
    """Get user's Telegram groups"""
    if 'phone' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    groups = telegram_service.get_groups(session['phone'])
    return jsonify({'groups': groups})

@app.route('/api/save-group', methods=['POST'])
def api_save_group():
    """Save a group to database"""
    if 'phone' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.json
    account = TelegramAccount.query.filter_by(phone=session['phone']).first()
    
    group = Group(
        account_id=account.id,
        name=data.get('name'),
        username=data.get('username'),
        group_id=data.get('group_id'),
        link=data.get('link'),
        member_count=data.get('member_count', 0),
        is_channel=data.get('is_channel', False)
    )
    
    db.session.add(group)
    db.session.commit()
    
    return jsonify({'success': True, 'id': group.id})

@app.route('/api/start-transfer', methods=['POST'])
def api_start_transfer():
    """Start member transfer operation"""
    if 'phone' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.json
    account = TelegramAccount.query.filter_by(phone=session['phone']).first()
    
    # Create operation record
    operation = Operation(
        account_id=account.id,
        source_group=data.get('source'),
        target_group=data.get('target'),
        wait_time=int(data.get('wait_time', 3)),
        status='pending'
    )
    
    db.session.add(operation)
    db.session.commit()
    
    # Start transfer in background
    telegram_service.start_transfer(
        operation.id,
        session['phone'],
        data.get('source'),
        data.get('target'),
        int(data.get('wait_time', 3)),
        socketio
    )
    
    return jsonify({'success': True, 'operation_id': operation.id})

@app.route('/api/settings', methods=['POST'])
def api_update_settings():
    """Update application settings"""
    if 'phone' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.json
    
    for key, value in data.items():
        set_setting(key, value)
    
    return jsonify({'success': True})

# ==================== SOCKETIO EVENTS ====================

@socketio.on('connect')
def handle_connect():
    """Client connected"""
    emit('connected', {'message': 'Connected to server'})

@socketio.on('disconnect')
def handle_disconnect():
    """Client disconnected"""
    pass

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500

# ==================== RUN ====================

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
