#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Konfigürasyon Modülü
"""

import os
import sys
import platform
import secrets
from datetime import timedelta

# Proje kök dizini
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Platform tespiti
IS_WINDOWS = platform.system() == 'Windows'


def _get_data_dir():
    """Platform'a göre veri dizinini belirler"""
    if IS_WINDOWS:
        return os.path.join(BASE_DIR, 'data')
    else:
        return '/etc/ipv6proxy'


def _get_log_dir():
    """Platform'a göre log dizinini belirler"""
    if IS_WINDOWS:
        return os.path.join(BASE_DIR, 'logs')
    else:
        return '/var/log/ipv6proxy'


DATA_DIR = _get_data_dir()
LOG_DIR = _get_log_dir()


class Config:
    """Ana konfigürasyon sınıfı"""
    
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', secrets.token_hex(32))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    
    # Veritabanı
    DB_FILE = os.environ.get('DB_FILE', os.path.join(DATA_DIR, 'proxy_manager.db'))
    
    # Log
    LOG_FILE = os.environ.get('LOG_FILE', os.path.join(LOG_DIR, 'manager.log'))
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    
    # Dizinler
    BACKUP_DIR = os.environ.get('BACKUP_DIR', os.path.join(DATA_DIR, 'backups'))
    CONFIG_DIR = os.environ.get('CONFIG_DIR', DATA_DIR)
    
    # Kara liste
    BLACKLIST_FILE = os.environ.get('BLACKLIST_FILE', os.path.join(DATA_DIR, 'blacklist.txt'))
    
    # Demo modu
    DEMO_MODE = os.environ.get('DEMO_MODE', 'false').lower() == 'true'
    
    # Sunucu
    HOST = os.environ.get('HOST', '0.0.0.0')
    PORT = int(os.environ.get('PORT', 5000))
    
    # WebSocket
    WS_PING_INTERVAL = 25
    WS_PING_TIMEOUT = 60
    
    # Rate Limiting
    RATE_LIMIT_ENABLED = True
    RATE_LIMIT_REQUESTS = 100
    RATE_LIMIT_WINDOW = 60
    
    # Sağlık kontrolü
    HEALTH_CHECK_INTERVAL = 300
    HEALTH_CHECK_TIMEOUT = 10
    
    # Proxy varsayılanları
    DEFAULT_PROXY_COUNT = 100
    DEFAULT_PROXY_PORT = 3128
    DEFAULT_PROXY_TYPE = 'http'
    
    # Yedekleme
    BACKUP_RETENTION_DAYS = 30
    AUTO_BACKUP_ENABLED = False
    AUTO_BACKUP_INTERVAL = 86400


class DevelopmentConfig(Config):
    """Geliştirme ortamı konfigürasyonu"""
    DEBUG = True
    DEMO_MODE = True


class ProductionConfig(Config):
    """Üretim ortamı konfigürasyonu"""
    DEBUG = False


class DemoConfig(Config):
    """Demo modu konfigürasyonu"""
    DEBUG = True
    DEMO_MODE = True
    DB_FILE = ':memory:'


def get_config():
    """Ortam değişkenine göre konfigürasyon döndürür"""
    env = os.environ.get('FLASK_ENV', 'development')
    
    if env == 'production':
        return ProductionConfig()
    elif env == 'demo':
        return DemoConfig()
    else:
        return DevelopmentConfig()
