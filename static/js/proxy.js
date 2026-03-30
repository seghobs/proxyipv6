/**
 * Proxy Yönetimi JavaScript Modülü
 */

let proxyPage = 1;
let proxyPerPage = 50;

document.addEventListener('DOMContentLoaded', () => {
    loadProxies();
});

async function loadProxies(page = 1) {
    proxyPage = page;
    
    const type = document.getElementById('filterType')?.value || '';
    const status = document.getElementById('filterStatus')?.value || '';
    
    try {
        let url = `/api/proxy/list?page=${page}&per_page=${proxyPerPage}`;
        if (type) url += `&type=${type}`;
        if (status) url += `&status=${status}`;
        
        const res = await fetch(url);
        const data = await res.json();
        
        renderProxyTable(data.proxies);
        createPagination(
            document.getElementById('pagination'),
            data.page,
            data.pages,
            'loadProxies'
        );
    } catch (err) {
        showToast('Proxy listesi yüklenirken hata oluştu', 'error');
    }
}

function renderProxyTable(proxies) {
    const tbody = document.getElementById('proxyTableBody');
    if (!tbody) return;
    
    if (proxies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center py-4 text-muted">Proxy bulunamadı</td></tr>';
        return;
    }
    
    let html = '';
    proxies.forEach(p => {
        html += `
            <tr>
                <td><input type="checkbox" value="${p.id}"></td>
                <td><code>${p.id}</code></td>
                <td><code>${p.ipv6}</code></td>
                <td><span class="badge bg-primary">${p.port}</span></td>
                <td><span class="badge bg-info">${p.type}</span></td>
                <td>${getStatusBadge(p.status)}</td>
                <td>${getHealthBadge(p.health_status)}</td>
                <td>
                    <button class="action-btn edit" onclick="copyProxy('${p.ipv6}:${p.port}')" title="Kopyala">
                        <i class="fas fa-copy"></i>
                    </button>
                    <button class="action-btn edit" onclick="toggleProxy('${p.id}')" title="Durum Değiştir">
                        <i class="fas fa-${p.status === 'active' ? 'pause' : 'play'}"></i>
                    </button>
                    <button class="action-btn delete" onclick="deleteProxy('${p.id}')" title="Sil">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

async function generateProxies() {
    const count = parseInt(document.getElementById('proxyCount').value);
    const portStart = parseInt(document.getElementById('portStart').value);
    const type = document.getElementById('proxyType').value;
    const subnetIndex = parseInt(document.getElementById('subnetIndex').value);
    const auth = document.getElementById('enableAuth').checked;
    const username = document.getElementById('proxyUsername') ? document.getElementById('proxyUsername').value : '';
    const password = document.getElementById('proxyPassword') ? document.getElementById('proxyPassword').value : '';
    
    try {
        const payload = {
            count,
            port_start: portStart,
            type,
            subnet_index: subnetIndex,
            auth
        };
        
        if (auth) {
            payload.username = username;
            payload.password = password;
        }

        const res = await fetch('/api/proxy/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast(`${data.count} proxy oluşturuldu`, 'success');
            closeModal('generateModal');
            loadProxies();
        } else {
            showToast(data.error || 'Proxy oluşturma hatası', 'error');
        }
    } catch (err) {
        showToast('Proxy oluşturulurken hata oluştu', 'error');
    }
}

function copyProxy(proxy) {
    navigator.clipboard.writeText(proxy);
    showToast('Kopyalandı: ' + proxy, 'success');
}

async function toggleProxy(id) {
    try {
        const res = await fetch(`/api/proxy/${id}/toggle`, {
            method: 'POST'
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast('Proxy durumu değiştirildi', 'success');
            loadProxies(proxyPage);
        } else {
            showToast(data.error || 'Hata oluştu', 'error');
        }
    } catch (err) {
        showToast('İşlem yapılırken hata oluştu', 'error');
    }
}

async function deleteProxy(id) {
    confirmAction('Bu proxy silinsin mi?', async () => {
        try {
            const res = await fetch(`/api/proxy/${id}`, {
                method: 'DELETE'
            });
            
            if (res.ok) {
                showToast('Proxy silindi', 'success');
                loadProxies(proxyPage);
            } else {
                const data = await res.json();
                showToast(data.error || 'Silme hatası', 'error');
            }
        } catch (err) {
            showToast('Silme işlemi sırasında hata oluştu', 'error');
        }
    });
}

async function bulkDelete() {
    const ids = getSelectedIds('proxyTableBody');
    
    if (ids.length === 0) {
        showToast('Lütfen en az bir proxy seçin', 'warning');
        return;
    }
    
    confirmAction(`${ids.length} proxy silinsin mi?`, async () => {
        try {
            const res = await fetch('/api/proxy/bulk-delete', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ids })
            });
            
            const data = await res.json();
            
            if (res.ok) {
                showToast(`${data.deleted} proxy silindi`, 'success');
                loadProxies(proxyPage);
            } else {
                showToast(data.error || 'Toplu silme hatası', 'error');
            }
        } catch (err) {
            showToast('Silme işlemi sırasında hata oluştu', 'error');
        }
    });
}

async function runSpeedTest() {
    showToast('Hız testi başlatılıyor...', 'info');
    
    try {
        const res = await fetch('/api/speedtest/run', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ max_workers: 5 })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            const summary = data.summary;
            showToast(
                `Test tamamlandı: ${summary.successful}/${summary.total} başarılı, Ortalama: ${summary.avg_latency}ms`,
                'success'
            );
        } else {
            showToast(data.error || 'Hız testi hatası', 'error');
        }
    } catch (err) {
        showToast('Hız testi sırasında hata oluştu', 'error');
    }
}

function toggleSelectAll() {
    const selectAll = document.getElementById('selectAll');
    const checkboxes = document.querySelectorAll('#proxyTableBody input[type="checkbox"]');
    checkboxes.forEach(cb => cb.checked = selectAll.checked);
}
