#!/usr/bin/env python3
"""
IPv6 Proxy Manager v4.0 - Modüler Yapı
Flask Web Arayüzlü Proxy Yönetim Sistemi
"""

import os
import sys
import json
import argparse
from flask import Flask, render_template, redirect, url_for, session

from config import Config, get_config
from models.database import get_db

# Modüller
from modules.auth import AuthModule
from modules.proxy import ProxyModule
from modules.blacklist import BlacklistModule
from modules.backup import BackupModule
from modules.ipv6 import IPv6Module
from modules.speedtest import SpeedTestModule
from modules.health import HealthModule
from modules.logger import LoggerModule
from modules.reports import ReportsModule
from modules.dashboard import DashboardModule
from modules.websocket import WebSocketModule
from modules.rate_limit import RateLimiter


class ProxyManagerApp:
    """Ana uygulama sınıfı"""
    
    def __init__(self, config=None):
        self.config = config or get_config()
        self.app = None
        self.db = None
        self.modules = {}
    
    def create_app(self):
        """Flask uygulamasını oluşturur"""
        self.app = Flask(
            __name__,
            template_folder='templates',
            static_folder='static'
        )
        
        # Konfigürasyon
        self.app.config.from_object(self.config)
        
        # Veritabanı
        self.db = get_db(self.config.DB_FILE)
        
        # Modülleri başlat
        self._init_modules()
        
        # Ana rotalar
        self._register_routes()
        
        return self.app
    
    def _init_modules(self):
        """Tüm modülleri başlatır"""
        # Rate Limiter (auth'dan sonra)
        self.modules['rate_limiter'] = RateLimiter(self.app)
        
        # WebSocket
        self.modules['websocket'] = WebSocketModule(self.app)
        
        # Auth
        self.modules['auth'] = AuthModule(self.app)
        self.modules['auth'].create_default_admin()
        
        # API Modülleri
        self.modules['proxy'] = ProxyModule(self.app)
        self.modules['blacklist'] = BlacklistModule(self.app)
        self.modules['backup'] = BackupModule(self.app)
        self.modules['ipv6'] = IPv6Module(self.app, demo_mode=self.config.DEMO_MODE)
        self.modules['speedtest'] = SpeedTestModule(self.app)
        self.modules['health'] = HealthModule(self.app)
        self.modules['logger'] = LoggerModule(self.app)
        self.modules['reports'] = ReportsModule(self.app)
        self.modules['dashboard'] = DashboardModule(self.app)
    
    def _register_routes(self):
        """Ana rotaları kaydeder"""
        
        @self.app.route('/')
        def index():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('index.html')
        
        @self.app.route('/dashboard')
        def dashboard():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('dashboard.html')
        
        @self.app.route('/proxies')
        def proxies():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('proxies.html')
        
        @self.app.route('/blacklist')
        def blacklist_page():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('blacklist.html')
        
        @self.app.route('/api/events')
        def api_events():
            """Bilinmeyen istek - boş yanıt"""
            from flask import Response
            return Response('', status=204)
        
        @self.app.route('/backup')
        def backup_page():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('backup.html')
        
        @self.app.route('/health')
        def health_page():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('health.html')
        
        @self.app.route('/logs')
        def logs_page():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('logs.html')
        
        @self.app.route('/reports')
        def reports_page():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('reports.html')
        
        @self.app.route('/settings')
        def settings_page():
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            return render_template('settings.html')
        
        @self.app.errorhandler(404)
        def not_found(e):
            return render_template('404.html'), 404
        
        @self.app.errorhandler(500)
        def server_error(e):
            return render_template('500.html'), 500
    
    def run(self, host=None, port=None, debug=None):
        """Uygulamayı çalıştırır"""
        host = host or self.config.HOST
        port = port or self.config.PORT
        debug = debug if debug is not None else self.config.DEBUG
        
        websocket = self.modules.get('websocket')
        
        if websocket and websocket.socketio:
            websocket.socketio.run(
                self.app,
                host=host,
                port=port,
                debug=debug,
                allow_unsafe_werkzeug=True
            )
        else:
            self.app.run(
                host=host,
                port=port,
                debug=debug
            )


def print_banner():
    """Başlık yazdırır"""
    GREEN = '\033[92m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'
    
    print(f"""{GREEN}{BOLD}
  +-----------------------------------------------------------+
  |     IPv6 PROXY MANAGER v4.0 - Moduler Yapi                |
  |     Flask + WebSocket + SQLite + Moduler Architecture      |
  +-----------------------------------------------------------+{RESET}
{CYAN}
  Moduller:
    [+] Auth (Kimlik Dogrulama)
    [+] Proxy Yonetimi
    [+] Kara Liste
    [+] Yedekleme
    [+] IPv6 Tespit
    [+] Hiz Testi
    [+] Saglik Kontrolu
    [+] Loglama
    [+] Raporlama
    [+] Dashboard
    [+] WebSocket{RESET}
""")


def main():
    """Ana fonksiyon"""
    parser = argparse.ArgumentParser(description='IPv6 Proxy Manager v4.0')
    parser.add_argument('--port', type=int, default=5000, help='Sunucu portu')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Sunucu adresi')
    parser.add_argument('--demo', action='store_true', help='Demo modu')
    parser.add_argument('--debug', action='store_true', help='Debug modu')
    parser.add_argument('--install', action='store_true', help='Bağımlılıkları kur')
    
    args = parser.parse_args()
    
    if args.install:
        print("Bağımlılıklar kuruluyor...")
        os.system('pip3 install flask flask-socketio requests werkzeug')
        print("Kurulum tamamlandı!")
        sys.exit(0)
    
    print_banner()
    
    # Konfigürasyon
    if args.demo:
        os.environ['FLASK_ENV'] = 'demo'
        Config.DEMO_MODE = True
        Config.DB_FILE = ':memory:'
        print("Demo modu etkin!")
    
    if args.debug:
        os.environ['FLASK_ENV'] = 'development'
        Config.DEBUG = True
    
    # Uygulamayı oluştur ve çalıştır
    manager = ProxyManagerApp()
    app = manager.create_app()
    
    print(f"\nSunucu başlatılıyor: http://{args.host}:{args.port}")
    print("Durdurmak için Ctrl+C basın\n")
    
    try:
        manager.run(host=args.host, port=args.port, debug=args.debug)
    except KeyboardInterrupt:
        print("\nSunucu durduruluyor...")
        sys.exit(0)


if __name__ == '__main__':
    main()
