/**
 * Sağlık Kontrolü JavaScript Modülü
 */

let autoCheckRunning = false;

document.addEventListener('DOMContentLoaded', () => {
    loadHealthStatus();
    checkAutoCheckStatus();
});

async function loadHealthStatus() {
    try {
        const res = await fetch('/api/health/status');
        const data = await res.json();
        
        document.getElementById('totalProxies').textContent = data.total;
        document.getElementById('healthyCount').textContent = data.healthy;
        document.getElementById('unhealthyCount').textContent = data.unhealthy;
        document.getElementById('healthPercentage').textContent = data.health_percentage + '%';
        
        loadHealthTable();
    } catch (err) {
        showToast('Sağlık durumu yüklenirken hata oluştu', 'error');
    }
}

async function loadHealthTable() {
    const filter = document.getElementById('filterHealth')?.value || '';
    
    try {
        let url = '/api/proxy/list?per_page=100';
        if (filter) url += `&health_status=${filter}`;
        
        const res = await fetch(url);
        const data = await res.json();
        
        renderHealthTable(data.proxies);
    } catch (err) {
        showToast('Sağlık tablosu yüklenirken hata oluştu', 'error');
    }
}

function renderHealthTable(proxies) {
    const tbody = document.getElementById('healthTableBody');
    if (!tbody) return;
    
    if (proxies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-muted">Proxy bulunamadı</td></tr>';
        return;
    }
    
    let html = '';
    proxies.forEach(p => {
        html += `
            <tr>
                <td><code>${p.id}</code></td>
                <td><code>${p.ipv6}</code></td>
                <td><span class="badge bg-primary">${p.port}</span></td>
                <td>${getHealthBadge(p.health_status)}</td>
                <td>${p.last_health_check ? formatDate(p.last_health_check) : '-'}</td>
                <td>-</td>
                <td>
                    <button class="action-btn edit" onclick="checkSingle('${p.id}')" title="Kontrol Et">
                        <i class="fas fa-heartbeat"></i>
                    </button>
                    <button class="action-btn edit" onclick="viewHistory('${p.id}')" title="Geçmiş">
                        <i class="fas fa-history"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

async function runHealthCheck() {
    showToast('Sağlık kontrolü başlatılıyor...', 'info');
    
    try {
        const res = await fetch('/api/health/check-all', {
            method: 'POST'
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast(
                `Kontrol tamamlandı: ${data.healthy} sağlıklı, ${data.unhealthy} sağlıksız`,
                'success'
            );
            loadHealthStatus();
        } else {
            showToast(data.error || 'Kontrol hatası', 'error');
        }
    } catch (err) {
        showToast('Kontrol sırasında hata oluştu', 'error');
    }
}

async function checkSingle(proxyId) {
    try {
        const res = await fetch(`/api/health/check/${proxyId}`, {
            method: 'POST'
        });
        
        const data = await res.json();
        
        if (res.ok) {
            const status = data.status === 'healthy' ? 'Sağlıklı' : 'Sağlıksız';
            showToast(`${status} - ${data.latency}ms`, data.status === 'healthy' ? 'success' : 'error');
            loadHealthStatus();
        } else {
            showToast(data.error || 'Kontrol hatası', 'error');
        }
    } catch (err) {
        showToast('Kontrol sırasında hata oluştu', 'error');
    }
}

async function toggleAutoCheck() {
    if (autoCheckRunning) {
        await stopAutoCheck();
    } else {
        await startAutoCheck();
    }
}

async function startAutoCheck() {
    try {
        const res = await fetch('/api/health/auto-check/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ interval: 300 })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            autoCheckRunning = true;
            document.getElementById('autoCheckBtn').textContent = 'Otomatik Durdur';
            showToast('Otomatik kontrol başlatıldı', 'success');
        } else {
            showToast(data.error || 'Başlatma hatası', 'error');
        }
    } catch (err) {
        showToast('Başlatma sırasında hata oluştu', 'error');
    }
}

async function stopAutoCheck() {
    try {
        const res = await fetch('/api/health/auto-check/stop', {
            method: 'POST'
        });
        
        const data = await res.json();
        
        if (res.ok) {
            autoCheckRunning = false;
            document.getElementById('autoCheckBtn').textContent = 'Otomatik Başlat';
            showToast('Otomatik kontrol durduruldu', 'info');
        } else {
            showToast(data.error || 'Durdurma hatası', 'error');
        }
    } catch (err) {
        showToast('Durdurma sırasında hata oluştu', 'error');
    }
}

async function checkAutoCheckStatus() {
    try {
        const res = await fetch('/api/health/auto-check/status');
        const data = await res.json();
        
        autoCheckRunning = data.running;
        document.getElementById('autoCheckBtn').textContent = 
            autoCheckRunning ? 'Otomatik Durdur' : 'Otomatik Başlat';
    } catch (err) {
        console.error('Otomatik kontrol durumu alınamadı:', err);
    }
}

async function viewHistory(proxyId) {
    try {
        const res = await fetch(`/api/health/history/${proxyId}?limit=20`);
        const history = await res.json();
        
        let content = '<h6>Son Kontroller</h6>';
        
        if (history.length === 0) {
            content += '<p class="text-muted">Geçmiş kayıt yok</p>';
        } else {
            content += '<table class="table table-sm">';
            content += '<thead><tr><th>Zaman</th><th>Durum</th><th>Gecikme</th></tr></thead>';
            content += '<tbody>';
            
            history.forEach(h => {
                content += `
                    <tr>
                        <td>${formatDate(h.checked_at)}</td>
                        <td>${getHealthBadge(h.status)}</td>
                        <td>${h.latency ? h.latency + 'ms' : '-'}</td>
                    </tr>
                `;
            });
            
            content += '</tbody></table>';
        }
        
        showToast('Geçmiş bilgisi konsola yazdırıldı', 'info');
        console.log('Sağlık Geçmişi:', history);
    } catch (err) {
        showToast('Geçmiş yüklenirken hata oluştu', 'error');
    }
}
