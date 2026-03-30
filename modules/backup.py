#!/usr/bin/env python3
"""
IPv6 Proxy Manager - Yedekleme Modülü
"""

import os
import json
import tarfile
import shutil
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, send_file, session

from config import Config
from models.database import get_db


class BackupModule:
    """Yedekleme yönetim modülü"""
    
    def __init__(self, app=None):
        self.bp = Blueprint('backup', __name__, url_prefix='/api/backup')
        self.db = get_db()
        self.backup_dir = Config.BACKUP_DIR
        self._ensure_dir()
        self._register_routes()
        
        if app:
            app.register_blueprint(self.bp)
    
    def _ensure_dir(self):
        """Yedek dizinini oluşturur"""
        os.makedirs(self.backup_dir, exist_ok=True)
    
    def _register_routes(self):
        """Rotaları kaydeder"""
        
        @self.bp.route('/list', methods=['GET'])
        def list_backups():
            backups = self.db.fetch_all(
                "SELECT * FROM backups ORDER BY created_at DESC"
            )
            
            return jsonify([dict(b) for b in backups])
        
        @self.bp.route('/create', methods=['POST'])
        def create_backup():
            data = request.get_json() or {}
            description = data.get('description', '')
            
            result = self._create_backup(description)
            
            if result['success']:
                self.db.log('INFO', 'backup', 'Yedek oluşturuldu',
                          details={'filename': result['filename']},
                          ip_address=request.remote_addr,
                          user_id=session.get('user_id'))
            
            return jsonify(result)
        
        @self.bp.route('/restore/<int:backup_id>', methods=['POST'])
        def restore_backup(backup_id):
            backup = self.db.fetch_one(
                "SELECT * FROM backups WHERE id = ?",
                (backup_id,)
            )
            
            if not backup:
                return jsonify({'error': 'Yedek bulunamadı'}), 404
            
            result = self._restore_backup(backup['filepath'])
            
            if result['success']:
                self.db.log('INFO', 'backup', f'Yedek geri yüklendi: {backup["filename"]}',
                          ip_address=request.remote_addr,
                          user_id=session.get('user_id'))
            
            return jsonify(result)
        
        @self.bp.route('/download/<int:backup_id>', methods=['GET'])
        def download_backup(backup_id):
            backup = self.db.fetch_one(
                "SELECT * FROM backups WHERE id = ?",
                (backup_id,)
            )
            
            if not backup:
                return jsonify({'error': 'Yedek bulunamadı'}), 404
            
            if not os.path.exists(backup['filepath']):
                return jsonify({'error': 'Yedek dosyası bulunamadı'}), 404
            
            return send_file(
                backup['filepath'],
                as_attachment=True,
                download_name=backup['filename']
            )
        
        @self.bp.route('/delete/<int:backup_id>', methods=['DELETE'])
        def delete_backup(backup_id):
            backup = self.db.fetch_one(
                "SELECT * FROM backups WHERE id = ?",
                (backup_id,)
            )
            
            if not backup:
                return jsonify({'error': 'Yedek bulunamadı'}), 404
            
            if os.path.exists(backup['filepath']):
                os.remove(backup['filepath'])
            
            self.db.delete('backups', 'id = ?', (backup_id,))
            
            self.db.log('INFO', 'backup', f'Yedek silindi: {backup["filename"]}',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'message': 'Yedek silindi'})
        
        @self.bp.route('/auto-backup', methods=['POST'])
        def configure_auto_backup():
            data = request.get_json()
            enabled = data.get('enabled', False)
            interval = data.get('interval', 86400)
            
            self.db.insert('scheduled_tasks', {
                'name': 'auto_backup',
                'task_type': 'backup',
                'schedule': str(interval),
                'params': json.dumps({'enabled': enabled}),
                'is_active': 1 if enabled else 0,
                'created_at': datetime.now().isoformat()
            })
            
            return jsonify({'success': True, 'enabled': enabled})
        
        @self.bp.route('/cleanup', methods=['POST'])
        def cleanup_old_backups():
            data = request.get_json() or {}
            days = data.get('days', Config.BACKUP_RETENTION_DAYS)
            
            cutoff = datetime.now() - timedelta(days=days)
            
            old_backups = self.db.fetch_all(
                "SELECT * FROM backups WHERE created_at < ?",
                (cutoff.isoformat(),)
            )
            
            deleted = 0
            for backup in old_backups:
                if os.path.exists(backup['filepath']):
                    os.remove(backup['filepath'])
                self.db.delete('backups', 'id = ?', (backup['id'],))
                deleted += 1
            
            self.db.log('INFO', 'backup', f'{deleted} eski yedek temizlendi',
                      ip_address=request.remote_addr,
                      user_id=session.get('user_id'))
            
            return jsonify({'success': True, 'deleted': deleted})
    
    def _create_backup(self, description=''):
        """Yedek oluşturur"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"backup_{timestamp}.tar.gz"
            filepath = os.path.join(self.backup_dir, filename)
            
            files_to_backup = []
            
            # Veritabanı yedeği
            if os.path.exists(Config.DB_FILE):
                files_to_backup.append(Config.DB_FILE)
            
            # Konfigürasyon dosyaları
            config_files = [
                '/etc/3proxy/3proxy.cfg',
                '/etc/squid/squid.conf'
            ]
            
            for f in config_files:
                if os.path.exists(f):
                    files_to_backup.append(f)
            
            if not files_to_backup:
                return {'success': False, 'error': 'Yedeklenecek dosya bulunamadı'}
            
            # JSON yedeği de oluştur
            json_backup = self._export_data()
            json_path = os.path.join(self.backup_dir, f"data_{timestamp}.json")
            with open(json_path, 'w') as f:
                json.dump(json_backup, f, indent=2)
            
            files_to_backup.append(json_path)
            
            with tarfile.open(filepath, 'w:gz') as tar:
                for f in files_to_backup:
                    tar.add(f, arcname=os.path.basename(f))
            
            # JSON geçici dosyasını sil
            os.remove(json_path)
            
            file_size = os.path.getsize(filepath)
            
            self.db.insert('backups', {
                'filename': filename,
                'filepath': filepath,
                'size': file_size,
                'created_at': datetime.now().isoformat(),
                'description': description
            })
            
            return {
                'success': True,
                'filename': filename,
                'size': file_size
            }
        
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _restore_backup(self, filepath):
        """Yedeği geri yükler"""
        try:
            if not os.path.exists(filepath):
                return {'success': False, 'error': 'Yedek dosyası bulunamadı'}
            
            extract_dir = os.path.join(self.backup_dir, 'temp_restore')
            os.makedirs(extract_dir, exist_ok=True)
            
            with tarfile.open(filepath, 'r:gz') as tar:
                tar.extractall(extract_dir)
            
            # JSON verilerini geri yükle
            for f in os.listdir(extract_dir):
                if f.endswith('.json'):
                    json_path = os.path.join(extract_dir, f)
                    with open(json_path) as jf:
                        data = json.load(jf)
                    self._import_data(data)
            
            shutil.rmtree(extract_dir)
            
            return {'success': True, 'message': 'Yedek geri yüklendi'}
        
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _export_data(self):
        """Veritabanı verilerini JSON olarak dışa aktarır"""
        data = {
            'proxies': [dict(p) for p in self.db.fetch_all("SELECT * FROM proxies")],
            'blacklist': [dict(b) for b in self.db.fetch_all("SELECT * FROM blacklist")],
            'exported_at': datetime.now().isoformat()
        }
        return data
    
    def _import_data(self, data):
        """JSON verilerini veritabanına aktarır"""
        for proxy in data.get('proxies', []):
            existing = self.db.count('proxies', 'id = ?', (proxy['id'],))
            if not existing:
                self.db.insert('proxies', proxy)
        
        for item in data.get('blacklist', []):
            existing = self.db.count('blacklist', 'ip = ?', (item['ip'],))
            if not existing:
                self.db.insert('blacklist', item)
