import os
import asyncio
import threading
from datetime import datetime
from telethon import TelegramClient
from telethon.errors import (
    PeerFloodError,
    UserPrivacyRestrictedError,
    FloodWaitError,
    SessionPasswordNeededError,
    PhoneNumberInvalidError,
    ChatAdminRequiredError,
    ChannelPrivateError
)
from telethon.tl.functions.channels import InviteToChannelRequest
from config import Config
from models import db, TelegramAccount, Operation

class TelegramService:
    """Manages Telegram client operations with async support"""
    
    def __init__(self):
        self.clients = {}  # Store active clients by phone
        self.active_operations = {}  # Track running operations
        
    def _get_session_path(self, api_id):
        """Get session file path"""
        return os.path.join(Config.SESSIONS_DIR, f'session_{api_id}')
    
    async def _async_send_code(self, api_id, api_hash, phone):
        """Send SMS code async"""
        client = TelegramClient(self._get_session_path(api_id), api_id, api_hash)
        await client.connect()
        
        if not await client.is_user_authorized():
            await client.send_code_request(phone)
        
        await client.disconnect()
        return True
    
    def send_code(self, api_id, api_hash, phone):
        """Send SMS code - sync wrapper"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self._async_send_code(api_id, api_hash, phone))
        finally:
            loop.close()
    
    async def _async_verify_code(self, api_id, api_hash, phone, code, password=None):
        """Verify SMS code and login"""
        client = TelegramClient(self._get_session_path(api_id), api_id, api_hash)
        await client.connect()
        
        try:
            if password:
                # 2FA login
                await client.sign_in(password=password)
            else:
                # Regular login
                await client.sign_in(phone, code)
            
            me = await client.get_me()
            
            # Store in database
            account = TelegramAccount.query.filter_by(phone=phone).first()
            if not account:
                account = TelegramAccount(
                    api_id=api_id,
                    api_hash=api_hash,
                    phone=phone,
                    session_name=f'session_{api_id}',
                    first_name=me.first_name,
                    username=me.username
                )
                db.session.add(account)
            else:
                account.first_name = me.first_name
                account.username = me.username
                account.last_used = datetime.utcnow()
            
            db.session.commit()
            
            # Keep client in memory
            self.clients[phone] = client
            
            return {
                'success': True,
                'user': {
                    'first_name': me.first_name,
                    'username': me.username,
                    'phone': phone
                }
            }
        
        except SessionPasswordNeededError:
            await client.disconnect()
            return {'success': False, 'requires_2fa': True}
        
        except PhoneNumberInvalidError:
            await client.disconnect()
            return {'success': False, 'error': 'Invalid phone number'}
        
        except Exception as e:
            await client.disconnect()
            return {'success': False, 'error': str(e)}
    
    def verify_code(self, api_id, api_hash, phone, code, password=None):
        """Verify code - sync wrapper"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(
                self._async_verify_code(api_id, api_hash, phone, code, password)
            )
        finally:
            loop.close()
    
    async def _async_get_groups(self, phone):
        """Get user's groups/channels"""
        client = self.clients.get(phone)
        if not client or not client.is_connected():
            return []
        
        try:
            dialogs = await client.get_dialogs()
            groups = []
            
            for dialog in dialogs:
                if dialog.is_group or dialog.is_channel:
                    groups.append({
                        'id': dialog.id,
                        'name': dialog.name,
                        'username': getattr(dialog.entity, 'username', None),
                        'is_channel': dialog.is_channel,
                        'member_count': getattr(dialog.entity, 'participants_count', 0)
                    })
            
            return groups
        except Exception as e:
            print(f"Error getting groups: {e}")
            return []
    
    def get_groups(self, phone):
        """Get groups - sync wrapper"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self._async_get_groups(phone))
        finally:
            loop.close()
    
    def start_transfer(self, operation_id, phone, source_link, target_link, wait_time, socketio):
        """Start member transfer in background thread"""
        thread = threading.Thread(
            target=self._run_transfer,
            args=(operation_id, phone, source_link, target_link, wait_time, socketio)
        )
        thread.daemon = True
        thread.start()
        self.active_operations[operation_id] = thread
    
    def _run_transfer(self, operation_id, phone, source_link, target_link, wait_time, socketio):
        """Run transfer operation in async loop"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                self._async_transfer(operation_id, phone, source_link, target_link, wait_time, socketio)
            )
        finally:
            loop.close()
    
    async def _async_transfer(self, operation_id, phone, source_link, target_link, wait_time, socketio):
        """Async member transfer logic"""
        client = self.clients.get(phone)
        if not client:
            socketio.emit('transfer_error', {'error': 'Client not found'})
            return
        
        operation = Operation.query.get(operation_id)
        if not operation:
            socketio.emit('transfer_error', {'error': 'Operation not found'})
            return
        
        try:
            # Get entities
            socketio.emit('transfer_log', {'message': 'Analyzing groups...'})
            source_entity = await client.get_entity(source_link)
            target_entity = await client.get_entity(target_link)
            
            # Get members
            socketio.emit('transfer_log', {'message': f'Fetching members from {source_link}...'})
            members = []
            
            async for user in client.iter_participants(source_entity):
                if not user.bot and not user.deleted:
                    members.append(user)
            
            operation.total_members = len(members)
            operation.status = 'running'
            operation.started_at = datetime.utcnow()
            db.session.commit()
            
            socketio.emit('transfer_update', {
                'total': len(members),
                'processed': 0,
                'successful': 0,
                'failed': 0
            })
            
            # Transfer members
            for idx, user in enumerate(members):
                try:
                    socketio.emit('transfer_log', {
                        'message': f'Processing: {user.first_name} ({user.id})'
                    })
                    
                    await client(InviteToChannelRequest(target_entity, [user]))
                    
                    operation.successful += 1
                    socketio.emit('transfer_log', {
                        'message': f'✓ Added: {user.first_name}',
                        'type': 'success'
                    })
                
                except PeerFloodError:
                    operation.status = 'failed'
                    operation.error_message = 'Spam detected - Too fast!'
                    db.session.commit()
                    socketio.emit('transfer_error', {'error': 'SPAM DETECTED! Operation stopped.'})
                    return
                
                except UserPrivacyRestrictedError:
                    operation.skipped += 1
                    socketio.emit('transfer_log', {
                        'message': f'⊘ Skipped: {user.first_name} (Privacy settings)',
                        'type': 'warning'
                    })
                
                except FloodWaitError as e:
                    socketio.emit('transfer_log', {
                        'message': f'⏳ Forced wait: {e.seconds}s',
                        'type': 'warning'
                    })
                    await asyncio.sleep(e.seconds)
                
                except Exception as e:
                    operation.failed += 1
                    socketio.emit('transfer_log', {
                        'message': f'✗ Error: {str(e)}',
                        'type': 'error'
                    })
                
                operation.processed = idx + 1
                db.session.commit()
                
                socketio.emit('transfer_update', {
                    'total': operation.total_members,
                    'processed': operation.processed,
                    'successful': operation.successful,
                    'failed': operation.failed,
                    'skipped': operation.skipped
                })
                
                await asyncio.sleep(wait_time)
            
            # Complete
            operation.status = 'completed'
            operation.completed_at = datetime.utcnow()
            db.session.commit()
            
            socketio.emit('transfer_complete', {
                'total': operation.total_members,
                'successful': operation.successful,
                'failed': operation.failed,
                'skipped': operation.skipped
            })
        
        except ChatAdminRequiredError:
            operation.status = 'failed'
            operation.error_message = 'Admin rights required or members list is hidden'
            db.session.commit()
            socketio.emit('transfer_error', {'error': 'Cannot access member list'})
        
        except ChannelPrivateError:
            operation.status = 'failed'
            operation.error_message = 'Channel/group is private'
            db.session.commit()
            socketio.emit('transfer_error', {'error': 'Private channel/group'})
        
        except Exception as e:
            operation.status = 'failed'
            operation.error_message = str(e)
            db.session.commit()
            socketio.emit('transfer_error', {'error': str(e)})

# Global instance
telegram_service = TelegramService()
