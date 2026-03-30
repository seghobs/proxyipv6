#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Raporlama Modülü
"""

from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify

from models.database import get_db


class ReportsModule:
    """Raporlama modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('reports', __name__, url_prefix='/api/reports')
        self.db = get_db()
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/overview', methods=['GET'])
        def overview():
            """Genel bakış raporu"""
            proxies = self.db.fetch_all("SELECT * FROM proxies")
            blacklist_count = self.db.count('blacklist')
            backup_count = self.db.count('backups')
            
            active = len([p for p in proxies if p['status'] == 'active'])
            stopped = len([p for p in proxies if p['status'] == 'stopped'])
            healthy = len([p for p in proxies if p['health_status'] == 'healthy'])
            
            # Trafik istatistikleri
            traffic = self.db.fetch_one("""
                SELECT SUM(bytes_in) as total_sent, 
                       SUM(bytes_out) as total_received,
                       SUM(requests) as total_requests
                FROM stats
            """) or {'total_sent': 0, 'total_received': 0, 'total_requests': 0}
            
            return jsonify({
                'generated_at': datetime.now().isoformat(),
                'proxies': {
                    'total': len(proxies),
                    'active': active,
                    'stopped': stopped,
                    'healthy': healthy,
                    'by_type': self._count_by_field(proxies, 'type')
                },
                'blacklist': blacklist_count,
                'backups': backup_count,
                'traffic': {
                    'total_sent': traffic['total_sent'] or 0,
                    'total_received': traffic['total_received'] or 0,
                    'total_requests': traffic['total_requests'] or 0
                }
            })
        
        @self.bp.route('/traffic', methods=['GET'])
        def traffic_report():
            """Trafik raporu"""
            days = request.args.get('days', 7, type=int)
            proxy_id = request.args.get('proxy_id')
            
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            query = """
                SELECT proxy_id, 
                       DATE(timestamp) as date,
                       SUM(requests) as total_requests,
                       SUM(bytes_in) as total_bytes_in,
                       SUM(bytes_out) as total_bytes_out,
                       AVG(latency) as avg_latency
                FROM stats 
                WHERE timestamp >= ?
            """
            params = [cutoff]
            
            if proxy_id:
                query += " AND proxy_id = ?"
                params.append(proxy_id)
            
            query += " GROUP BY proxy_id, DATE(timestamp) ORDER BY date"
            
            stats = self.db.fetch_all(query, params)
            
            return jsonify({
                'period_days': days,
                'stats': [dict(s) for s in stats]
            })
        
        @self.bp.route('/performance', methods=['GET'])
        def performance_report():
            """Performans raporu"""
            proxy_id = request.args.get('proxy_id')
            days = request.args.get('days', 7, type=int)
            
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            query = """
                SELECT proxy_id,
                       COUNT(*) as test_count,
                       AVG(latency) as avg_latency,
                       MIN(latency) as min_latency,
                       MAX(latency) as max_latency,
                       SUM(errors) as error_count
                FROM stats 
                WHERE timestamp >= ? AND latency > 0
            """
            params = [cutoff]
            
            if proxy_id:
                query += " AND proxy_id = ?"
                params.append(proxy_id)
            
            query += " GROUP BY proxy_id"
            
            stats = self.db.fetch_all(query, params)
            
            return jsonify({
                'period_days': days,
                'performance': [dict(s) for s in stats]
            })
        
        @self.bp.route('/health', methods=['GET'])
        def health_report():
            """Sağlık raporu"""
            days = request.args.get('days', 7, type=int)
            
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Sağlık kontrolü istatistikleri
            health_stats = self.db.fetch_all("""
                SELECT proxy_id,
                       COUNT(*) as check_count,
                       SUM(CASE WHEN status = 'healthy' THEN 1 ELSE 0 END) as healthy_count,
                       AVG(latency) as avg_latency
                FROM health_checks 
                WHERE checked_at >= ?
                GROUP BY proxy_id
            """, (cutoff,))
            
            # En sorunlu proxy'ler
            problematic = self.db.fetch_all("""
                SELECT proxy_id,
                       COUNT(*) as fail_count
                FROM health_checks 
                WHERE checked_at >= ? AND status = 'unhealthy'
                GROUP BY proxy_id
                ORDER BY fail_count DESC
                LIMIT 10
            """, (cutoff,))
            
            return jsonify({
                'period_days': days,
                'health_stats': [dict(s) for s in health_stats],
                'problematic_proxies': [dict(p) for p in problematic]
            })
        
        @self.bp.route('/usage', methods=['GET'])
        def usage_report():
            """Kullanım raporu"""
            days = request.args.get('days', 30, type=int)
            
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Log istatistikleri
            log_stats = self.db.fetch_all("""
                SELECT module, level, COUNT(*) as count
                FROM logs 
                WHERE created_at >= ?
                GROUP BY module, level
                ORDER BY module, level
            """, (cutoff,))
            
            # Kullanıcı aktivitesi
            user_activity = self.db.fetch_all("""
                SELECT user_id, COUNT(*) as action_count
                FROM logs 
                WHERE created_at >= ? AND user_id IS NOT NULL
                GROUP BY user_id
                ORDER BY action_count DESC
            """, (cutoff,))
            
            return jsonify({
                'period_days': days,
                'log_stats': [dict(s) for s in log_stats],
                'user_activity': [dict(u) for u in user_activity]
            })
        
        @self.bp.route('/daily', methods=['GET'])
        def daily_report():
            """Günlük rapor"""
            date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
            
            start = f"{date}T00:00:00"
            end = f"{date}T23:59:59"
            
            # O günkü istatistikler
            stats = self.db.fetch_all("""
                SELECT SUM(requests) as total_requests,
                       SUM(bytes_in) as total_bytes_in,
                       SUM(bytes_out) as total_bytes_out,
                       AVG(latency) as avg_latency
                FROM stats 
                WHERE timestamp BETWEEN ? AND ?
            """, (start, end))
            
            # O günkü loglar
            logs = self.db.fetch_all("""
                SELECT level, COUNT(*) as count
                FROM logs 
                WHERE created_at BETWEEN ? AND ?
                GROUP BY level
            """, (start, end))
            
            # O gün oluşturulan proxy'ler
            new_proxies = self.db.count('proxies', 
                                       'created_at BETWEEN ? AND ?',
                                       (start, end))
            
            return jsonify({
                'date': date,
                'traffic': dict(stats[0]) if stats else {},
                'logs': [dict(l) for l in logs],
                'new_proxies': new_proxies
            })
        
        @self.bp.route('/monthly', methods=['GET'])
        def monthly_report():
            """Aylık rapor"""
            year = request.args.get('year', datetime.now().year, type=int)
            month = request.args.get('month', datetime.now().month, type=int)
            
            start = f"{year}-{month:02d}-01T00:00:00"
            
            if month == 12:
                end_year = year + 1
                end_month = 1
            else:
                end_year = year
                end_month = month + 1
            
            end = f"{end_year}-{end_month:02d}-01T00:00:00"
            
            # Aylık istatistikler
            daily_stats = self.db.fetch_all("""
                SELECT DATE(timestamp) as date,
                       SUM(requests) as requests,
                       SUM(bytes_in) as bytes_in,
                       AVG(latency) as avg_latency
                FROM stats 
                WHERE timestamp BETWEEN ? AND ?
                GROUP BY DATE(timestamp)
                ORDER BY date
            """, (start, end))
            
            return jsonify({
                'year': year,
                'month': month,
                'daily_stats': [dict(s) for s in daily_stats]
            })
        
        @self.bp.route('/export/<report_type>', methods=['GET'])
        def export_report(report_type):
            """Rapor dışa aktarma"""
            days = request.args.get('days', 30, type=int)
            
            if report_type == 'overview':
                data = self._generate_overview_export(days)
            elif report_type == 'traffic':
                data = self._generate_traffic_export(days)
            elif report_type == 'performance':
                data = self._generate_performance_export(days)
            else:
                return jsonify({'error': 'Geçersiz rapor tipi'}), 400
            
            return jsonify(data)
    
    def _count_by_field(self, items, field):
        """Alana göre sayım yapar"""
        counts = {}
        for item in items:
            value = item[field]
            counts[value] = counts.get(value, 0) + 1
        return counts
    
    def _generate_overview_export(self, days):
        """Genel bakış raporu dışa aktarımı"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        proxies = self.db.fetch_all("SELECT * FROM proxies")
        
        return {
            'report_type': 'overview',
            'generated_at': datetime.now().isoformat(),
            'period_days': days,
            'proxies': [dict(p) for p in proxies],
            'total_proxies': len(proxies),
            'active_proxies': len([p for p in proxies if p['status'] == 'active'])
        }
    
    def _generate_traffic_export(self, days):
        """Trafik raporu dışa aktarımı"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        stats = self.db.fetch_all("""
            SELECT * FROM stats 
            WHERE timestamp >= ? 
            ORDER BY timestamp
        """, (cutoff,))
        
        return {
            'report_type': 'traffic',
            'generated_at': datetime.now().isoformat(),
            'period_days': days,
            'stats': [dict(s) for s in stats]
        }
    
    def _generate_performance_export(self, days):
        """Performans raporu dışa aktarımı"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        health_checks = self.db.fetch_all("""
            SELECT * FROM health_checks 
            WHERE checked_at >= ? 
            ORDER BY checked_at
        """, (cutoff,))
        
        return {
            'report_type': 'performance',
            'generated_at': datetime.now().isoformat(),
            'period_days': days,
            'health_checks': [dict(h) for h in health_checks]
        }
