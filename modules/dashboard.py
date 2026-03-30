#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Dashboard Modülü
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, render_template

from models.database import get_db
from modules.ipv6 import IPv6Module


class DashboardModule:
    """Dashboard modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')
        self.db = get_db()
        self.ipv6 = IPv6Module()
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/stats', methods=['GET'])
        def get_stats():
            """Dashboard istatistikleri"""
            proxies = self.db.fetch_all("SELECT * FROM proxies")
            
            total = len(proxies)
            active = len([p for p in proxies if p['status'] == 'active'])
            stopped = len([p for p in proxies if p['status'] == 'stopped'])
            healthy = len([p for p in proxies if p['health_status'] == 'healthy'])
            unhealthy = len([p for p in proxies if p['health_status'] == 'unhealthy'])
            
            # Trafik istatistikleri
            traffic = self.db.fetch_one("""
                SELECT SUM(bytes_in) as total_sent,
                       SUM(bytes_out) as total_received,
                       SUM(requests) as total_requests
                FROM stats
            """) or {'total_sent': 0, 'total_received': 0, 'total_requests': 0}
            
            # IPv6 durumu
            ipv6_info = self.ipv6.get_cached_info()
            
            # Son loglar
            recent_logs = self.db.fetch_all(
                "SELECT * FROM logs ORDER BY created_at DESC LIMIT 5"
            )
            
            return jsonify({
                'proxies': {
                    'total': total,
                    'active': active,
                    'stopped': stopped,
                    'healthy': healthy,
                    'unhealthy': unhealthy
                },
                'traffic': {
                    'sent': traffic['total_sent'] or 0,
                    'received': traffic['total_received'] or 0,
                    'requests': traffic['total_requests'] or 0
                },
                'ipv6': {
                    'enabled': ipv6_info.get('has_ipv6', False),
                    'address': ipv6_info.get('addresses', [{}])[0].get('address', '') if ipv6_info.get('addresses') else '',
                    'prefix': ipv6_info.get('prefix_length', '')
                },
                'recent_logs': [dict(log) for log in recent_logs],
                'blacklist_count': self.db.count('blacklist'),
                'backup_count': self.db.count('backups')
            })
        
        @self.bp.route('/quick-stats', methods=['GET'])
        def quick_stats():
            """Hızlı istatistikler"""
            total = self.db.count('proxies')
            active = self.db.count('proxies', "status = 'active'")
            
            return jsonify({
                'total_proxies': total,
                'active_proxies': active,
                'timestamp': datetime.now().isoformat()
            })
        
        @self.bp.route('/system-info', methods=['GET'])
        def system_info():
            """Sistem bilgileri"""
            import platform
            import os
            
            return jsonify({
                'platform': platform.platform(),
                'python_version': platform.python_version(),
                'hostname': platform.node(),
                'processor': platform.processor(),
                'uptime': self._get_uptime(),
                'memory': self._get_memory_info()
            })
        
        @self.bp.route('/recent-activity', methods=['GET'])
        def recent_activity():
            """Son aktiviteler"""
            limit = request.args.get('limit', 20, type=int)
            
            activities = self.db.fetch_all(
                "SELECT * FROM logs ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
            
            return jsonify([dict(a) for a in activities])
        
        @self.bp.route('/chart-data', methods=['GET'])
        def chart_data():
            """Grafik verileri"""
            days = request.args.get('days', 7, type=int)
            
            from datetime import timedelta
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Günlük proxy oluşturma
            daily_creation = self.db.fetch_all("""
                SELECT DATE(created_at) as date, COUNT(*) as count
                FROM proxies
                WHERE created_at >= ?
                GROUP BY DATE(created_at)
                ORDER BY date
            """, (cutoff,))
            
            # Günlük trafik
            daily_traffic = self.db.fetch_all("""
                SELECT DATE(timestamp) as date,
                       SUM(requests) as requests,
                       SUM(bytes_in) as bytes_in
                FROM stats
                WHERE timestamp >= ?
                GROUP BY DATE(timestamp)
                ORDER BY date
            """, (cutoff,))
            
            # Proxy tipleri dağılımı
            type_dist = self.db.fetch_all("""
                SELECT type, COUNT(*) as count
                FROM proxies
                GROUP BY type
            """)
            
            return jsonify({
                'daily_creation': [dict(d) for d in daily_creation],
                'daily_traffic': [dict(d) for d in daily_traffic],
                'type_distribution': [dict(t) for t in type_dist]
            })
        
        @self.bp.route('/notifications', methods=['GET'])
        def notifications():
            """Bildirimler"""
            notifications = []
            
            # Sağlıksız proxy'ler
            unhealthy = self.db.count('proxies', "health_status = 'unhealthy'")
            if unhealthy > 0:
                notifications.append({
                    'type': 'warning',
                    'message': f'{unhealthy} proxy sağlıksız durumda',
                    'action': '/api/health/unhealthy'
                })
            
            # Durdurulmuş proxy'ler
            stopped = self.db.count('proxies', "status = 'stopped'")
            if stopped > 0:
                notifications.append({
                    'type': 'info',
                    'message': f'{stopped} proxy durdurulmuş',
                    'action': '/api/proxy/list?status=stopped'
                })
            
            # Son yedekleme
            last_backup = self.db.fetch_one(
                "SELECT created_at FROM backups ORDER BY created_at DESC LIMIT 1"
            )
            if last_backup:
                from datetime import timedelta
                backup_age = datetime.now() - datetime.fromisoformat(last_backup['created_at'])
                if backup_age.days > 7:
                    notifications.append({
                        'type': 'warning',
                        'message': f'Son yedek {backup_age.days} gün önce alındı',
                        'action': '/api/backup/create'
                    })
            
            return jsonify(notifications)
    
    def _get_uptime(self):
        """Sistem çalışma süresini döndürür"""
        try:
            import platform
            if platform.system() == 'Windows':
                import ctypes
                uptime_ms = ctypes.windll.kernel32.GetTickCount64()
                return uptime_ms / 1000
            else:
                with open('/proc/uptime', 'r') as f:
                    return float(f.read().split()[0])
        except:
            return 0
    
    def _get_memory_info(self):
        """Bellek bilgisini döndürür"""
        try:
            import platform
            if platform.system() == 'Windows':
                import ctypes
                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]
                stat = MEMORYSTATUSEX()
                stat.dwLength = ctypes.sizeof(stat)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
                return {
                    'total': stat.ullTotalPhys,
                    'available': stat.ullAvailPhys
                }
            else:
                with open('/proc/meminfo', 'r') as f:
                    lines = f.readlines()
                    info = {}
                    for line in lines:
                        parts = line.split()
                        if parts[0] == 'MemTotal:':
                            info['total'] = int(parts[1]) * 1024
                        elif parts[0] == 'MemAvailable:':
                            info['available'] = int(parts[1]) * 1024
                    return info
        except:
            return {'total': 0, 'available': 0}
