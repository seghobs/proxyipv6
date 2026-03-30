/**
 * Dashboard JavaScript Modülü
 */

let currentPage = 1;

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});

async function loadDashboard() {
    try {
        // İstatistikleri yükle
        const statsRes = await fetch('/api/dashboard/stats');
        const stats = await statsRes.json();
        
        updateStatCards(stats);
        updateIPv6Status(stats.ipv6);
        loadNotifications();
        loadRecentActivity();
    } catch (err) {
        showToast('Dashboard yüklenirken hata oluştu', 'error');
    }
}

function updateStatCards(stats) {
    const totalEl = document.querySelector('#stat-total .stat-value');
    const activeEl = document.querySelector('#stat-active .stat-value');
    const healthyEl = document.querySelector('#stat-healthy .stat-value');
    const requestsEl = document.querySelector('#stat-requests .stat-value');
    
    if (totalEl) totalEl.textContent = stats.proxies.total;
    if (activeEl) activeEl.textContent = stats.proxies.active;
    if (healthyEl) healthyEl.textContent = stats.proxies.healthy;
    if (requestsEl) requestsEl.textContent = formatNumber(stats.traffic.requests);
}

function updateIPv6Status(ipv6) {
    const container = document.getElementById('ipv6-status');
    if (!container) return;
    
    if (ipv6.enabled) {
        container.innerHTML = `
            <div class="d-flex align-items-center mb-3">
                <span style="width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:8px;background:var(--success)"></span>
                <span>IPv6 Aktif</span>
            </div>
            ${ipv6.address ? `<p class="mb-1"><strong>IP:</strong> <code>${ipv6.address}</code></p>` : ''}
            ${ipv6.prefix ? `<p class="mb-1"><strong>Prefix:</strong> /${ipv6.prefix}</p>` : ''}
            <button class="btn btn-accent btn-sm mt-3" onclick="refreshIPv6()">
                <i class="fas fa-sync"></i> Yeniden Tespit Et
            </button>
        `;
    } else {
        container.innerHTML = `
            <div class="d-flex align-items-center mb-3">
                <span style="width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:8px;background:var(--danger)"></span>
                <span>IPv6 Bulunamadı</span>
            </div>
            <p class="text-muted small">IPv6 desteği bulunamadı. Lütfen sistem yapılandırmanızı kontrol edin.</p>
            <button class="btn btn-accent btn-sm mt-3" onclick="refreshIPv6()">
                <i class="fas fa-sync"></i> Yeniden Tespit Et
            </button>
        `;
    }
}

async function loadNotifications() {
    try {
        const res = await fetch('/api/dashboard/notifications');
        const notifications = await res.json();
        
        const container = document.getElementById('notifications');
        if (!container) return;
        
        if (notifications.length === 0) {
            container.innerHTML = '<div class="text-center py-4 text-muted">Bildirim yok</div>';
            return;
        }
        
        let html = '';
        notifications.forEach(n => {
            const icon = n.type === 'warning' ? 'exclamation-triangle' : 'info-circle';
            const color = n.type === 'warning' ? 'warning' : 'info';
            html += `
                <div class="alert alert-${color} d-flex align-items-center" role="alert">
                    <i class="fas fa-${icon} me-2"></i>
                    <span>${n.message}</span>
                </div>
            `;
        });
        
        container.innerHTML = html;
    } catch (err) {
        console.error('Bildirimler yüklenemedi:', err);
    }
}

async function loadRecentActivity() {
    try {
        const res = await fetch('/api/dashboard/recent-activity?limit=10');
        const activities = await res.json();
        
        const tbody = document.getElementById('recent-activity');
        if (!tbody) return;
        
        if (activities.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center py-4 text-muted">Aktivite yok</td></tr>';
            return;
        }
        
        let html = '';
        activities.forEach(a => {
            html += `
                <tr>
                    <td>${formatDate(a.created_at)}</td>
                    <td>${getLevelBadge(a.level)}</td>
                    <td><span class="badge bg-secondary">${a.module || '-'}</span></td>
                    <td>${escapeHtml(a.message)}</td>
                </tr>
            `;
        });
        
        tbody.innerHTML = html;
    } catch (err) {
        console.error('Aktiviteler yüklenemedi:', err);
    }
}

async function refreshIPv6() {
    try {
        const res = await fetch('/api/ipv6/detect?force=true');
        const data = await res.json();
        updateIPv6Status({
            enabled: data.has_ipv6,
            address: data.addresses?.[0]?.address || '',
            prefix: data.prefix_length || ''
        });
        showToast('IPv6 durumu güncellendi', 'success');
    } catch (err) {
        showToast('IPv6 tespiti yapılırken hata oluştu', 'error');
    }
}

function onStatsUpdate(data) {
    // WebSocket üzerinden gelen güncellemeler
    const totalEl = document.querySelector('#stat-total .stat-value');
    const activeEl = document.querySelector('#stat-active .stat-value');
    
    if (totalEl && data.proxies) totalEl.textContent = data.proxies.total;
    if (activeEl && data.proxies) activeEl.textContent = data.proxies.active;
}
