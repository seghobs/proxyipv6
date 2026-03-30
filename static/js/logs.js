/**
 * Loglar JavaScript Modülü
 */

let logsPage = 1;

document.addEventListener('DOMContentLoaded', () => {
    loadLogs();
    loadLogStats();
    loadModules();
});

async function loadLogs(page = 1) {
    logsPage = page;
    
    const level = document.getElementById('filterLevel')?.value || '';
    const module = document.getElementById('filterModule')?.value || '';
    const search = document.getElementById('searchLog')?.value || '';
    
    try {
        let url = `/api/logs/list?page=${page}&per_page=50`;
        if (level) url += `&level=${level}`;
        if (module) url += `&module=${module}`;
        if (search) url += `&search=${encodeURIComponent(search)}`;
        
        const res = await fetch(url);
        const data = await res.json();
        
        renderLogTable(data.logs);
        updateLogInfo(data);
        createPagination(
            document.getElementById('pagination'),
            data.page,
            data.pages,
            'loadLogs'
        );
    } catch (err) {
        showToast('Loglar yüklenirken hata oluştu', 'error');
    }
}

function renderLogTable(logs) {
    const tbody = document.getElementById('logTableBody');
    if (!tbody) return;
    
    if (logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">Log bulunamadı</td></tr>';
        return;
    }
    
    let html = '';
    logs.forEach(log => {
        html += `
            <tr>
                <td>${formatDate(log.created_at)}</td>
                <td>${getLevelBadge(log.level)}</td>
                <td><span class="badge bg-secondary">${log.module || '-'}</span></td>
                <td>${escapeHtml(log.message)}</td>
                <td>${log.ip_address || '-'}</td>
                <td>
                    ${log.details ? `<button class="action-btn edit" onclick="viewLogDetail(${log.id})" title="Detay">
                        <i class="fas fa-eye"></i>
                    </button>` : '-'}
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

function updateLogInfo(data) {
    const info = document.getElementById('logInfo');
    if (info) {
        info.textContent = `Toplam ${data.total} log kaydı - Sayfa ${data.page}/${data.pages}`;
    }
}

async function loadLogStats() {
    try {
        const res = await fetch('/api/logs/stats?days=7');
        const data = await res.json();
        
        // Seviye istatistikleri
        let total = 0, errors = 0, warnings = 0, infos = 0;
        
        data.level_stats.forEach(s => {
            total += s.count;
            if (s.level === 'ERROR') errors = s.count;
            if (s.level === 'WARNING') warnings = s.count;
            if (s.level === 'INFO') infos = s.count;
        });
        
        document.getElementById('totalLogs').textContent = total;
        document.getElementById('errorCount').textContent = errors;
        document.getElementById('warningCount').textContent = warnings;
        document.getElementById('infoCount').textContent = infos;
    } catch (err) {
        console.error('Log istatistikleri yüklenemedi:', err);
    }
}

async function loadModules() {
    try {
        const res = await fetch('/api/logs/modules');
        const modules = await res.json();
        
        const select = document.getElementById('filterModule');
        if (select) {
            modules.forEach(m => {
                const option = document.createElement('option');
                option.value = m;
                option.textContent = m;
                select.appendChild(option);
            });
        }
    } catch (err) {
        console.error('Modüller yüklenemedi:', err);
    }
}

async function viewLogDetail(logId) {
    try {
        const res = await fetch(`/api/logs/${logId}`);
        const log = await res.json();
        
        let content = `
            <div class="mb-3">
                <strong>Zaman:</strong> ${formatDate(log.created_at)}
            </div>
            <div class="mb-3">
                <strong>Seviye:</strong> ${getLevelBadge(log.level)}
            </div>
            <div class="mb-3">
                <strong>Modül:</strong> <span class="badge bg-secondary">${log.module || '-'}</span>
            </div>
            <div class="mb-3">
                <strong>IP:</strong> ${log.ip_address || '-'}
            </div>
            <div class="mb-3">
                <strong>Mesaj:</strong><br>
                <code>${escapeHtml(log.message)}</code>
            </div>
        `;
        
        if (log.details) {
            content += `
                <div class="mb-3">
                    <strong>Detaylar:</strong><br>
                    <pre class="bg-dark p-3 rounded"><code>${escapeHtml(JSON.stringify(log.details, null, 2))}</code></pre>
                </div>
            `;
        }
        
        document.getElementById('logDetailContent').innerHTML = content;
        openModal('logDetailModal');
    } catch (err) {
        showToast('Log detayı yüklenirken hata oluştu', 'error');
    }
}

async function exportLogs() {
    const level = document.getElementById('filterLevel')?.value || '';
    const module = document.getElementById('filterModule')?.value || '';
    
    try {
        let url = '/api/logs/export?days=30';
        if (level) url += `&level=${level}`;
        if (module) url += `&module=${module}`;
        
        const res = await fetch(url);
        const data = await res.json();
        
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url2 = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url2;
        a.download = `logs_${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        URL.revokeObjectURL(url2);
        
        showToast('Loglar dışa aktarıldı', 'success');
    } catch (err) {
        showToast('Dışa aktarma sırasında hata oluştu', 'error');
    }
}

async function clearLogs() {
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
                loadLogs();
                loadLogStats();
            } else {
                showToast(data.error || 'Temizleme hatası', 'error');
            }
        } catch (err) {
            showToast('Temizleme sırasında hata oluştu', 'error');
        }
    });
}

// Arama debounce
const debouncedSearch = debounce(() => loadLogs(1), 300);

document.getElementById('searchLog')?.addEventListener('input', debouncedSearch);
