#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Kimlik Doğrulama Modülü
"""

import secrets
import hashlib
from datetime import datetime, timedelta
from functools import wraps
from flask import Blueprint, request, jsonify, session, redirect, url_for, render_template
from werkzeug.security import generate_password_hash, check_password_hash

from models.database import get_db


class AuthModule:
    """Kimlik doğrulama modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('auth', __name__, url_prefix='/auth')
        self.db = get_db()
        self._register_routes()
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Flask uygulamasına modülü bağlar"""
        app.register_blueprint(self.bp)
        
        @app.before_request
        def check_auth():
            """Her istek öncesi kimlik kontrolü"""
            exempt_routes = ['auth.login', 'auth.register', 'auth.logout', 'static', 'index']
            exempt_paths = ['/api/events']
            
            if not request.endpoint:
                return None
            
            if request.endpoint in exempt_routes:
                return None
            
            if request.path in exempt_paths:
                return None
            
            if 'user_id' not in session:
                # API isteği mi kontrol et
                is_api = (
                    request.path.startswith('/api/') or
                    request.is_json or
                    request.accept_mimetypes.best == 'application/json'
                )
                
                if is_api:
                    return jsonify({'error': 'Oturum açmanız gerekiyor'}), 401
                return redirect(url_for('auth.login'))
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/login', methods=['GET', 'POST'])
        def login():
            if request.method == 'GET':
                return render_template('login.html')
            
            data = request.get_json() if request.is_json else request.form
            username = data.get('username', '').strip()
            password = data.get('password', '')
            
            if not username or not password:
                return jsonify({'error': 'Kullanıcı adı ve şifre gerekli'}), 400
            
            user = self.db.fetch_one(
                "SELECT * FROM users WHERE username = ? AND is_active = 1",
                (username,)
            )
            
            if not user or not check_password_hash(user['password_hash'], password):
                self.db.log('WARNING', 'auth', f'Başarısız giriş denemesi: {username}',
                          ip_address=request.remote_addr)
                return jsonify({'error': 'Geçersiz kullanıcı adı veya şifre'}), 401
            
            session.permanent = True
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['csrf_token'] = secrets.token_hex(32)
            
            self.db.update('users', {'last_login': datetime.now().isoformat()},
                         'id = ?', (user['id'],))
            
            self.db.log('INFO', 'auth', f'Kullanıcı giriş yaptı: {username}',
                       ip_address=request.remote_addr, user_id=user['id'])
            
            return jsonify({
                'success': True,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'role': user['role']
                },
                'csrf_token': session['csrf_token']
            })
        
        @self.bp.route('/register', methods=['POST'])
        def register():
            data = request.get_json() if request.is_json else request.form
            username = data.get('username', '').strip()
            password = data.get('password', '')
            email = data.get('email', '').strip()
            
            if not username or not password:
                return jsonify({'error': 'Kullanıcı adı ve şifre gerekli'}), 400
            
            if len(password) < 6:
                return jsonify({'error': 'Şifre en az 6 karakter olmalı'}), 400
            
            existing = self.db.fetch_one(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            )
            
            if existing:
                return jsonify({'error': 'Bu kullanıcı adı zaten kullanılıyor'}), 400
            
            self.db.insert('users', {
                'username': username,
                'password_hash': generate_password_hash(password),
                'email': email,
                'role': 'user',
                'is_active': 1,
                'created_at': datetime.now().isoformat()
            })
            
            self.db.log('INFO', 'auth', f'Yeni kullanıcı kaydoldu: {username}',
                       ip_address=request.remote_addr)
            
            return jsonify({'success': True, 'message': 'Kayıt başarılı'})
        
        @self.bp.route('/logout', methods=['POST'])
        def logout():
            username = session.get('username', 'Bilinmeyen')
            user_id = session.get('user_id')
            
            self.db.log('INFO', 'auth', f'Kullanıcı çıkış yaptı: {username}',
                       ip_address=request.remote_addr, user_id=user_id)
            
            session.clear()
            return jsonify({'success': True, 'message': 'Çıkış yapıldı'})
        
        @self.bp.route('/profile', methods=['GET'])
        def profile():
            if 'user_id' not in session:
                return jsonify({'error': 'Oturum açmanız gerekiyor'}), 401
            
            user = self.db.fetch_one(
                "SELECT id, username, email, role, created_at, last_login FROM users WHERE id = ?",
                (session['user_id'],)
            )
            
            if not user:
                return jsonify({'error': 'Kullanıcı bulunamadı'}), 404
            
            return jsonify({
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'role': user['role'],
                'created_at': user['created_at'],
                'last_login': user['last_login']
            })
        
        @self.bp.route('/change-password', methods=['POST'])
        def change_password():
            if 'user_id' not in session:
                return jsonify({'error': 'Oturum açmanız gerekiyor'}), 401
            
            data = request.get_json()
            current_password = data.get('current_password', '')
            new_password = data.get('new_password', '')
            
            if not current_password or not new_password:
                return jsonify({'error': 'Mevcut ve yeni şifre gerekli'}), 400
            
            if len(new_password) < 6:
                return jsonify({'error': 'Yeni şifre en az 6 karakter olmalı'}), 400
            
            user = self.db.fetch_one(
                "SELECT password_hash FROM users WHERE id = ?",
                (session['user_id'],)
            )
            
            if not check_password_hash(user['password_hash'], current_password):
                return jsonify({'error': 'Mevcut şifre yanlış'}), 401
            
            self.db.update('users', {
                'password_hash': generate_password_hash(new_password)
            }, 'id = ?', (session['user_id'],))
            
            self.db.log('INFO', 'auth', 'Şifre değiştirildi',
                       ip_address=request.remote_addr, user_id=session['user_id'])
            
            return jsonify({'success': True, 'message': 'Şifre değiştirildi'})
        
        @self.bp.route('/users', methods=['GET'])
        def list_users():
            """Kullanıcı listesi (sadece admin)"""
            if session.get('role') != 'admin':
                return jsonify({'error': 'Yetkiniz yok'}), 403
            
            users = self.db.fetch_all(
                "SELECT id, username, email, role, is_active, created_at, last_login FROM users"
            )
            
            return jsonify([dict(u) for u in users])
        
        @self.bp.route('/token', methods=['GET'])
        def get_token():
            """CSRF token döndürür"""
            if 'csrf_token' not in session:
                session['csrf_token'] = secrets.token_hex(32)
            return jsonify({'csrf_token': session['csrf_token']})
    
    def create_default_admin(self):
        """Varsayılan admin kullanıcısı oluşturur"""
        admin = self.db.fetch_one(
            "SELECT id FROM users WHERE username = 'admin'"
        )
        
        if not admin:
            self.db.insert('users', {
                'username': 'admin',
                'password_hash': generate_password_hash('admin123'),
                'email': 'admin@localhost',
                'role': 'admin',
                'is_active': 1,
                'created_at': datetime.now().isoformat()
            })
            print("Varsayılan admin kullanıcısı oluşturuldu: admin / admin123")
    
    def verify_csrf(self, token):
        """CSRF token doğrular"""
        return session.get('csrf_token') == token
