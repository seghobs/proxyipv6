#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Loglama Modülü
"""

import json
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify

from models.database import get_db


class LoggerModule:
    """Loglama ve log görüntüleme modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('logger', __name__, url_prefix='/api/logs')
        self.db = get_db()
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/list', methods=['GET'])
        def list_logs():
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 50, type=int)
            level = request.args.get('level')
            module = request.args.get('module')
            search = request.args.get('search', '').strip()
            date_from = request.args.get('from')
            date_to = request.args.get('to')
            
            query = "SELECT * FROM logs WHERE 1=1"
            params = []
            
            if level:
                query += " AND level = ?"
                params.append(level)
            
            if module:
                query += " AND module = ?"
                params.append(module)
            
            if search:
                query += " AND (message LIKE ? OR details LIKE ?)"
                params.extend([f'%{search}%', f'%{search}%'])
            
            if date_from:
                query += " AND created_at >= ?"
                params.append(date_from)
            
            if date_to:
                query += " AND created_at <= ?"
                params.append(date_to)
            
            # Toplam sayıyı al
            count_query = query.replace("SELECT *", "SELECT COUNT(*)")
            total_result = self.db.fetch_one(count_query, params)
            total = total_result[0] if total_result else 0
            
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([per_page, (page - 1) * per_page])
            
            logs = self.db.fetch_all(query, params)
            
            return jsonify({
                'logs': [dict(log) for log in logs],
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page
            })
        
        @self.bp.route('/modules', methods=['GET'])
        def list_modules():
            modules = self.db.fetch_all(
                "SELECT DISTINCT module FROM logs ORDER BY module"
            )
            
            return jsonify([m['module'] for m in modules])
        
        @self.bp.route('/stats', methods=['GET'])
        def log_stats():
            days = request.args.get('days', 7, type=int)
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Seviye bazlı istatistikler
            level_stats = self.db.fetch_all("""
                SELECT level, COUNT(*) as count 
                FROM logs 
                WHERE created_at >= ? 
                GROUP BY level
            """, (cutoff,))
            
            # Modül bazlı istatistikler
            module_stats = self.db.fetch_all("""
                SELECT module, COUNT(*) as count 
                FROM logs 
                WHERE created_at >= ? 
                GROUP BY module 
                ORDER BY count DESC
            """, (cutoff,))
            
            # Günlük istatistikler
            daily_stats = self.db.fetch_all("""
                SELECT DATE(created_at) as date, COUNT(*) as count 
                FROM logs 
                WHERE created_at >= ? 
                GROUP BY DATE(created_at) 
                ORDER BY date
            """, (cutoff,))
            
            return jsonify({
                'period_days': days,
                'level_stats': [dict(s) for s in level_stats],
                'module_stats': [dict(s) for s in module_stats],
                'daily_stats': [dict(s) for s in daily_stats]
            })
        
        @self.bp.route('/clear', methods=['POST'])
        def clear_logs():
            data = request.get_json() or {}
            days = data.get('days')
            
            if days:
                cutoff = (datetime.now() - timedelta(days=days)).isoformat()
                self.db.delete('logs', 'created_at < ?', (cutoff,))
                message = f'{days} günden eski loglar temizlendi'
            else:
                self.db.execute("DELETE FROM logs")
                message = 'Tüm loglar temizlendi'
            
            self.db.log('INFO', 'logger', message)
            
            return jsonify({'success': True, 'message': message})
        
        @self.bp.route('/export', methods=['GET'])
        def export_logs():
            level = request.args.get('level')
            module = request.args.get('module')
            days = request.args.get('days', 30, type=int)
            
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            
            query = "SELECT * FROM logs WHERE created_at >= ?"
            params = [cutoff]
            
            if level:
                query += " AND level = ?"
                params.append(level)
            
            if module:
                query += " AND module = ?"
                params.append(module)
            
            query += " ORDER BY created_at DESC"
            
            logs = self.db.fetch_all(query, params)
            
            return jsonify({
                'logs': [dict(log) for log in logs],
                'count': len(logs),
                'exported_at': datetime.now().isoformat()
            })
        
        @self.bp.route('/<int:log_id>', methods=['GET'])
        def get_log(log_id):
            log = self.db.fetch_one(
                "SELECT * FROM logs WHERE id = ?",
                (log_id,)
            )
            
            if not log:
                return jsonify({'error': 'Log bulunamadı'}), 404
            
            log_dict = dict(log)
            if log_dict.get('details'):
                try:
                    log_dict['details'] = json.loads(log_dict['details'])
                except:
                    pass
            
            return jsonify(log_dict)
        
        @self.bp.route('/search', methods=['POST'])
        def search_logs():
            data = request.get_json()
            query_text = data.get('query', '').strip()
            limit = data.get('limit', 100)
            
            if not query_text:
                return jsonify({'error': 'Arama sorgusu gerekli'}), 400
            
            logs = self.db.fetch_all(
                """SELECT * FROM logs 
                   WHERE message LIKE ? OR details LIKE ? 
                   ORDER BY created_at DESC LIMIT ?""",
                (f'%{query_text}%', f'%{query_text}%', limit)
            )
            
            return jsonify({
                'logs': [dict(log) for log in logs],
                'count': len(logs),
                'query': query_text
            })
        
        @self.bp.route('/errors', methods=['GET'])
        def list_errors():
            limit = request.args.get('limit', 50, type=int)
            
            errors = self.db.fetch_all(
                "SELECT * FROM logs WHERE level = 'ERROR' ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
            
            return jsonify([dict(e) for e in errors])
        
        @self.bp.route('/warnings', methods=['GET'])
        def list_warnings():
            limit = request.args.get('limit', 50, type=int)
            
            warnings = self.db.fetch_all(
                "SELECT * FROM logs WHERE level = 'WARNING' ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
            
            return jsonify([dict(w) for w in warnings])
    
    def log(self, level, module, message, details=None, ip_address=None, user_id=None):
        """Log kaydı ekler"""
        self.db.insert('logs', {
            'level': level,
            'module': module,
            'message': message,
            'details': json.dumps(details) if details else None,
            'ip_address': ip_address,
            'user_id': user_id,
            'created_at': datetime.now().isoformat()
        })
    
    def info(self, module, message, **kwargs):
        self.log('INFO', module, message, **kwargs)
    
    def warning(self, module, message, **kwargs):
        self.log('WARNING', module, message, **kwargs)
    
    def error(self, module, message, **kwargs):
        self.log('ERROR', module, message, **kwargs)
    
    def debug(self, module, message, **kwargs):
        self.log('DEBUG', module, message, **kwargs)
