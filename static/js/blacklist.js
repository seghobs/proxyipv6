/**
 * Kara Liste JavaScript Modülü
 */

let blacklistPage = 1;

document.addEventListener('DOMContentLoaded', () => {
    loadBlacklist();
});

async function loadBlacklist(page = 1) {
    blacklistPage = page;
    
    const search = document.getElementById('searchIp')?.value || '';
    
    try {
        let url = `/api/blacklist/list?page=${page}&per_page=50`;
        if (search) url += `&search=${encodeURIComponent(search)}`;
        
        const res = await fetch(url);
        const data = await res.json();
        
        renderBlacklistTable(data.items);
        createPagination(
            document.getElementById('pagination'),
            data.page,
            data.pages,
            'loadBlacklist'
        );
    } catch (err) {
        showToast('Kara liste yüklenirken hata oluştu', 'error');
    }
}

function renderBlacklistTable(items) {
    const tbody = document.getElementById('blacklistTableBody');
    if (!tbody) return;
    
    if (items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">Kara liste boş</td></tr>';
        return;
    }
    
    let html = '';
    items.forEach(item => {
        html += `
            <tr>
                <td><input type="checkbox" value="${item.id}"></td>
                <td><code>${item.ip}</code></td>
                <td>${item.reason || '-'}</td>
                <td>${item.added_by || '-'}</td>
                <td>${formatDate(item.added_at)}</td>
                <td>
                    <button class="action-btn delete" onclick="removeFromBlacklist(${item.id})" title="Sil">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

async function addToBlacklist() {
    const ip = document.getElementById('blacklistIp').value.trim();
    const reason = document.getElementById('blacklistReason').value.trim();
    
    if (!ip) {
        showToast('IP adresi gerekli', 'warning');
        return;
    }
    
    try {
        const res = await fetch('/api/blacklist/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ip, reason })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast('IP kara listeye eklendi', 'success');
            closeModal('addBlacklistModal');
            document.getElementById('blacklistIp').value = '';
            document.getElementById('blacklistReason').value = '';
            loadBlacklist(blacklistPage);
        } else {
            showToast(data.error || 'Ekleme hatası', 'error');
        }
    } catch (err) {
        showToast('Ekleme işlemi sırasında hata oluştu', 'error');
    }
}

async function removeFromBlacklist(id) {
    confirmAction('Bu IP kara listeden silinsin mi?', async () => {
        try {
            const res = await fetch(`/api/blacklist/remove/${id}`, {
                method: 'DELETE'
            });
            
            if (res.ok) {
                showToast('IP kara listeden silindi', 'success');
                loadBlacklist(blacklistPage);
            } else {
                const data = await res.json();
                showToast(data.error || 'Silme hatası', 'error');
            }
        } catch (err) {
            showToast('Silme işlemi sırasında hata oluştu', 'error');
        }
    });
}

async function importBlacklist() {
    const text = document.getElementById('importIps').value.trim();
    
    if (!text) {
        showToast('IP listesi gerekli', 'warning');
        return;
    }
    
    const ips = text.split('\n')
        .map(ip => ip.trim())
        .filter(ip => ip.length > 0);
    
    if (ips.length === 0) {
        showToast('Geçerli IP bulunamadı', 'warning');
        return;
    }
    
    try {
        const res = await fetch('/api/blacklist/bulk-add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ips })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            showToast(`${data.added} IP eklendi, ${data.skipped} atlandı`, 'success');
            closeModal('importModal');
            document.getElementById('importIps').value = '';
            loadBlacklist(blacklistPage);
        } else {
            showToast(data.error || 'İçe aktarma hatası', 'error');
        }
    } catch (err) {
        showToast('İçe aktarma sırasında hata oluştu', 'error');
    }
}

async function bulkRemove() {
    const ids = getSelectedIds('blacklistTableBody');
    
    if (ids.length === 0) {
        showToast('Lütfen en az bir öğe seçin', 'warning');
        return;
    }
    
    confirmAction(`${ids.length} öğe silinsin mi?`, async () => {
        try {
            const res = await fetch('/api/blacklist/bulk-remove', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ids })
            });
            
            const data = await res.json();
            
            if (res.ok) {
                showToast(`${data.deleted} öğe silindi`, 'success');
                loadBlacklist(blacklistPage);
            } else {
                showToast(data.error || 'Toplu silme hatası', 'error');
            }
        } catch (err) {
            showToast('Silme işlemi sırasında hata oluştu', 'error');
        }
    });
}

async function exportBlacklist() {
    try {
        const res = await fetch('/api/blacklist/export');
        const data = await res.json();
        
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `blacklist_${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        URL.revokeObjectURL(url);
        
        showToast('Kara liste dışa aktarıldı', 'success');
    } catch (err) {
        showToast('Dışa aktarma sırasında hata oluştu', 'error');
    }
}

function searchBlacklist() {
    loadBlacklist(1);
}

function toggleSelectAll() {
    const selectAll = document.getElementById('selectAll');
    const checkboxes = document.querySelectorAll('#blacklistTableBody input[type="checkbox"]');
    checkboxes.forEach(cb => cb.checked = selectAll.checked);
}
