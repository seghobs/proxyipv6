/**
 * Raporlar JavaScript Modülü
 */

document.addEventListener('DOMContentLoaded', () => {
    loadReports();
});

async function loadReports() {
    const days = document.getElementById('reportPeriod')?.value || 7;
    
    loadOverview(days);
    loadTraffic(days);
    loadPerformance(days);
    loadHealth(days);
}

async function loadOverview(days) {
    try {
        const res = await fetch(`/api/reports/overview`);
        const data = await res.json();
        
        // Proxy dağılımı
        const distContainer = document.getElementById('proxyDistribution');
        if (distContainer) {
            const types = data.proxies.by_type || {};
            let html = '<ul class="list-group list-group-flush">';
            
            for (const [type, count] of Object.entries(types)) {
                html += `
                    <li class="list-group-item d-flex justify-content-between align-items-center">
                        <span class="badge bg-info">${type}</span>
                        <span>${count}</span>
                    </li>
                `;
            }
            
            html += '</ul>';
            distContainer.innerHTML = html;
        }
        
        // Özet istatistikler
        const summaryContainer = document.getElementById('summaryStats');
        if (summaryContainer) {
            summaryContainer.innerHTML = `
                <div class="col-md-3">
                    <div class="text-center">
                        <div class="h3 text-accent">${data.proxies.total}</div>
                        <div class="text-muted small">Toplam Proxy</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="text-center">
                        <div class="h3 text-success">${data.proxies.active}</div>
                        <div class="text-muted small">Aktif</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="text-center">
                        <div class="h3 text-warning">${data.blacklist}</div>
                        <div class="text-muted small">Kara Liste</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="text-center">
                        <div class="h3 text-info">${data.backups}</div>
                        <div class="text-muted small">Yedek</div>
                    </div>
                </div>
            `;
        }
    } catch (err) {
        console.error('Genel bakış yüklenemedi:', err);
    }
}

async function loadTraffic(days) {
    try {
        const res = await fetch(`/api/reports/traffic?days=${days}`);
        const data = await res.json();
        
        const container = document.getElementById('trafficStats');
        if (!container) return;
        
        if (data.stats.length === 0) {
            container.innerHTML = '<div class="text-center py-4 text-muted">Trafik verisi yok</div>';
            return;
        }
        
        // Günlük özet
        const dailySummary = {};
        data.stats.forEach(s => {
            if (!dailySummary[s.date]) {
                dailySummary[s.date] = { requests: 0, bytes_in: 0 };
            }
            dailySummary[s.date].requests += s.total_requests || 0;
            dailySummary[s.date].bytes_in += s.total_bytes_in || 0;
        });
        
        let html = '<table class="table table-hover">';
        html += '<thead><tr><th>Tarih</th><th>İstekler</th><th>Veri</th></tr></thead>';
        html += '<tbody>';
        
        for (const [date, stats] of Object.entries(dailySummary)) {
            html += `
                <tr>
                    <td>${date}</td>
                    <td>${formatNumber(stats.requests)}</td>
                    <td>${formatSize(stats.bytes_in)}</td>
                </tr>
            `;
        }
        
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (err) {
        console.error('Trafik yüklenemedi:', err);
    }
}

async function loadPerformance(days) {
    try {
        const res = await fetch(`/api/reports/performance?days=${days}`);
        const data = await res.json();
        
        const container = document.getElementById('performanceStats');
        if (!container) return;
        
        if (data.performance.length === 0) {
            container.innerHTML = '<div class="text-center py-4 text-muted">Performans verisi yok</div>';
            return;
        }
        
        let html = '<table class="table table-hover">';
        html += '<thead><tr><th>Proxy</th><th>Test Sayısı</th><th>Ort. Gecikme</th><th>Min</th><th>Max</th><th>Hata</th></tr></thead>';
        html += '<tbody>';
        
        data.performance.forEach(p => {
            html += `
                <tr>
                    <td><code>${p.proxy_id}</code></td>
                    <td>${p.test_count}</td>
                    <td>${p.avg_latency ? p.avg_latency.toFixed(2) + 'ms' : '-'}</td>
                    <td>${p.min_latency ? p.min_latency.toFixed(2) + 'ms' : '-'}</td>
                    <td>${p.max_latency ? p.max_latency.toFixed(2) + 'ms' : '-'}</td>
                    <td>${p.error_count}</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (err) {
        console.error('Performans yüklenemedi:', err);
    }
}

async function loadHealth(days) {
    try {
        const res = await fetch(`/api/reports/health?days=${days}`);
        const data = await res.json();
        
        const container = document.getElementById('healthStats');
        if (!container) return;
        
        if (data.health_stats.length === 0) {
            container.innerHTML = '<div class="text-center py-4 text-muted">Sağlık verisi yok</div>';
            return;
        }
        
        let html = '<h6>Sağlık Kontrolü İstatistikleri</h6>';
        html += '<table class="table table-hover">';
        html += '<thead><tr><th>Proxy</th><th>Kontrol Sayısı</th><th>Sağlıklı</th><th>Ort. Gecikme</th></tr></thead>';
        html += '<tbody>';
        
        data.health_stats.forEach(h => {
            const healthRate = h.check_count > 0 
                ? ((h.healthy_count / h.check_count) * 100).toFixed(1) 
                : 0;
            
            html += `
                <tr>
                    <td><code>${h.proxy_id}</code></td>
                    <td>${h.check_count}</td>
                    <td>${healthRate}%</td>
                    <td>${h.avg_latency ? h.avg_latency.toFixed(2) + 'ms' : '-'}</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        
        // Sorunlu proxy'ler
        if (data.problematic_proxies.length > 0) {
            html += '<h6 class="mt-4">Sorunlu Proxy\'ler</h6>';
            html += '<table class="table table-hover">';
            html += '<thead><tr><th>Proxy</th><th>Başarısız Kontrol</th></tr></thead>';
            html += '<tbody>';
            
            data.problematic_proxies.forEach(p => {
                html += `
                    <tr>
                        <td><code>${p.proxy_id}</code></td>
                        <td><span class="text-danger">${p.fail_count}</span></td>
                    </tr>
                `;
            });
            
            html += '</tbody></table>';
        }
        
        container.innerHTML = html;
    } catch (err) {
        console.error('Sağlık yüklenemedi:', err);
    }
}

async function exportReport() {
    const days = document.getElementById('reportPeriod')?.value || 30;
    
    try {
        const res = await fetch(`/api/reports/export/overview?days=${days}`);
        const data = await res.json();
        
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `report_${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        URL.revokeObjectURL(url);
        
        showToast('Rapor dışa aktarıldı', 'success');
    } catch (err) {
        showToast('Dışa aktarma sırasında hata oluştu', 'error');
    }
}
