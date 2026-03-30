/**
 * Yedekleme JavaScript Modülü
 */

document.addEventListener('DOMContentLoaded', () => {
    loadBackups();
});

async function loadBackups() {
    try {
        const res = await fetch('/api/backup/list');
        const backups = await res.json();
        
        renderBackupTable(backups);
    } catch (err) {
        showToast('Yedekler yüklenirken hata oluştu', 'error');
    }
}

function renderBackupTable(backups) {
    const tbody = document.getElementById('backupTableBody');
    if (!tbody) return;
    
    if (backups.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center py-4 text-muted">Yedek bulunamadı</td></tr>';
        return;
    }
    
    let html = '';
    backups.forEach(b => {
        html += `
            <tr>
                <td><code>${b.filename}</code></td>
                <td>${formatSize(b.size)}</td>
                <td>${formatDate(b.created_at)}</td>
                <td>${b.description || '-'}</td>
                <td>
                    <button class="action-btn edit" onclick="downloadBackup(${b.id})" title="İndir">
                        <i class="fas fa-download"></i>
                    </button>
                    <button class="action-btn edit" onclick="restoreBackup(${b.id})" title="Geri Yükle">
                        <i class="fas fa-undo"></i>
                    </button>
                    <button class="action-btn delete" onclick="deleteBackup(${b.id})" title="Sil">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

async function createBackup() {
    const description = prompt('Yedek açıklaması (opsiyonel):') || '';
    
    try {
        const res = await fetch('/api/backup/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ description })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast('Yedek oluşturuldu', 'success');
            loadBackups();
        } else {
            showToast(data.error || 'Yedek oluşturma hatası', 'error');
        }
    } catch (err) {
        showToast('Yedek oluşturulurken hata oluştu', 'error');
    }
}

function downloadBackup(id) {
    window.open(`/api/backup/download/${id}`, '_blank');
}

async function restoreBackup(id) {
    confirmAction('Bu yedek geri yüklensin mi? Mevcut veriler üzerine yazılacak.', async () => {
        try {
            const res = await fetch(`/api/backup/restore/${id}`, {
                method: 'POST'
            });
            
            const data = await res.json();
            
            if (res.ok) {
                showToast('Yedek geri yüklendi', 'success');
                location.reload();
            } else {
                showToast(data.error || 'Geri yükleme hatası', 'error');
            }
        } catch (err) {
            showToast('Geri yükleme sırasında hata oluştu', 'error');
        }
    });
}

async function deleteBackup(id) {
    confirmAction('Bu yedek silinsin mi?', async () => {
        try {
            const res = await fetch(`/api/backup/delete/${id}`, {
                method: 'DELETE'
            });
            
            if (res.ok) {
                showToast('Yedek silindi', 'success');
                loadBackups();
            } else {
                const data = await res.json();
                showToast(data.error || 'Silme hatası', 'error');
            }
        } catch (err) {
            showToast('Silme işlemi sırasında hata oluştu', 'error');
        }
    });
}

async function saveBackupSettings() {
    const enabled = document.getElementById('autoBackupEnabled').checked;
    const interval = parseInt(document.getElementById('backupInterval').value);
    
    try {
        const res = await fetch('/api/backup/auto-backup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled, interval })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast('Ayarlar kaydedildi', 'success');
        } else {
            showToast(data.error || 'Ayar kaydetme hatası', 'error');
        }
    } catch (err) {
        showToast('Ayarlar kaydedilirken hata oluştu', 'error');
    }
}

async function cleanupOldBackups() {
    const days = parseInt(document.getElementById('retentionDays')?.value || 30);
    
    confirmAction(`${days} günden eski yedekler silinsin mi?`, async () => {
        try {
            const res = await fetch('/api/backup/cleanup', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ days })
            });
            
            const data = await res.json();
            
            if (res.ok) {
                showToast(`${data.deleted} eski yedek silindi`, 'success');
                loadBackups();
            } else {
                showToast(data.error || 'Temizleme hatası', 'error');
            }
        } catch (err) {
            showToast('Temizleme sırasında hata oluştu', 'error');
        }
    });
}
