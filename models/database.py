#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Veritabanı Modülü
"""

import sqlite3
import os
import threading
from contextlib import contextmanager
from datetime import datetime
import json


class Database:
    """SQLite veritabanı yönetici sınıfı"""
    
    def __init__(self, db_file=':memory:'):
        self.db_file = db_file
        self._conn = None
        self._lock = threading.Lock()
        self._ensure_dir()
        self._init_connection()
        self._init_db()
    
    def _ensure_dir(self):
        """Veritabanı dizinini oluşturur"""
        if self.db_file != ':memory:':
            db_dir = os.path.dirname(self.db_file)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
    
    def _init_connection(self):
        """Bağlantıyı başlatır"""
        if self.db_file == ':memory:':
            # In-memory için tek bağlantı kullan
            self._conn = sqlite3.connect(':memory:', check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
        else:
            self._conn = None
    
    def _get_conn(self):
        """Bağlantı döndürür"""
        if self.db_file == ':memory:':
            return self._conn
        else:
            conn = sqlite3.connect(self.db_file)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            return conn
    
    def _init_db(self):
        """Veritabanı tablolarını oluşturur"""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        # Proxy tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS proxies (
            id TEXT PRIMARY KEY,
            ipv6 TEXT NOT NULL,
            port INTEGER NOT NULL,
            type TEXT NOT NULL DEFAULT 'http',
            auth INTEGER DEFAULT 0,
            username TEXT,
            password TEXT,
            status TEXT DEFAULT 'active',
            created_at TEXT,
            updated_at TEXT,
            subnet_index INTEGER DEFAULT 0,
            health_status TEXT DEFAULT 'unknown',
            last_health_check TEXT,
            bytes_sent INTEGER DEFAULT 0,
            bytes_received INTEGER DEFAULT 0,
            request_count INTEGER DEFAULT 0
        )''')
        
        # Kara liste tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS blacklist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip TEXT UNIQUE NOT NULL,
            reason TEXT,
            added_at TEXT,
            added_by TEXT
        )''')
        
        # Yedek tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS backups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            size INTEGER DEFAULT 0,
            created_at TEXT,
            description TEXT
        )''')
        
        # Kullanıcı tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT,
            role TEXT DEFAULT 'user',
            is_active INTEGER DEFAULT 1,
            created_at TEXT,
            last_login TEXT
        )''')
        
        # Session tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS sessions (
            sid TEXT PRIMARY KEY,
            user_id INTEGER,
            csrf_token TEXT NOT NULL,
            ip_address TEXT,
            user_agent TEXT,
            created_at TEXT,
            expires_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )''')
        
        # İstatistik tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proxy_id TEXT,
            timestamp TEXT,
            requests INTEGER DEFAULT 0,
            bytes_in INTEGER DEFAULT 0,
            bytes_out INTEGER DEFAULT 0,
            errors INTEGER DEFAULT 0,
            latency REAL DEFAULT 0,
            FOREIGN KEY (proxy_id) REFERENCES proxies(id)
        )''')
        
        # Log tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            level TEXT NOT NULL,
            module TEXT,
            message TEXT NOT NULL,
            details TEXT,
            ip_address TEXT,
            user_id INTEGER,
            created_at TEXT
        )''')
        
        # Sağlık kontrolü tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS health_checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proxy_id TEXT NOT NULL,
            status TEXT NOT NULL,
            latency REAL,
            error_message TEXT,
            checked_at TEXT,
            FOREIGN KEY (proxy_id) REFERENCES proxies(id)
        )''')
        
        # Zamanlanmış görevler tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS scheduled_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            task_type TEXT NOT NULL,
            schedule TEXT NOT NULL,
            params TEXT,
            is_active INTEGER DEFAULT 1,
            last_run TEXT,
            next_run TEXT,
            created_at TEXT
        )''')
        
        # API key tablosu
        cursor.execute('''CREATE TABLE IF NOT EXISTS api_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key_hash TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            user_id INTEGER,
            permissions TEXT DEFAULT 'read',
            is_active INTEGER DEFAULT 1,
            created_at TEXT,
            expires_at TEXT,
            last_used TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )''')
        
        conn.commit()
        
        # Dosya tabanlı DB ise bağlantıyı kapat
        if self.db_file != ':memory:':
            conn.close()
    
    @contextmanager
    def get_connection(self):
        """Bağlantı context manager"""
        if self.db_file == ':memory:':
            yield self._conn
        else:
            conn = sqlite3.connect(self.db_file)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            try:
                yield conn
            finally:
                conn.close()
    
    def execute(self, query, params=None):
        """Sorgu çalıştırır"""
        with self._lock:
            conn = self._get_conn()
            try:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                conn.commit()
                return cursor
            finally:
                if self.db_file != ':memory:':
                    conn.close()
    
    def fetch_one(self, query, params=None):
        """Tek satır getirir"""
        with self._lock:
            conn = self._get_conn()
            try:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return cursor.fetchone()
            finally:
                if self.db_file != ':memory:':
                    conn.close()
    
    def fetch_all(self, query, params=None):
        """Tüm satırları getirir"""
        with self._lock:
            conn = self._get_conn()
            try:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return cursor.fetchall()
            finally:
                if self.db_file != ':memory:':
                    conn.close()
    
    def insert(self, table, data):
        """Veri ekler"""
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['?' for _ in data])
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        return self.execute(query, list(data.values()))
    
    def update(self, table, data, where, where_params):
        """Veri günceller"""
        set_clause = ', '.join([f"{k} = ?" for k in data.keys()])
        query = f"UPDATE {table} SET {set_clause} WHERE {where}"
        params = list(data.values()) + list(where_params)
        return self.execute(query, params)
    
    def delete(self, table, where, params=None):
        """Veri siler"""
        query = f"DELETE FROM {table} WHERE {where}"
        return self.execute(query, params)
    
    def count(self, table, where=None, params=None):
        """Satır sayısını döndürür"""
        if where:
            query = f"SELECT COUNT(*) FROM {table} WHERE {where}"
        else:
            query = f"SELECT COUNT(*) FROM {table}"
        result = self.fetch_one(query, params)
        return result[0] if result else 0
    
    def log(self, level, module, message, details=None, ip_address=None, user_id=None):
        """Log kaydı ekler"""
        self.insert('logs', {
            'level': level,
            'module': module,
            'message': message,
            'details': json.dumps(details) if details else None,
            'ip_address': ip_address,
            'user_id': user_id,
            'created_at': datetime.now().isoformat()
        })


# Global veritabanı instance
_db_instance = None

def get_db(db_file=None):
    """Veritabanı instance döndürür"""
    global _db_instance
    if _db_instance is None or db_file:
        from config import Config
        _db_instance = Database(db_file or Config.DB_FILE)
    return _db_instance
