#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Sağlık Kontrolü Modülü
"""

import time
import requests
import threading
from datetime import datetime
from flask import Blueprint, request, jsonify

from config import Config
from models.database import get_db


class HealthModule:
    """Proxy sağlık kontrolü modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('health', __name__, url_prefix='/api/health')
        self.db = get_db()
        self._running = False
        self._thread = None
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/check/<proxy_id>', methods=['POST'])
        def check_single(proxy_id):
            proxy = self.db.fetch_one(
                "SELECT * FROM proxies WHERE id = ?",
                (proxy_id,)
            )
            
            if not proxy:
                return jsonify({'error': 'Proxy bulunamadı'}), 404
            
            result = self._check_proxy(proxy)
            
            return jsonify(result)
        
        @self.bp.route('/check-all', methods=['POST'])
        def check_all():
            proxies = self.db.fetch_all(
                "SELECT * FROM proxies WHERE status = 'active'"
            )
            
            results = []
            for proxy in proxies:
                result = self._check_proxy(proxy)
                results.append(result)
            
            healthy = len([r for r in results if r['status'] == 'healthy'])
            unhealthy = len([r for r in results if r['status'] == 'unhealthy'])
            
            return jsonify({
                'success': True,
                'total': len(results),
                'healthy': healthy,
                'unhealthy': unhealthy,
                'results': results
            })
        
        @self.bp.route('/history/<proxy_id>', methods=['GET'])
        def check_history(proxy_id):
            limit = request.args.get('limit', 50, type=int)
            
            history = self.db.fetch_all(
                "SELECT * FROM health_checks WHERE proxy_id = ? ORDER BY checked_at DESC LIMIT ?",
                (proxy_id, limit)
            )
            
            return jsonify([dict(h) for h in history])
        
        @self.bp.route('/status', methods=['GET'])
        def overall_status():
            total = self.db.count('proxies')
            healthy = self.db.count('proxies', "health_status = 'healthy'")
            unhealthy = self.db.count('proxies', "health_status = 'unhealthy'")
            unknown = self.db.count('proxies', "health_status = 'unknown'")
            
            return jsonify({
                'total': total,
                'healthy': healthy,
                'unhealthy': unhealthy,
                'unknown': unknown,
                'health_percentage': round(healthy / total * 100, 2) if total > 0 else 0
            })
        
        @self.bp.route('/auto-check/start', methods=['POST'])
        def start_auto_check():
            data = request.get_json() or {}
            interval = data.get('interval', Config.HEALTH_CHECK_INTERVAL)
            
            if self._running:
                return jsonify({'error': 'Otomatik kontrol zaten çalışıyor'}), 400
            
            self._start_background_check(interval)
            
            return jsonify({
                'success': True,
                'message': f'Otomatik sağlık kontrolü başlatıldı ({interval}s)'
            })
        
        @self.bp.route('/auto-check/stop', methods=['POST'])
        def stop_auto_check():
            self._stop_background_check()
            return jsonify({'success': True, 'message': 'Otomatik kontrol durduruldu'})
        
        @self.bp.route('/auto-check/status', methods=['GET'])
        def auto_check_status():
            return jsonify({'running': self._running})
        
        @self.bp.route('/unhealthy', methods=['GET'])
        def list_unhealthy():
            proxies = self.db.fetch_all(
                "SELECT * FROM proxies WHERE health_status = 'unhealthy'"
            )
            
            return jsonify([dict(p) for p in proxies])
        
        @self.bp.route('/report', methods=['GET'])
        def health_report():
            """Sağlık raporu oluşturur"""
            proxies = self.db.fetch_all("SELECT * FROM proxies")
            
            report = {
                'generated_at': datetime.now().isoformat(),
                'summary': {
                    'total_proxies': len(proxies),
                    'active': 0,
                    'stopped': 0,
                    'healthy': 0,
                    'unhealthy': 0,
                    'unknown': 0
                },
                'details': []
            }
            
            for proxy in proxies:
                status = proxy['status']
                health = proxy['health_status']
                
                if status == 'active':
                    report['summary']['active'] += 1
                else:
                    report['summary']['stopped'] += 1
                
                if health == 'healthy':
                    report['summary']['healthy'] += 1
                elif health == 'unhealthy':
                    report['summary']['unhealthy'] += 1
                else:
                    report['summary']['unknown'] += 1
                
                last_check = self.db.fetch_one(
                    "SELECT * FROM health_checks WHERE proxy_id = ? ORDER BY checked_at DESC LIMIT 1",
                    (proxy['id'],)
                )
                
                report['details'].append({
                    'id': proxy['id'],
                    'ipv6': proxy['ipv6'],
                    'port': proxy['port'],
                    'status': status,
                    'health_status': health,
                    'last_check': dict(last_check) if last_check else None
                })
            
            return jsonify(report)
    
    def _check_proxy(self, proxy):
        """Tek proxy sağlık kontrolü"""
        result = {
            'proxy_id': proxy['id'],
            'ipv6': proxy['ipv6'],
            'port': proxy['port'],
            'status': 'unhealthy',
            'latency': 0,
            'error': None,
            'checked_at': datetime.now().isoformat()
        }
        
        try:
            proxy_url = f"http://{proxy['ipv6']}:{proxy['port']}"
            
            if proxy.get('auth') and proxy.get('username'):
                proxy_url = f"http://{proxy['username']}:{proxy['password']}@{proxy['ipv6']}:{proxy['port']}"
            
            session = requests.Session()
            session.proxies = {
                'http': proxy_url,
                'https': proxy_url
            }
            session.trust_env = False
            
            start_time = time.time()
            response = session.get(
                'https://www.google.com',
                timeout=Config.HEALTH_CHECK_TIMEOUT
            )
            elapsed = time.time() - start_time
            
            if response.status_code == 200:
                result['status'] = 'healthy'
                result['latency'] = round(elapsed * 1000, 2)
            else:
                result['error'] = f'HTTP {response.status_code}'
        
        except requests.exceptions.Timeout:
            result['error'] = 'Zaman aşımı'
        except requests.exceptions.ConnectionError:
            result['error'] = 'Bağlantı hatası'
        except Exception as e:
            result['error'] = str(e)
        
        # Veritabanını güncelle
        self.db.update('proxies', {
            'health_status': result['status'],
            'last_health_check': result['checked_at']
        }, 'id = ?', (proxy['id'],))
        
        # Sağlık kontrolü kaydet
        self.db.insert('health_checks', {
            'proxy_id': proxy['id'],
            'status': result['status'],
            'latency': result['latency'],
            'error_message': result.get('error'),
            'checked_at': result['checked_at']
        })
        
        return result
    
    def _start_background_check(self, interval):
        """Arka plan sağlık kontrolünü başlatır"""
        self._running = True
        
        def run_checks():
            while self._running:
                try:
                    proxies = self.db.fetch_all(
                        "SELECT * FROM proxies WHERE status = 'active'"
                    )
                    
                    for proxy in proxies:
                        if not self._running:
                            break
                        self._check_proxy(proxy)
                
                except Exception as e:
                    print(f"Sağlık kontrolü hatası: {e}")
                
                time.sleep(interval)
        
        self._thread = threading.Thread(target=run_checks, daemon=True)
        self._thread.start()
    
    def _stop_background_check(self):
        """Arka plan sağlık kontrolünü durdurur"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
