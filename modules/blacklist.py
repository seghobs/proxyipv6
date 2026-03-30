#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Kara Liste Modülü
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, session

from models.database import get_db


class BlacklistModule:
    """Kara liste yönetim modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('blacklist', __name__, url_prefix='/api/blacklist')
        self.db = get_db()
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/list', methods=['GET'])
        def list_blacklist():
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 50, type=int)
            search = request.args.get('search', '').strip()
            
            query = "SELECT * FROM blacklist WHERE 1=1"
            params = []
            
            if search:
                query += " AND ip LIKE ?"
                params.append(f'%{search}%')
            
            total = self.db.count('blacklist',
                                'ip LIKE ?' if search else None,
                                [f'%{search}%'] if search else None)
            
            query += " ORDER BY added_at DESC LIMIT ? OFFSET ?"
            params.extend([per_page, (page - 1) * per_page])
            
            items = self.db.fetch_all(query, params)
            
            return jsonify({
                'items': [dict(item) for item in items],
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page
            })
        
        @self.bp.route('/add', methods=['POST'])
        def add_to_blacklist():
            data = request.get_json()
            ip = data.get('ip', '').strip()
            reason = data.get('reason', '').strip()
            
            if not ip:
                return jsonify({'error': 'IP adresi gerekli'}), 400
            
            existing = self.db.fetch_one(
                "SELECT id FROM blacklist WHERE ip = ?",
                (ip,)
            )
            
            if existing:
                return jsonify({'error': 'Bu IP zaten kara listede'}), 400
            
            self.db.insert('blacklist', {
                'ip': ip,
                'reason': reason,
                'added_at': datetime.now().isoformat(),
                'added_by': session.get('username', 'system')
            })
            
            self.db.log('INFO', 'blacklist', f'IP kara listeye eklendi: {ip}',
                      details={'reason': reason},
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'message': f'{ip} kara listeye eklendi'})
        
        @self.bp.route('/remove/<int:item_id>', methods=['DELETE'])
        def remove_from_blacklist(item_id):
            item = self.db.fetch_one(
                "SELECT ip FROM blacklist WHERE id = ?",
                (item_id,)
            )
            
            if not item:
                return jsonify({'error': 'Kayıt bulunamadı'}), 404
            
            self.db.delete('blacklist', 'id = ?', (item_id,))
            
            self.db.log('INFO', 'blacklist', f'IP kara listeden kaldırıldı: {item["ip"]}',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'message': 'Kara listeden kaldırıldı'})
        
        @self.bp.route('/check/<ip>', methods=['GET'])
        def check_ip(ip):
            exists = self.db.count('blacklist', 'ip = ?', (ip,))
            
            return jsonify({
                'blocked': exists > 0,
                'ip': ip
            })
        
        @self.bp.route('/bulk-add', methods=['POST'])
        def bulk_add():
            data = request.get_json()
            ips = data.get('ips', [])
            reason = data.get('reason', '')
            
            if not ips:
                return jsonify({'error': 'IP listesi gerekli'}), 400
            
            added = 0
            skipped = 0
            
            for ip in ips:
                ip = ip.strip()
                if not ip:
                    continue
                
                existing = self.db.count('blacklist', 'ip = ?', (ip,))
                
                if existing:
                    skipped += 1
                    continue
                
                self.db.insert('blacklist', {
                    'ip': ip,
                    'reason': reason,
                    'added_at': datetime.now().isoformat(),
                    'added_by': session.get('username', 'system')
                })
                added += 1
            
            self.db.log('INFO', 'blacklist', f'{added} IP toplu eklendi',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({
                'success': True,
                'added': added,
                'skipped': skipped
            })
        
        @self.bp.route('/bulk-remove', methods=['POST'])
        def bulk_remove():
            data = request.get_json()
            ids = data.get('ids', [])
            
            if not ids:
                return jsonify({'error': 'ID listesi gerekli'}), 400
            
            deleted = 0
            for item_id in ids:
                self.db.delete('blacklist', 'id = ?', (item_id,))
                deleted += 1
            
            self.db.log('INFO', 'blacklist', f'{deleted} IP toplu silindi',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'deleted': deleted})
        
        @self.bp.route('/clear', methods=['POST'])
        def clear_blacklist():
            self.db.execute("DELETE FROM blacklist")
            
            self.db.log('INFO', 'blacklist', 'Kara liste temizlendi',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'message': 'Kara liste temizlendi'})
        
        @self.bp.route('/export', methods=['GET'])
        def export_blacklist():
            items = self.db.fetch_all("SELECT ip, reason, added_at FROM blacklist")
            
            return jsonify({
                'items': [dict(item) for item in items],
                'count': len(items)
            })
        
        @self.bp.route('/import', methods=['POST'])
        def import_blacklist():
            data = request.get_json()
            items = data.get('items', [])
            
            added = 0
            for item in items:
                ip = item.get('ip', '').strip()
                reason = item.get('reason', '')
                
                if not ip:
                    continue
                
                existing = self.db.count('blacklist', 'ip = ?', (ip,))
                if existing:
                    continue
                
                self.db.insert('blacklist', {
                    'ip': ip,
                    'reason': reason,
                    'added_at': datetime.now().isoformat(),
                    'added_by': session.get('username', 'system')
                })
                added += 1
            
            return jsonify({'success': True, 'imported': added})
