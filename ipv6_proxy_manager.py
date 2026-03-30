#!/usr/bin/env python3
"""
IPv6 Proxy Manager v3.1 - Flask Web Arayüzlü Proxy Yönetim Sistemi
SQLite DB + WebSocket API + CSRF Token
"""

import os
import sys
import subprocess
import random
import socket
import time
import re
import json
import uuid
import hashlib
import threading
import requests
import secrets
import werkzeug.security
from pathlib import Path
from datetime import datetime, timedelta
import signal
import sqlite3
from contextlib import contextmanager

try:
    import inquirer
    HAS_INQUIRER = True
except ImportError:
    HAS_INQUIRER = False

try:
    from flask import Flask, render_template, request, jsonify, session, make_response
    from flask_socketio import SocketIO, emit, disconnect
    from werkzeug.security import generate_password_hash, check_password_hash
    HAS_FLASK = True
except ImportError:
    HAS_FLASK = False

RED = '\033[91m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
CYAN = '\033[96m'
MAGENTA = '\033[95m'
RESET = '\033[0m'
BOLD = '\033[1m'

DISTRO = None
DB_FILE = "/etc/ipv6proxy/proxy_manager.db"
LOG_FILE = "/var/log/ipv6proxy/manager.log"
BACKUP_DIR = "/etc/ipv6proxy/backups"
BLACKLIST_FILE = "/etc/ipv6proxy/blacklist.txt"

DEMO_MODE = False

def create_dirs():
    os.makedirs("/etc/ipv6proxy", exist_ok=True)
    os.makedirs("/var/log/ipv6proxy", exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)

def init_db():
    """SQLite veritabanını başlatır"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS proxies (
        id TEXT PRIMARY KEY,
        ipv6 TEXT UNIQUE NOT NULL,
        port INTEGER NOT NULL,
        type TEXT NOT NULL,
        auth INTEGER DEFAULT 0,
        username TEXT,
        password TEXT,
        status TEXT DEFAULT 'active',
        created_at TEXT,
        subnet_index INTEGER DEFAULT 0
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS blacklist (
        ip TEXT PRIMARY KEY,
        added_at TEXT
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS backups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file TEXT NOT NULL,
        created_at TEXT
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS sessions (
        sid TEXT PRIMARY KEY,
        csrf_token TEXT NOT NULL,
        refresh_token TEXT,
        created_at TEXT,
        expires_at TEXT
    )''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS stats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proxy_id TEXT,
        requests INTEGER DEFAULT 0,
        bytes_in INTEGER DEFAULT 0,
        bytes_out INTEGER DEFAULT 0,
        last_updated TEXT
    )''')
    
    conn.commit()
    conn.close()

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def run_cmd(cmd, capture=True, check=False):
    try:
        if isinstance(cmd, str):
            if "|" in cmd or ">" in cmd or "<" in cmd:
                result = subprocess.run(cmd, shell=True, capture_output=capture, text=True, check=check)
                return result.stdout.strip(), result.stderr.strip(), result.returncode
            cmd = cmd.split()
        result = subprocess.run(cmd, capture_output=capture, text=True, check=check)
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.CalledProcessError as e:
        return "", str(e), e.returncode
    except FileNotFoundError:
        return "", "Command not found", 127

def get_distro():
    global DISTRO
    if DISTRO:
        return DISTRO
    
    if os.path.exists("/etc/os-release"):
        with open("/etc/os-release") as f:
            content = f.read()
            if "ubuntu" in content.lower() or "debian" in content.lower():
                DISTRO = "debian"
            elif "centos" in content.lower() or "rhel" in content.lower() or "fedora" in content.lower():
                DISTRO = "centos"
            elif "arch" in content.lower():
                DISTRO = "arch"
            else:
                DISTRO = "unknown"
    else:
        DISTRO = "unknown"
    return DISTRO

def is_port_in_use(port):
    try:
        with open("/proc/net/tcp6", "r") as f:
            lines = f.readlines()
            for line in lines[1:]:
                parts = line.split()
                if len(parts) > 1:
                    local_addr = parts[1]
                    if ":" in local_addr:
                        port_hex = local_addr.split(":")[1]
                        port_num = int(port_hex, 16)
                        if port_num == port:
                            return True
    except:
        pass
    return False

def generate_ipv6_addresses(base_ipv6, count, sequential=True):
    addresses = []
    for i in range(count):
        if sequential:
            suffix = f"{i:04x}"
        else:
            suffix = f"{random.randint(0, 0xFFFF):04x}"
        
        parts = base_ipv6.split(":")
        if len(parts) >= 4:
            parts[-1] = suffix
            new_addr = ":".join(parts)
        else:
            new_addr = f"{base_ipv6}::{suffix}"
        addresses.append(new_addr)
    return addresses

def generate_creds(username="", password=""):
    if not username:
        username = f"user{random.randint(1000, 9999)}"
    if not password:
        password = hashlib.md5(str(random.randint(10000, 99999)).encode()).hexdigest()[:8]
    return username, password

def detect_ipv6():
    if DEMO_MODE:
        return {
            "has_ipv6": True,
            "addresses": [{"address": "2001:db8:abcd:0001::1", "prefix": "64"}],
            "prefix_length": "64",
            "interface": "eth0",
            "subnets": ["2001:db8:abcd:1", "2001:db8:abcd:2", "2001:db8:abcd:3"]
        }
    
    ipv6_info = {"has_ipv6": False, "addresses": [], "prefix_length": None, "interface": None, "subnets": []}
    output, _, _ = run_cmd("ip -6 addr show")
    
    for line in output.split('\n'):
        if "inet6" in line and "Scope:Global" in line:
            parts = line.split()
            if "inet6" in parts:
                idx = parts.index("inet6")
                if idx + 1 < len(parts):
                    addr = parts[idx + 1]
                    if "/" in addr and not addr.startswith("fe80"):
                        ipv6_info["has_ipv6"] = True
                        prefix_len = addr.split("/")[1]
                        addr_part = addr.split("/")[0]
                        
                        for l in output.split('\n'):
                            if "inet6" in l and addr_part in l:
                                try:
                                    ipv6_info["interface"] = l.split(":")[1].split()[0]
                                except:
                                    ipv6_info["interface"] = "eth0"
                        
                        ipv6_info["addresses"].append({"address": addr_part, "prefix": prefix_len})
                        ipv6_info["prefix_length"] = prefix_len
                        ipv6_info["subnets"].append(f"{addr_part.split(':')[:4]}:{addr_part.split(':')[4]}")
    
    return ipv6_info

def add_ipv6_address(ipv6_addr, interface="eth0"):
    output, _, code = run_cmd(f"ip -6 addr add {ipv6_addr}/128 dev {interface}", check=False)
    return code == 0

def remove_ipv6_address(ipv6_addr, interface="eth0"):
    output, _, code = run_cmd(f"ip -6 addr del {ipv6_addr}/128 dev {interface}", check=False)
    return code == 0

def proxy_exists(ipv6, port):
    """Proxy daha önce oluşturulmuş mu kontrol eder"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM proxies WHERE ipv6 = ? OR port = ?", (ipv6, port))
        return cursor.fetchone()[0] > 0

def load_proxies():
    if DEMO_MODE:
        return [
            {"id": "demo001", "ipv6": "2001:db8:abcd:0001::1", "port": 3128, "type": "http", "auth": 0, "username": "", "password": "", "status": "active"},
            {"id": "demo002", "ipv6": "2001:db8:abcd:0001::2", "port": 3129, "type": "http", "auth": 1, "username": "user1234", "password": "abc12345", "status": "active"},
            {"id": "demo003", "ipv6": "2001:db8:abcd:0001::3", "port": 1080, "type": "socks5", "auth": 0, "username": "", "password": "", "status": "active"}
        ]
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM proxies ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

def load_blacklist():
    if DEMO_MODE:
        return ["192.168.1.100", "10.0.0.50"]
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT ip FROM blacklist")
        return [row[0] for row in cursor.fetchall()]

def save_blacklist_to_db(ip):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO blacklist (ip, added_at) VALUES (?, ?)", 
                      (ip, datetime.now().isoformat()))
        conn.commit()

def remove_blacklist_from_db(ip):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM blacklist WHERE ip = ?", (ip,))
        conn.commit()

def create_3proxy_config(proxies, port_start=3128, auth=False, username="", password=""):
    config_content = """#!/usr/bin/3proxy
daemon
log /var/log/3proxy/3proxy.log D
rotate 10
"""
    
    if auth and username and password:
        config_content += f"allow {username} * {username}\n"
        run_cmd(f"htpasswd -bc /etc/3proxy/3proxy.passwd {username} {password}", capture=False)
    
    for proxy in proxies:
        port = proxy['port']
        ipv6 = proxy['ipv6']
        config_content += f"proxy -6 -n -a -p{port} -i{ipv6} -e{ipv6}\n"
    
    os.makedirs("/etc/3proxy", exist_ok=True)
    with open("/etc/3proxy/3proxy.cfg", "w") as f:
        f.write(config_content)
    return True

def create_squid_config(proxies, port=3129):
    config = f"""http_port {port}

acl localhost src 127.0.0.1/32 ::1
acl all src 0.0.0.0/0 ::/0
http_access allow all
access_log /var/log/squid/access.log
cache_log /var/log/squid/cache.log
"""
    
    os.makedirs("/etc/squid", exist_ok=True)
    with open("/etc/squid/squid.conf", "w") as f:
        f.write(config)
    return True

def start_3proxy_service():
    run_cmd("mkdir -p /var/log/3proxy", capture=False)
    run_cmd("pkill 3proxy 2>/dev/null", capture=False)
    time.sleep(1)
    run_cmd("3proxy /etc/3proxy/3proxy.cfg", capture=False)
    return True

def stop_3proxy_service():
    run_cmd("pkill 3proxy 2>/dev/null", capture=False)
    return True

def start_squid_service():
    run_cmd("pkill squid 2>/dev/null", capture=False)
    time.sleep(1)
    run_cmd("squid -f /etc/squid/squid.conf", capture=False)
    return True

def stop_squid_service():
    run_cmd("pkill squid 2>/dev/null", capture=False)
    return True

def backup_config():
    create_dirs()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = f"{BACKUP_DIR}/backup_{timestamp}.tar.gz"
    
    files_to_backup = ["/etc/3proxy/3proxy.cfg", "/etc/squid/squid.conf"]
    existing_files = [f for f in files_to_backup if os.path.exists(f)]
    
    if existing_files:
        cmd = f"tar -czf {backup_file} " + " ".join(existing_files)
        run_cmd(cmd)
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO backups (file, created_at) VALUES (?, ?)", 
                          (backup_file, datetime.now().isoformat()))
            conn.commit()
        
        return backup_file
    return None

def list_backups():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT file, created_at FROM backups ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return [{"file": row[0], "created_at": row[1]} for row in rows]

def generate_proxies(ipv6_info, count, port_start=3128, proxy_type="http", 
                    auth=False, username="", password="", sequential=True, subnet_index=0):
    if not ipv6_info["has_ipv6"]:
        return {"error": "IPv6 bulunamadı!"}
    
    username, password = generate_creds(username, password)
    
    subnets = ipv6_info.get("subnets", [])
    if subnet_index > 0 and subnet_index < len(subnets):
        base_ipv6 = subnets[subnet_index]
    else:
        base_ipv6 = ipv6_info["addresses"][0]["address"]
    
    generated_ips = generate_ipv6_addresses(base_ipv6, count, sequential)
    proxies = []
    blacklist = load_blacklist()
    
    for i, ip in enumerate(generated_ips):
        if ip in blacklist:
            continue
        
        port = port_start + i
        while is_port_in_use(port):
            port += 1
        
        if proxy_exists(ip, port):
            continue
        
        if add_ipv6_address(ip):
            proxy_id = str(uuid.uuid4())[:8]
            proxy_data = {
                "id": proxy_id,
                "ipv6": ip,
                "port": port,
                "type": proxy_type,
                "auth": 1 if auth else 0,
                "username": username if auth else "",
                "password": password if auth else "",
                "status": "active",
                "created_at": datetime.now().isoformat(),
                "subnet_index": subnet_index
            }
            
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''INSERT INTO proxies (id, ipv6, port, type, auth, username, password, status, created_at, subnet_index)
                                  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                              (proxy_data["id"], proxy_data["ipv6"], proxy_data["port"], proxy_data["type"],
                               proxy_data["auth"], proxy_data["username"], proxy_data["password"], 
                               proxy_data["status"], proxy_data["created_at"], subnet_index))
                conn.commit()
            
            proxies.append(proxy_data)
    
    if proxies:
        if proxy_type in ["http", "socks5"]:
            create_3proxy_config(proxies, port_start, auth, username, password)
            start_3proxy_service()
        elif proxy_type == "squid":
            create_squid_config(proxies, port_start)
            start_squid_service()
    
    return proxies

def test_proxy_speed(proxy, test_url="https://google.com"):
    try:
        start = time.time()
        proxy_url = f"http://{proxy['ipv6']}:{proxy['port']}"
        if proxy.get("auth"):
            proxy_url = f"http://{proxy.get('username')}:{proxy.get('password')}@{proxy['ipv6']}:{proxy['port']}"
        
        session = requests.Session()
        session.proxies = {"http": proxy_url, "https": proxy_url}
        session.trust_env = False
        response = session.get(test_url, timeout=10)
        latency = (time.time() - start) * 1000
        speed = len(response.content) / (time.time() - start) / 1024
        return {"latency": latency, "speed": speed, "status": "ok"}
    except Exception as e:
        return {"latency": 0, "speed": 0, "status": "error", "error": str(e)}

def delete_proxy_by_id(proxy_id):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT ipv6 FROM proxies WHERE id = ?", (proxy_id,))
        row = cursor.fetchone()
        
        if row:
            remove_ipv6_address(row[0])
            cursor.execute("DELETE FROM proxies WHERE id = ?", (proxy_id,))
            conn.commit()
            return True
    return False

def cleanup_all():
    proxies = load_proxies()
    stop_3proxy_service()
    stop_squid_service()
    
    for p in proxies:
        remove_ipv6_address(p['ipv6'])
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM proxies")
        conn.commit()
    
    return True

def generate_csrf_token():
    return secrets.token_hex(32)

def generate_refresh_token():
    return secrets.token_hex(64)

class ProxyStats:
    def __init__(self):
        self.stats = {"requests": 0, "bytes_in": 0, "bytes_out": 0, "connections": 0, "errors": 0}
        self.lock = threading.Lock()
    
    def update(self, requests=0, bytes_in=0, bytes_out=0, connections=0, errors=0):
        with self.lock:
            self.stats["requests"] += requests
            self.stats["bytes_in"] += bytes_in
            self.stats["bytes_out"] += bytes_out
            self.stats["connections"] += connections
            self.stats["errors"] += errors
    
    def get_all(self):
        with self.lock:
            return self.stats.copy()

proxy_stats = ProxyStats()

app = Flask(__name__, template_folder='templates')
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

WS_CLENTS = set()

@socketio.on('connect')
def handle_connect():
    WS_CLENTS.add(request.sid)
    emit('connected', {'status': 'ok', 'csrf_token': generate_csrf_token()})

@socketio.on('disconnect')
def handle_disconnect():
    WS_CLENTS.discard(request.sid)

@socketio.on('api_request')
def handle_api_request(data):
    """Websocket üzerinden tüm API istekleri"""
    api_type = data.get('type')
    api_data = data.get('data', {})
    csrf_token = data.get('csrf_token')
    
    result = {"status": "error", "message": "Unknown API"}
    
    if api_type == 'get_proxies':
        proxies = load_proxies()
        result = {"status": "ok", "data": proxies}
    
    elif api_type == 'generate_proxies':
        ipv6_info = detect_ipv6()
        if not ipv6_info["has_ipv6"]:
            result = {"status": "error", "message": "IPv6 bulunamadı!"}
        else:
            new_proxies = generate_proxies(
                ipv6_info,
                api_data.get('count', 100),
                api_data.get('port_start', 3128),
                api_data.get('proxy_type', 'http'),
                api_data.get('auth', False),
                api_data.get('username', ''),
                api_data.get('password', ''),
                api_data.get('sequential', True),
                api_data.get('subnet_index', 0)
            )
            if isinstance(new_proxies, dict) and new_proxies.get('error'):
                result = {"status": "error", "message": new_proxies['error']}
            else:
                result = {"status": "ok", "data": new_proxies, "count": len(new_proxies)}
    
    elif api_type == 'delete_proxy':
        proxy_id = api_data.get('id')
        if delete_proxy_by_id(proxy_id):
            result = {"status": "ok", "message": "Proxy silindi"}
        else:
            result = {"status": "error", "message": "Proxy bulunamadı"}
    
    elif api_type == 'get_stats':
        proxies = load_proxies()
        stats = proxy_stats.get_all()
        ipv6 = detect_ipv6()
        result = {
            "status": "ok",
            "data": {
                "total_proxies": len(proxies),
                "active_proxies": len([p for p in proxies if p.get('status') == 'active']),
                "stopped_proxies": len([p for p in proxies if p.get('status') == 'stopped']),
                "requests": stats.get('requests', 0),
                "bytes_in": stats.get('bytes_in', 0),
                "connections": stats.get('connections', 0),
                "errors": stats.get('errors', 0),
                "ipv6_detected": ipv6.get('has_ipv6'),
                "ipv6_address": ipv6.get('addresses', [{}])[0].get('address', ''),
                "prefix": ipv6.get('prefix_length', ''),
                "interface": ipv6.get('interface', '')
            }
        }
    
    elif api_type == 'detect_ipv6':
        result = {"status": "ok", "data": detect_ipv6()}
    
    elif api_type == 'get_blacklist':
        result = {"status": "ok", "data": load_blacklist()}
    
    elif api_type == 'add_blacklist':
        ip = api_data.get('ip')
        if ip:
            save_blacklist_to_db(ip)
            result = {"status": "ok", "message": f"{ip} kara listeye eklendi"}
    
    elif api_type == 'remove_blacklist':
        ip = api_data.get('ip')
        if ip:
            remove_blacklist_from_db(ip)
            result = {"status": "ok", "message": f"{ip} kara listeden silindi"}
    
    elif api_type == 'create_backup':
        file = backup_config()
        result = {"status": "ok", "file": file}
    
    elif api_type == 'get_backups':
        result = {"status": "ok", "data": list_backups()}
    
    elif api_type == 'reload_services':
        start_3proxy_service()
        start_squid_service()
        result = {"status": "ok", "message": "Servisler yeniden başlatıldı"}
    
    elif api_type == 'cleanup':
        cleanup_all()
        result = {"status": "ok", "message": "Temizlik tamamlandı"}
    
    elif api_type == 'speed_test':
        proxies = load_proxies()
        results = []
        for p in proxies[:5]:
            if p.get('status') == 'active':
                result = test_proxy_speed(p)
                results.append(result)
                proxy_stats.update(requests=1, bytes_in=result.get('speed', 0) * 1024)
        result = {"status": "ok", "data": results}
    
    elif api_type == 'refresh_token':
        new_token = generate_refresh_token()
        result = {"status": "ok", "refresh_token": new_token}
    
    emit('api_response', result)

@app.route('/')
def index():
    csrf_token = generate_csrf_token()
    session['csrf_token'] = csrf_token
    return render_template('index.html', csrf_token=csrf_token)

@app.route('/api/check-duplicate', methods=['POST'])
def check_duplicate():
    """Duplicate proxy kontrolü"""
    data = request.json
    ipv6 = data.get('ipv6')
    port = data.get('port')
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM proxies WHERE ipv6 = ? OR port = ?", (ipv6, port))
        exists = cursor.fetchone()[0] > 0
    
    return jsonify({"exists": exists, "message": "Bu proxy zaten mevcut!" if exists else "Uygun"})

@app.route('/api/token', methods=['GET'])
def get_token():
    """CSRF token yenileme"""
    return jsonify({"csrf_token": generate_csrf_token()})

@app.route('/api/detect', methods=['GET'])
def api_detect():
    """IPv6 tespit"""
    return jsonify(detect_ipv6())

@app.route('/api/proxies', methods=['GET'])
def api_proxies():
    """Proxy listesi"""
    return jsonify(load_proxies())

@app.route('/api/stats', methods=['GET'])
def api_stats():
    """İstatistikler"""
    proxies = load_proxies()
    stats = proxy_stats.get_all()
    ipv6 = detect_ipv6()
    return jsonify({
        "total_proxies": len(proxies),
        "active_proxies": len([p for p in proxies if p.get('status') == 'active']),
        "stopped_proxies": len([p for p in proxies if p.get('status') == 'stopped']),
        "requests": stats.get('requests', 0),
        "bytes_in": stats.get('bytes_in', 0),
        "ipv6_detected": ipv6.get('has_ipv6'),
        "ipv6_address": ipv6.get('addresses', [{}])[0].get('address', ''),
        "prefix": ipv6.get('prefix_length', ''),
    })

@app.route('/api/blacklist', methods=['GET'])
def api_blacklist():
    """Kara liste"""
    return jsonify(load_blacklist())

def stats_broadcast():
    while True:
        proxies = load_proxies()
        stats = proxy_stats.get_all()
        data = {
            "total_proxies": len(proxies),
            "active_proxies": len([p for p in proxies if p.get('status') == 'active']),
            "stopped_proxies": len([p for p in proxies if p.get('status') == 'stopped']),
            "requests": stats.get('requests', 0),
            "bytes_in": stats.get('bytes_in', 0),
            "connections": stats.get('connections', 0)
        }
        socketio.emit('stats_update', data)
        time.sleep(5)

def run_flask(port=5000):
    create_dirs()
    init_db()
    threading.Thread(target=stats_broadcast, daemon=True).start()
    socketio.run(app, host='0.0.0.0', port=port, debug=False)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--demo", action="store_true", help="Demo modu")
    args = parser.parse_args()
    
    if args.install:
        print("Kurulum yapılıyor...")
        run_cmd("pip3 install flask flask-socketio requests", capture=False)
        sys.exit(0)
    
    if args.demo:
        DEMO_MODE = True
        print(f"{GREEN}[DEMO MODU] Windows test için başlatılıyor...{RESET}")
        print(f"{GREEN}Flask sunucusu: http://0.0.0.0:{args.port}{RESET}")
        run_flask(args.port)
        sys.exit(0)
    
    try:
        is_root = os.geteuid() == 0
    except:
        is_root = True
    
    if not is_root and not DEMO_MODE:
        print(f"{RED}Hata: Root yetkisi gereklidir!{RESET}")
        sys.exit(1)
    
    print_banner = lambda: print(f"""{GREEN}
╔═══════════════════════════════════════════════════════════╗
║       IPv6 PROXY MANAGER v3.1 - DB Supported              ║
║       SQLite DB + WebSocket API + CSRF Token              ║
╚═══════════════════════════════════════════════════════════╝{RESET}""")
    
    print_banner()
    print(f"{GREEN}Flask sunucusu başlatılıyor: http://0.0.0.0:{args.port}{RESET}")
    run_flask(args.port)