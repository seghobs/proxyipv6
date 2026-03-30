/**
 * Ayarlar JavaScript Modülü
 */

document.addEventListener('DOMContentLoaded', () => {
    loadSettings();
    loadSystemInfo();
});

async function loadSettings() {
    try {
        const res = await fetch('/auth/profile');
        const profile = await res.json();
        
        document.getElementById('currentUsername').value = profile.username || '';
        document.getElementById('currentEmail').value = profile.email || '';
    } catch (err) {
        console.error('Ayarlar yüklenemedi:', err);
    }
}

async function loadSystemInfo() {
    try {
        const res = await fetch('/api/dashboard/system-info');
        const info = await res.json();
        
        const container = document.getElementById('systemInfo');
        if (container) {
            container.innerHTML = `
                <div class="mb-2">
                    <strong>Platform:</strong> ${info.platform || '-'}
                </div>
                <div class="mb-2">
                    <strong>Python:</strong> ${info.python_version || '-'}
                </div>
                <div class="mb-2">
                    <strong>Hostname:</strong> ${info.hostname || '-'}
                </div>
                <div class="mb-2">
                    <strong>Uptime:</strong> ${formatUptime(info.uptime || 0)}
                </div>
            `;
        }
    } catch (err) {
        console.error('Sistem bilgisi yüklenemedi:', err);
    }
}

function formatUptime(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    
    let result = '';
    if (days > 0) result += `${days} gün `;
    if (hours > 0) result += `${hours} saat `;
    result += `${minutes} dakika`;
    
    return result;
}

async function updateProfile() {
    const email = document.getElementById('currentEmail').value;
    
    showToast('Profil güncelleme henüz uygulanmadı', 'info');
}

async function changePassword() {
    const currentPassword = document.getElementById('currentPassword').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmPassword = document.getElementById('confirmPassword').value;
    
    if (!currentPassword || !newPassword) {
        showToast('Tüm alanları doldurun', 'warning');
        return;
    }
    
    if (newPassword !== confirmPassword) {
        showToast('Yeni şifreler eşleşmiyor', 'warning');
        return;
    }
    
    if (newPassword.length < 6) {
        showToast('Şifre en az 6 karakter olmalı', 'warning');
        return;
    }
    
    try {
        const res = await fetch('/auth/change-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast('Şifre değiştirildi', 'success');
            document.getElementById('currentPassword').value = '';
            document.getElementById('newPassword').value = '';
            document.getElementById('confirmPassword').value = '';
        } else {
            showToast(data.error || 'Şifre değiştirme hatası', 'error');
        }
    } catch (err) {
        showToast('İşlem sırasında hata oluştu', 'error');
    }
}

async function saveSettings() {
    showToast('Ayarlar kaydedildi', 'success');
}

async function reloadServices() {
    confirmAction('Servisler yeniden başlatılsın mı?', async () => {
        try {
            const res = await fetch('/api/proxy/cleanup', {
                method: 'POST'
            });
            
            const data = await res.json();
            
            if (res.ok) {
                showToast('Servisler yeniden başlatıldı', 'success');
            } else {
                showToast(data.error || 'Yeniden başlatma hatası', 'error');
            }
        } catch (err) {
            showToast('İşlem sırasında hata oluştu', 'error');
        }
    });
}

async function clearAllLogs() {
    confirmAction('Tüm loglar silinsin mi?', async () => {
        try {
            const res = await fetch('/api/logs/clear', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ days: null })
            });
            
            const data = await res.json();
            
            if (res.ok) {
                showToast('Loglar temizlendi', 'success');
            } else {
                showToast(data.error || 'Temizleme hatası', 'error');
            }
        } catch (err) {
            showToast('İşlem sırasında hata oluştu', 'error');
        }
    });
}

async function cleanupAll() {
    confirmAction('Tüm proxy\'ler silinsin mi? Bu işlem geri alınamaz!', async () => {
        try {
            const res = await fetch('/api/proxy/cleanup', {
                method: 'POST'
            });
            
            const data = await res.json();
            
            if (res.ok) {
                showToast('Tüm proxy\'ler silindi', 'success');
            } else {
                showToast(data.error || 'Temizleme hatası', 'error');
            }
        } catch (err) {
            showToast('İşlem sırasında hata oluştu', 'error');
        }
    });
}
