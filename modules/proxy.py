#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Proxy Yönetim Modülü
"""

import os
import uuid
import hashlib
import random
import subprocess
from datetime import datetime
from flask import Blueprint, request, jsonify, session

from models.database import get_db


class ProxyModule:
    """Proxy yönetim modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('proxy', __name__, url_prefix='/api/proxy')
        self.db = get_db()
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/list', methods=['GET'])
        def list_proxies():
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 50, type=int)
            status = request.args.get('status')
            proxy_type = request.args.get('type')
            
            query = "SELECT * FROM proxies WHERE 1=1"
            params = []
            
            if status:
                query += " AND status = ?"
                params.append(status)
            
            if proxy_type:
                query += " AND type = ?"
                params.append(proxy_type)
            
            total = self.db.count('proxies', 
                                ' AND '.join([f"{k} = ?" for k in ([f"status = '{status}'"] if status else []) + ([f"type = '{proxy_type}'"] if proxy_type else [])]) or None,
                                params if params else None)
            
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([per_page, (page - 1) * per_page])
            
            proxies = self.db.fetch_all(query, params)
            
            return jsonify({
                'proxies': [dict(p) for p in proxies],
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page
            })
        
        @self.bp.route('/create', methods=['POST'])
        def create_proxies():
            data = request.get_json()
            
            count = data.get('count', 100)
            port_start = data.get('port_start', 3128)
            proxy_type = data.get('type', 'http')
            subnet_index = data.get('subnet_index', 0)
            auth = data.get('auth', False)
            username = data.get('username', '').strip() if auth else ''
            password = data.get('password', '').strip() if auth else ''
            
            if count > 10000:
                return jsonify({'error': 'Maksimum 10000 proxy oluşturulabilir'}), 400
            
            ipv6_module = self._get_ipv6_info()
            if not ipv6_module['has_ipv6']:
                return jsonify({'error': 'IPv6 bulunamadı'}), 400
            
            generated = self._generate_proxies(
                ipv6_module, count, port_start, proxy_type, subnet_index, auth, username, password
            )
            
            if generated:
                self.db.log('INFO', 'proxy', f'{len(generated)} proxy oluşturuldu',
                          details={'count': len(generated), 'type': proxy_type},
                          ip_address=request.remote_addr,
                          user_id=session.get('user_id'))
            
            return jsonify({
                'success': True,
                'count': len(generated),
                'proxies': generated
            })
        
        @self.bp.route('/<proxy_id>', methods=['GET'])
        def get_proxy(proxy_id):
            proxy = self.db.fetch_one(
                "SELECT * FROM proxies WHERE id = ?",
                (proxy_id,)
            )
            
            if not proxy:
                return jsonify({'error': 'Proxy bulunamadı'}), 404
            
            return jsonify(dict(proxy))
        
        @self.bp.route('/<proxy_id>', methods=['DELETE'])
        def delete_proxy(proxy_id):
            proxy = self.db.fetch_one(
                "SELECT ipv6 FROM proxies WHERE id = ?",
                (proxy_id,)
            )
            
            if not proxy:
                return jsonify({'error': 'Proxy bulunamadı'}), 404
            
            self._remove_ipv6(proxy['ipv6'])
            
            self.db.delete('proxies', 'id = ?', (proxy_id,))
            self.db.delete('stats', 'proxy_id = ?', (proxy_id,))
            self.db.delete('health_checks', 'proxy_id = ?', (proxy_id,))
            
            self.db.log('INFO', 'proxy', f'Proxy silindi: {proxy_id}',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'message': 'Proxy silindi'})
        
        @self.bp.route('/<proxy_id>/toggle', methods=['POST'])
        def toggle_proxy(proxy_id):
            proxy = self.db.fetch_one(
                "SELECT status FROM proxies WHERE id = ?",
                (proxy_id,)
            )
            
            if not proxy:
                return jsonify({'error': 'Proxy bulunamadı'}), 404
            
            new_status = 'stopped' if proxy['status'] == 'active' else 'active'
            
            self.db.update('proxies', {
                'status': new_status,
                'updated_at': datetime.now().isoformat()
            }, 'id = ?', (proxy_id,))
            
            return jsonify({'success': True, 'status': new_status})
        
        @self.bp.route('/bulk-delete', methods=['POST'])
        def bulk_delete():
            data = request.get_json()
            proxy_ids = data.get('ids', [])
            
            if not proxy_ids:
                return jsonify({'error': 'Proxy ID listesi gerekli'}), 400
            
            deleted = 0
            for proxy_id in proxy_ids:
                proxy = self.db.fetch_one(
                    "SELECT ipv6 FROM proxies WHERE id = ?",
                    (proxy_id,)
                )
                if proxy:
                    self._remove_ipv6(proxy['ipv6'])
                    self.db.delete('proxies', 'id = ?', (proxy_id,))
                    deleted += 1
            
            self.db.log('INFO', 'proxy', f'{deleted} proxy toplu silindi',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'deleted': deleted})
        
        @self.bp.route('/cleanup', methods=['POST'])
        def cleanup():
            proxies = self.db.fetch_all("SELECT ipv6 FROM proxies")
            
            for proxy in proxies:
                self._remove_ipv6(proxy['ipv6'])
            
            self.db.execute("DELETE FROM proxies")
            self.db.execute("DELETE FROM stats")
            self.db.execute("DELETE FROM health_checks")
            
            self._stop_services()
            
            self.db.log('INFO', 'proxy', 'Tüm proxyler temizlendi',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'message': 'Temizlik tamamlandı'})
        
        @self.bp.route('/stats/<proxy_id>', methods=['GET'])
        def proxy_stats(proxy_id):
            stats = self.db.fetch_all(
                "SELECT * FROM stats WHERE proxy_id = ? ORDER BY timestamp DESC LIMIT 100",
                (proxy_id,)
            )
            
            return jsonify([dict(s) for s in stats])
        
        @self.bp.route('/check-duplicate', methods=['POST'])
        def check_duplicate():
            data = request.get_json()
            ipv6 = data.get('ipv6')
            port = data.get('port')
            
            exists = self.db.count('proxies', 'ipv6 = ? OR port = ?', (ipv6, port))
            
            return jsonify({
                'exists': exists > 0,
                'message': 'Bu proxy zaten mevcut' if exists > 0 else 'Uygun'
            })
    
    def _get_ipv6_info(self):
        """IPv6 bilgilerini döndürür"""
        try:
            output = subprocess.check_output(
                ['ip', '-6', 'addr', 'show'],
                text=True, stderr=subprocess.DEVNULL
            )
            
            addresses = []
            for line in output.split('\n'):
                if 'inet6' in line and 'Scope:Global' in line:
                    parts = line.split()
                    if 'inet6' in parts:
                        idx = parts.index('inet6')
                        if idx + 1 < len(parts):
                            addr = parts[idx + 1]
                            if '/' in addr and not addr.startswith('fe80'):
                                addr_part, prefix = addr.split('/')
                                addresses.append({
                                    'address': addr_part,
                                    'prefix': prefix
                                })
            
            return {
                'has_ipv6': len(addresses) > 0,
                'addresses': addresses,
                'prefix_length': addresses[0]['prefix'] if addresses else None
            }
        except:
            return {'has_ipv6': False, 'addresses': []}
    
    def _generate_proxies(self, ipv6_info, count, port_start, proxy_type, subnet_index, auth, custom_username='', custom_password=''):
        """Proxy oluşturur"""
        proxies = []
        
        if not ipv6_info['addresses']:
            return proxies
        
        base_addr = ipv6_info['addresses'][0]['address']
        
        username, password = ('', '')
        if auth:
            gen_user, gen_pass = self._generate_creds()
            username = custom_username if custom_username else gen_user
            password = custom_password if custom_password else gen_pass
        
        blacklist = self._get_blacklist()
        
        for i in range(count):
            suffix = f"{i:04x}"
            parts = base_addr.split(':')
            if len(parts) >= 4:
                parts[-1] = suffix
                ipv6 = ':'.join(parts)
            else:
                ipv6 = f"{base_addr}::{suffix}"
            
            if ipv6 in blacklist:
                continue
            
            port = port_start + i
            proxy_id = str(uuid.uuid4())[:8]
            
            if self.db.count('proxies', 'ipv6 = ? OR port = ?', (ipv6, port)) > 0:
                continue
            
            if self._add_ipv6(ipv6):
                proxy_data = {
                    'id': proxy_id,
                    'ipv6': ipv6,
                    'port': port,
                    'type': proxy_type,
                    'auth': 1 if auth else 0,
                    'username': username if auth else None,
                    'password': password if auth else None,
                    'status': 'active',
                    'created_at': datetime.now().isoformat(),
                    'subnet_index': subnet_index
                }
                
                self.db.insert('proxies', proxy_data)
                proxies.append(proxy_data)
        
        if proxies:
            self._create_config(proxies, proxy_type, auth, username, password)
        
        return proxies
    
    def _generate_creds(self):
        """Rastgele kullanıcı adı ve şifre oluşturur"""
        username = f"user{random.randint(1000, 9999)}"
        password = hashlib.md5(str(random.randint(10000, 99999)).encode()).hexdigest()[:8]
        return username, password
    
    def _add_ipv6(self, ipv6):
        """IPv6 adresi ekler"""
        try:
            subprocess.run(
                ['ip', '-6', 'addr', 'add', f'{ipv6}/128', 'dev', 'eth0'],
                capture_output=True, check=False
            )
            return True
        except:
            return False
    
    def _remove_ipv6(self, ipv6):
        """IPv6 adresi kaldırır"""
        try:
            subprocess.run(
                ['ip', '-6', 'addr', 'del', f'{ipv6}/128', 'dev', 'eth0'],
                capture_output=True, check=False
            )
            return True
        except:
            return False
    
    def _get_blacklist(self):
        """Kara listeyi döndürür"""
        rows = self.db.fetch_all("SELECT ip FROM blacklist")
        return [row['ip'] for row in rows]
    
    def _create_config(self, proxies, proxy_type, auth, username, password):
        """Proxy konfigürasyonu oluşturur"""
        if proxy_type in ['http', 'socks5']:
            config = "daemon\nlog /var/log/3proxy/3proxy.log D\nrotate 10\n"
            
            if auth and username and password:
                config += f"allow {username} * {username}\n"
                try:
                    subprocess.run(
                        ['htpasswd', '-bc', '/etc/3proxy/3proxy.passwd', username, password],
                        capture_output=True
                    )
                except:
                    pass
            
            for proxy in proxies:
                config += f"proxy -6 -n -a -p{proxy['port']} -i{proxy['ipv6']} -e{proxy['ipv6']}\n"
            
            os.makedirs('/etc/3proxy', exist_ok=True)
            with open('/etc/3proxy/3proxy.cfg', 'w') as f:
                f.write(config)
            
            self._start_3proxy()
    
    def _start_3proxy(self):
        """3proxy servisini başlatır"""
        try:
            subprocess.run(['pkill', '3proxy'], capture_output=True)
            subprocess.run(['3proxy', '/etc/3proxy/3proxy.cfg'], capture_output=True)
        except:
            pass
    
    def _stop_services(self):
        """Proxy servislerini durdurur"""
        try:
            subprocess.run(['pkill', '3proxy'], capture_output=True)
            subprocess.run(['pkill', 'squid'], capture_output=True)
        except:
            pass
