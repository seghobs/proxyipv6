#!/usr/bin/env python3
"""
IPv6 Proxy Manager - IPv6 Tespit Modülü
"""

import subprocess
from flask import Blueprint, request, jsonify

from models.database import get_db


class IPv6Module:
    """IPv6 tespit ve yönetim modülü"""
    
    def __init__(self, app=None, demo_mode=False):
        self.bp = Blueprint('ipv6', __name__, url_prefix='/api/ipv6')
        self.db = get_db()
        self.demo_mode = demo_mode
        self._cached_info = None
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/detect', methods=['GET'])
        def detect():
            force = request.args.get('force', 'false').lower() == 'true'
            
            if force or self._cached_info is None:
                self._cached_info = self._detect_ipv6()
            
            return jsonify(self._cached_info)
        
        @self.bp.route('/interfaces', methods=['GET'])
        def list_interfaces():
            interfaces = self._get_interfaces()
            return jsonify(interfaces)
        
        @self.bp.route('/addresses', methods=['GET'])
        def list_addresses():
            interface = request.args.get('interface', 'eth0')
            addresses = self._get_addresses(interface)
            return jsonify(addresses)
        
        @self.bp.route('/add', methods=['POST'])
        def add_address():
            data = request.get_json()
            address = data.get('address')
            interface = data.get('interface', 'eth0')
            
            if not address:
                return jsonify({'error': 'IPv6 adresi gerekli'}), 400
            
            success = self._add_address(address, interface)
            
            if success:
                self.db.log('INFO', 'ipv6', f'IPv6 adresi eklendi: {address}',
                          details={'interface': interface},
                          ip_address=request.remote_addr)
                return jsonify({'success': True, 'message': 'Adres eklendi'})
            else:
                return jsonify({'error': 'Adres eklenemedi'}), 500
        
        @self.bp.route('/remove', methods=['POST'])
        def remove_address():
            data = request.get_json()
            address = data.get('address')
            interface = data.get('interface', 'eth0')
            
            if not address:
                return jsonify({'error': 'IPv6 adresi gerekli'}), 400
            
            success = self._remove_address(address, interface)
            
            if success:
                self.db.log('INFO', 'ipv6', f'IPv6 adresi kaldırıldı: {address}',
                          details={'interface': interface},
                          ip_address=request.remote_addr)
                return jsonify({'success': True, 'message': 'Adres kaldırıldı'})
            else:
                return jsonify({'error': 'Adres kaldırılamadı'}), 500
        
        @self.bp.route('/subnet/generate', methods=['POST'])
        def generate_subnet():
            data = request.get_json()
            base = data.get('base')
            count = data.get('count', 100)
            
            if not base:
                return jsonify({'error': 'Baz IPv6 adresi gerekli'}), 400
            
            addresses = self._generate_addresses(base, count)
            
            return jsonify({
                'success': True,
                'addresses': addresses,
                'count': len(addresses)
            })
        
        @self.bp.route('/status', methods=['GET'])
        def status():
            info = self._detect_ipv6()
            return jsonify({
                'enabled': info['has_ipv6'],
                'address_count': len(info.get('addresses', [])),
                'interfaces': self._get_interfaces()
            })
    
    def _detect_ipv6(self):
        """IPv6 adreslerini tespit eder"""
        if self.demo_mode:
            return {
                'has_ipv6': True,
                'addresses': [
                    {'address': '2001:db8:abcd:0001::1', 'prefix': '64', 'interface': 'eth0'}
                ],
                'prefix_length': '64',
                'interface': 'eth0',
                'subnets': ['2001:db8:abcd:1', '2001:db8:abcd:2', '2001:db8:abcd:3']
            }
        
        info = {
            'has_ipv6': False,
            'addresses': [],
            'prefix_length': None,
            'interface': None,
            'subnets': []
        }
        
        try:
            output = subprocess.check_output(
                ['ip', '-6', 'addr', 'show'],
                text=True, stderr=subprocess.DEVNULL
            )
            
            current_interface = None
            for line in output.split('\n'):
                if ': ' in line and 'inet6' not in line:
                    parts = line.split(':')
                    if len(parts) >= 2:
                        current_interface = parts[1].split('@')[0].strip()
                
                if 'inet6' in line and ('Global' in line or 'global' in line):
                    parts = line.split()
                    if 'inet6' in parts:
                        idx = parts.index('inet6')
                        if idx + 1 < len(parts):
                            addr = parts[idx + 1]
                            if '/' in addr and not addr.startswith('fe80'):
                                addr_part, prefix = addr.split('/')
                                info['has_ipv6'] = True
                                info['prefix_length'] = prefix
                                info['interface'] = current_interface or 'eth0'
                                
                                info['addresses'].append({
                                    'address': addr_part,
                                    'prefix': prefix,
                                    'interface': current_interface or 'eth0'
                                })
                                
                                # Subnet oluştur
                                parts = addr_part.split(':')
                                if len(parts) >= 4:
                                    subnet = ':'.join(parts[:4])
                                    if subnet not in info['subnets']:
                                        info['subnets'].append(subnet)
        
        except Exception as e:
            info['error'] = str(e)
        
        return info
    
    def _get_interfaces(self):
        """Ağ arayüzlerini listeler"""
        interfaces = []
        
        try:
            output = subprocess.check_output(
                ['ip', '-o', 'link', 'show'],
                text=True, stderr=subprocess.DEVNULL
            )
            
            for line in output.split('\n'):
                if ': ' in line:
                    parts = line.split(': ')
                    if len(parts) >= 2:
                        name = parts[1].split('@')[0]
                        if name != 'lo':
                            interfaces.append({
                                'name': name,
                                'state': 'UP' if 'UP' in line else 'DOWN'
                            })
        
        except:
            interfaces = [{'name': 'eth0', 'state': 'UP'}]
        
        return interfaces
    
    def _get_addresses(self, interface):
        """Belirli bir arayüzün IPv6 adreslerini döndürür"""
        addresses = []
        
        try:
            output = subprocess.check_output(
                ['ip', '-6', 'addr', 'show', 'dev', interface],
                text=True, stderr=subprocess.DEVNULL
            )
            
            for line in output.split('\n'):
                if 'inet6' in line:
                    parts = line.split()
                    if 'inet6' in parts:
                        idx = parts.index('inet6')
                        if idx + 1 < len(parts):
                            addr = parts[idx + 1]
                            scope = 'global' if 'Global' in line or 'global' in line else 'link'
                            addresses.append({
                                'address': addr,
                                'scope': scope
                            })
        
        except:
            pass
        
        return addresses
    
    def _add_address(self, address, interface):
        """IPv6 adresi ekler"""
        try:
            result = subprocess.run(
                ['ip', '-6', 'addr', 'add', f'{address}/128', 'dev', interface],
                capture_output=True, text=True
            )
            return result.returncode == 0
        except:
            return False
    
    def _remove_address(self, address, interface):
        """IPv6 adresi kaldırır"""
        try:
            result = subprocess.run(
                ['ip', '-6', 'addr', 'del', f'{address}/128', 'dev', interface],
                capture_output=True, text=True
            )
            return result.returncode == 0
        except:
            return False
    
    def _generate_addresses(self, base, count):
        """Baz adresten yeni IPv6 adresleri oluşturur"""
        addresses = []
        
        parts = base.split(':')
        if len(parts) < 4:
            return addresses
        
        for i in range(count):
            suffix = f"{i:04x}"
            new_parts = parts.copy()
            new_parts[-1] = suffix
            new_addr = ':'.join(new_parts)
            addresses.append(new_addr)
        
        return addresses
    
    def get_cached_info(self):
        """Önbelleğe alınmış IPv6 bilgisini döndürür"""
        if self._cached_info is None:
            self._cached_info = self._detect_ipv6()
        return self._cached_info
