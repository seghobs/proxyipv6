#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Rate Limiting Modülü
"""

import time
from functools import wraps
from flask import request, jsonify, session

from config import Config


class RateLimiter:
    """API rate limiting modülü"""
    
    def __init__(self, app=None):
        self._requests = {}
        self._enabled = Config.RATE_LIMIT_ENABLED
        self._limit = Config.RATE_LIMIT_REQUESTS
        self._window = Config.RATE_LIMIT_WINDOW
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Flask uygulamasına rate limiter'ı bağlar"""
        app.before_request(self._check_rate_limit)
    
    def _get_client_key(self):
        """İstemci anahtarını döndürür"""
        if 'user_id' in session:
            return f"user_{session['user_id']}"
        return f"ip_{request.remote_addr}"
    
    def _is_admin(self):
        """Kullanıcının admin olup olmadığını kontrol eder"""
        return session.get('role') == 'admin'
    
    def _check_rate_limit(self):
        """Rate limit kontrolü"""
        if not self._enabled:
            return None
        
        # Admin kullanıcıları muaf
        if self._is_admin():
            return None
        
        # Statik dosyalar muaf
        if request.endpoint == 'static':
            return None
        
        # Auth endpoint'leri muaf
        if request.endpoint and request.endpoint.startswith('auth.'):
            return None
        
        # SSE endpoint'i muaf
        if request.path == '/api/events':
            return None
        
        client_key = self._get_client_key()
        current_time = time.time()
        
        if client_key not in self._requests:
            self._requests[client_key] = []
        
        # Pencere dışındaki istekleri temizle
        self._requests[client_key] = [
            t for t in self._requests[client_key]
            if current_time - t < self._window
        ]
        
        # Limit kontrolü
        if len(self._requests[client_key]) >= self._limit:
            return jsonify({
                'error': 'Rate limit aşıldı',
                'limit': self._limit,
                'window': self._window,
                'retry_after': int(self._window - (current_time - self._requests[client_key][0]))
            }), 429
        
        # İsteği kaydet
        self._requests[client_key].append(current_time)
        return None
    
    def limit(self, limit=None, window=None):
        """Özel limit decorator"""
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                if not self._enabled or self._is_admin():
                    return f(*args, **kwargs)
                
                client_key = self._get_client_key()
                current_time = time.time()
                actual_limit = limit or self._limit
                actual_window = window or self._window
                
                if client_key not in self._requests:
                    self._requests[client_key] = []
                
                self._requests[client_key] = [
                    t for t in self._requests[client_key]
                    if current_time - t < actual_window
                ]
                
                if len(self._requests[client_key]) >= actual_limit:
                    return jsonify({
                        'error': 'Rate limit aşıldı',
                        'limit': actual_limit,
                        'window': actual_window
                    }), 429
                
                self._requests[client_key].append(current_time)
                return f(*args, **kwargs)
            return wrapper
        return decorator
    
    def get_status(self, client_key=None):
        """Rate limit durumunu döndürür"""
        if not client_key:
            client_key = self._get_client_key()
        
        current_time = time.time()
        requests = self._requests.get(client_key, [])
        
        # Aktif istekleri filtrele
        active = [t for t in requests if current_time - t < self._window]
        
        return {
            'client': client_key,
            'requests': len(active),
            'limit': self._limit,
            'remaining': max(0, self._limit - len(active)),
            'window': self._window,
            'reset': int(current_time + self._window) if active else 0
        }
    
    def clear(self, client_key=None):
        """Rate limit verilerini temizler"""
        if client_key:
            self._requests.pop(client_key, None)
        else:
            self._requests.clear()
