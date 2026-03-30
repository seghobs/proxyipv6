#!/usr/bin/env python3
"""
IPv6 Proxy Manager - WebSocket Modülü
"""

import json
import threading
import time
from datetime import datetime
from flask_socketio import SocketIO, emit, disconnect

from models.database import get_db


class WebSocketModule:
    """WebSocket yönetim modülü"""
    
    def __init__(self, app=None):
        self.db = get_db()
        self.socketio = None
        self._clients = set()
        self._running = False
        self._broadcast_thread = None
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Flask uygulamasına WebSocket'i bağlar"""
        self.socketio = SocketIO(
            app,
            cors_allowed_origins="*",
            async_mode='threading',
            ping_interval=25,
            ping_timeout=60
        )
        
        self._register_events()
        self._start_broadcast()
        
        return self.socketio
    
    def _register_events(self):
        """WebSocket olaylarını kaydeder"""
        
        @self.socketio.on('connect')
        def handle_connect():
            from flask import request
            self._clients.add(request.sid)
            
            emit('connected', {
                'status': 'ok',
                'timestamp': datetime.now().isoformat(),
                'clients': len(self._clients)
            })
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            from flask import request
            self._clients.discard(request.sid)
        
        @self.socketio.on('subscribe')
        def handle_subscribe(data):
            """Veri akışına abone olur"""
            channels = data.get('channels', [])
            
            from flask import request
            for channel in channels:
                self._subscribe(request.sid, channel)
            
            emit('subscribed', {'channels': channels})
        
        @self.socketio.on('unsubscribe')
        def handle_unsubscribe(data):
            """Veri akışından aboneliği kaldırır"""
            channels = data.get('channels', [])
            
            from flask import request
            for channel in channels:
                self._unsubscribe(request.sid, channel)
            
            emit('unsubscribed', {'channels': channels})
        
        @self.socketio.on('ping')
        def handle_ping():
            emit('pong', {'timestamp': datetime.now().isoformat()})
        
        @self.socketio.on('get_stats')
        def handle_get_stats():
            stats = self._get_current_stats()
            emit('stats_update', stats)
        
        @self.socketio.on('api_request')
        def handle_api_request(data):
            """WebSocket üzerinden API istekleri"""
            from flask import request
            
            api_type = data.get('type')
            api_data = data.get('data', {})
            
            result = self._handle_api(api_type, api_data, request.sid)
            emit('api_response', result)
    
    def _start_broadcast(self):
        """Periyodik yayın başlatır"""
        self._running = True
        
        def broadcast_loop():
            while self._running:
                try:
                    if self._clients:
                        stats = self._get_current_stats()
                        self.socketio.emit('stats_update', stats)
                except Exception as e:
                    print(f"Broadcast error: {e}")
                
                time.sleep(5)
        
        self._broadcast_thread = threading.Thread(target=broadcast_loop, daemon=True)
        self._broadcast_thread.start()
    
    def _stop_broadcast(self):
        """Periyodik yayını durdurur"""
        self._running = False
        if self._broadcast_thread:
            self._broadcast_thread.join(timeout=5)
    
    def _get_current_stats(self):
        """Güncel istatistikleri döndürür"""
        proxies = self.db.fetch_all("SELECT * FROM proxies")
        
        total = len(proxies)
        active = len([p for p in proxies if p['status'] == 'active'])
        stopped = total - active
        healthy = len([p for p in proxies if p['health_status'] == 'healthy'])
        
        traffic = self.db.fetch_one("""
            SELECT SUM(bytes_in) as sent,
                   SUM(bytes_out) as received,
                   SUM(requests) as requests
            FROM stats
        """) or {'sent': 0, 'received': 0, 'requests': 0}
        
        return {
            'proxies': {
                'total': total,
                'active': active,
                'stopped': stopped,
                'healthy': healthy
            },
            'traffic': {
                'sent': traffic['sent'] or 0,
                'received': traffic['received'] or 0,
                'requests': traffic['requests'] or 0
            },
            'clients': len(self._clients),
            'timestamp': datetime.now().isoformat()
        }
    
    def _handle_api(self, api_type, data, sid):
        """API isteklerini işler"""
        result = {'status': 'error', 'message': 'Bilinmeyen API'}
        
        if api_type == 'get_proxies':
            proxies = self.db.fetch_all("SELECT * FROM proxies ORDER BY created_at DESC")
            result = {'status': 'ok', 'data': [dict(p) for p in proxies]}
        
        elif api_type == 'get_blacklist':
            items = self.db.fetch_all("SELECT * FROM blacklist ORDER BY added_at DESC")
            result = {'status': 'ok', 'data': [dict(i) for i in items]}
        
        elif api_type == 'get_backups':
            backups = self.db.fetch_all("SELECT * FROM backups ORDER BY created_at DESC")
            result = {'status': 'ok', 'data': [dict(b) for b in backups]}
        
        elif api_type == 'get_stats':
            result = {'status': 'ok', 'data': self._get_current_stats()}
        
        elif api_type == 'get_logs':
            limit = data.get('limit', 50)
            logs = self.db.fetch_all("SELECT * FROM logs ORDER BY created_at DESC LIMIT ?", (limit,))
            result = {'status': 'ok', 'data': [dict(l) for l in logs]}
        
        return result
    
    def emit_to_all(self, event, data):
        """Tüm istemcilere yayın yapar"""
        if self.socketio:
            self.socketio.emit(event, data)
    
    def emit_to_client(self, sid, event, data):
        """Belirli bir istemciye gönderir"""
        if self.socketio:
            self.socketio.emit(event, data, room=sid)
    
    def _subscribe(self, sid, channel):
        """Kanal aboneliği"""
        pass
    
    def _unsubscribe(self, sid, channel):
        """Kanal abonelik iptali"""
        pass
    
    def broadcast_notification(self, message, level='info'):
        """Bildirim yayınlar"""
        self.emit_to_all('notification', {
            'message': message,
            'level': level,
            'timestamp': datetime.now().isoformat()
        })
    
    def broadcast_proxy_update(self, proxy_id, action):
        """Proxy güncellemesi yayınlar"""
        self.emit_to_all('proxy_update', {
            'proxy_id': proxy_id,
            'action': action,
            'timestamp': datetime.now().isoformat()
        })
    
    def get_client_count(self):
        """Bağlı istemci sayısını döndürür"""
        return len(self._clients)
