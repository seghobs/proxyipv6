#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Hız Testi Modülü
"""

import time
import requests
from datetime import datetime
from flask import Blueprint, request, jsonify, session
from concurrent.futures import ThreadPoolExecutor, as_completed

from models.database import get_db


class SpeedTestModule:
    """Proxy hız testi modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('speedtest', __name__, url_prefix='/api/speedtest')
        self.db = get_db()
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/run', methods=['POST'])
        def run_test():
            data = request.get_json() or {}
            proxy_ids = data.get('proxy_ids', [])
            test_url = data.get('url', 'https://www.google.com')
            max_workers = data.get('max_workers', 5)
            
            if not proxy_ids:
                # Tüm aktif proxy'leri test et
                proxies = self.db.fetch_all(
                    "SELECT * FROM proxies WHERE status = 'active' LIMIT 10"
                )
            else:
                placeholders = ','.join(['?' for _ in proxy_ids])
                proxies = self.db.fetch_all(
                    f"SELECT * FROM proxies WHERE id IN ({placeholders})",
                    proxy_ids
                )
            
            if not proxies:
                return jsonify({'error': 'Test edilecek proxy bulunamadı'}), 400
            
            results = self._run_tests(proxies, test_url, max_workers)
            
            self.db.log('INFO', 'speedtest', f'{len(results)} proxy hız testi yapıldı',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({
                'success': True,
                'results': results,
                'summary': self._calculate_summary(results)
            })
        
        @self.bp.route('/test/<proxy_id>', methods=['POST'])
        def test_single(proxy_id):
            proxy = self.db.fetch_one(
                "SELECT * FROM proxies WHERE id = ?",
                (proxy_id,)
            )
            
            if not proxy:
                return jsonify({'error': 'Proxy bulunamadı'}), 404
            
            data = request.get_json() or {}
            test_url = data.get('url', 'https://www.google.com')
            
            result = self._test_proxy(proxy, test_url)
            
            return jsonify(result)
        
        @self.bp.route('/history/<proxy_id>', methods=['GET'])
        def test_history(proxy_id):
            limit = request.args.get('limit', 20, type=int)
            
            history = self.db.fetch_all(
                "SELECT * FROM stats WHERE proxy_id = ? AND latency > 0 ORDER BY timestamp DESC LIMIT ?",
                (proxy_id, limit)
            )
            
            return jsonify([dict(h) for h in history])
        
        @self.bp.route('/benchmark', methods=['POST'])
        def benchmark():
            """Kapsamlı benchmark testi"""
            data = request.get_json() or {}
            urls = data.get('urls', [
                'https://www.google.com',
                'https://www.cloudflare.com',
                'https://www.github.com'
            ])
            
            proxies = self.db.fetch_all(
                "SELECT * FROM proxies WHERE status = 'active' LIMIT 5"
            )
            
            all_results = []
            for url in urls:
                results = self._run_tests(proxies, url, 3)
                all_results.extend(results)
            
            return jsonify({
                'success': True,
                'results': all_results,
                'urls_tested': len(urls),
                'proxies_tested': len(proxies)
            })
        
        @self.bp.route('/leaderboard', methods=['GET'])
        def leaderboard():
            """En hızlı proxy'leri listeler"""
            limit = request.args.get('limit', 10, type=int)
            
            top_proxies = self.db.fetch_all("""
                SELECT p.id, p.ipv6, p.port, p.type, 
                       AVG(s.latency) as avg_latency,
                       COUNT(s.id) as test_count
                FROM proxies p
                JOIN stats s ON p.id = s.proxy_id
                WHERE s.latency > 0
                GROUP BY p.id
                ORDER BY avg_latency ASC
                LIMIT ?
            """, (limit,))
            
            return jsonify([dict(p) for p in top_proxies])
    
    def _run_tests(self, proxies, test_url, max_workers):
        """Çoklu proxy hız testi"""
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_proxy = {
                executor.submit(self._test_proxy, proxy, test_url): proxy
                for proxy in proxies
            }
            
            for future in as_completed(future_to_proxy):
                proxy = future_to_proxy[future]
                try:
                    result = future.result()
                    results.append(result)
                    
                    # Sonucu veritabanına kaydet
                    self.db.insert('stats', {
                        'proxy_id': proxy['id'],
                        'timestamp': datetime.now().isoformat(),
                        'latency': result.get('latency', 0),
                        'bytes_in': result.get('bytes', 0),
                        'errors': 1 if result.get('status') == 'error' else 0
                    })
                    
                except Exception as e:
                    results.append({
                        'proxy_id': proxy['id'],
                        'status': 'error',
                        'error': str(e)
                    })
        
        return results
    
    def _test_proxy(self, proxy, test_url):
        """Tek proxy hız testi"""
        result = {
            'proxy_id': proxy['id'],
            'ipv6': proxy['ipv6'],
            'port': proxy['port'],
            'status': 'error',
            'latency': 0,
            'speed': 0,
            'bytes': 0,
            'error': None
        }
        
        try:
            proxy_url = f"http://{proxy['ipv6']}:{proxy['port']}"
            
            if proxy.get('auth') and proxy.get('username'):
                proxy_url = f"http://{proxy['username']}:{proxy['password']}@{proxy['ipv6']}:{proxy['port']}"
            
            session_obj = requests.Session()
            session_obj.proxies = {
                'http': proxy_url,
                'https': proxy_url
            }
            session_obj.trust_env = False
            
            start_time = time.time()
            response = session_obj.get(test_url, timeout=10)
            elapsed = time.time() - start_time
            
            result['status'] = 'ok'
            result['latency'] = round(elapsed * 1000, 2)  # ms
            result['bytes'] = len(response.content)
            result['speed'] = round(len(response.content) / elapsed / 1024, 2)  # KB/s
        
        except requests.exceptions.Timeout:
            result['error'] = 'Zaman aşımı'
        except requests.exceptions.ConnectionError:
            result['error'] = 'Bağlantı hatası'
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _calculate_summary(self, results):
        """Test sonuçlarından özet hesaplar"""
        successful = [r for r in results if r.get('status') == 'ok']
        failed = [r for r in results if r.get('status') == 'error']
        
        if not successful:
            return {
                'total': len(results),
                'successful': 0,
                'failed': len(failed),
                'avg_latency': 0,
                'min_latency': 0,
                'max_latency': 0
            }
        
        latencies = [r['latency'] for r in successful]
        
        return {
            'total': len(results),
            'successful': len(successful),
            'failed': len(failed),
            'avg_latency': round(sum(latencies) / len(latencies), 2),
            'min_latency': round(min(latencies), 2),
            'max_latency': round(max(latencies), 2)
        }
