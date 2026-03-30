/**
 * IPv6 Proxy Manager - Ortak JavaScript Modülü
 */

let csrfToken = '';

// Toast bildirimi
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    
    const toast = document.createElement('div');
    toast.className = 'toast';
    
    let icon = '';
    switch (type) {
        case 'success':
            icon = '<i class="fas fa-check-circle text-success"></i>';
            break;
        case 'error':
            icon = '<i class="fas fa-times-circle text-danger"></i>';
            break;
        case 'warning':
            icon = '<i class="fas fa-exclamation-triangle text-warning"></i>';
            break;
        default:
            icon = '<i class="fas fa-info-circle text-info"></i>';
    }
    
    toast.innerHTML = `${icon} <span class="ms-2">${message}</span>`;
    container.appendChild(toast);
    
    setTimeout(() => toast.remove(), 3000);
}

// Modal açma
function openModal(id) {
    const modal = document.getElementById(id);
    if (modal) {
        new bootstrap.Modal(modal).show();
    }
}

// Modal kapama
function closeModal(id) {
    const modal = document.getElementById(id);
    if (modal) {
        const bsModal = bootstrap.Modal.getInstance(modal);
        if (bsModal) bsModal.hide();
    }
}

// Çıkış yapma
async function logout() {
    try {
        await fetch('/auth/logout', { method: 'POST' });
        window.location.href = '/auth/login';
    } catch (err) {
        showToast('Çıkış yapılırken hata oluştu', 'error');
    }
}

// Tarih biçimlendirme
function formatDate(dateString) {
    if (!dateString) return '-';
    const date = new Date(dateString);
    return date.toLocaleDateString('tr-TR', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Dosya boyutu biçimlendirme
function formatSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Sayı biçimlendirme
function formatNumber(num) {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
}

// Seviye badge'i
function getLevelBadge(level) {
    const badges = {
        'ERROR': '<span class="badge bg-danger">HATA</span>',
        'WARNING': '<span class="badge bg-warning">UYARI</span>',
        'INFO': '<span class="badge bg-info">BİLGİ</span>',
        'DEBUG': '<span class="badge bg-secondary">DEBUG</span>'
    };
    return badges[level] || `<span class="badge bg-secondary">${level}</span>`;
}

// Durum badge'i
function getStatusBadge(status) {
    if (status === 'active') {
        return '<span class="badge-status badge-active">Aktif</span>';
    }
    return '<span class="badge-status badge-stopped">Durdurulmuş</span>';
}

// Sağlık badge'i
function getHealthBadge(status) {
    const badges = {
        'healthy': '<span class="badge-status badge-healthy">Sağlıklı</span>',
        'unhealthy': '<span class="badge-status badge-unhealthy">Sağlıksız</span>',
        'unknown': '<span class="badge-status badge-unknown">Bilinmiyor</span>'
    };
    return badges[status] || badges['unknown'];
}

// Sayfalama oluşturma
function createPagination(container, currentPage, totalPages, onPageChange) {
    if (!container || totalPages <= 1) {
        if (container) container.innerHTML = '';
        return;
    }
    
    let html = '<ul class="pagination pagination-sm">';
    html += `<li class="page-item ${currentPage === 1 ? 'disabled' : ''}">
        <a class="page-link" href="#" onclick="event.preventDefault(); ${onPageChange}(${currentPage - 1})">
            <i class="fas fa-chevron-left"></i>
        </a>
    </li>`;
    
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);
    
    if (startPage > 1) {
        html += `<li class="page-item"><a class="page-link" href="#" onclick="event.preventDefault(); ${onPageChange}(1)">1</a></li>`;
        if (startPage > 2) html += '<li class="page-item disabled"><span class="page-link">...</span></li>';
    }
    
    for (let i = startPage; i <= endPage; i++) {
        html += `<li class="page-item ${i === currentPage ? 'active' : ''}">
            <a class="page-link" href="#" onclick="event.preventDefault(); ${onPageChange}(${i})">${i}</a>
        </li>`;
    }
    
    if (endPage < totalPages) {
        if (endPage < totalPages - 1) html += '<li class="page-item disabled"><span class="page-link">...</span></li>';
        html += `<li class="page-item"><a class="page-link" href="#" onclick="event.preventDefault(); ${onPageChange}(${totalPages})">${totalPages}</a></li>`;
    }
    
    html += `<li class="page-item ${currentPage === totalPages ? 'disabled' : ''}">
        <a class="page-link" href="#" onclick="event.preventDefault(); ${onPageChange}(${currentPage + 1})">
            <i class="fas fa-chevron-right"></i>
        </a>
    </li>`;
    html += '</ul>';
    container.innerHTML = html;
}

// Checkbox seçimi
function getSelectedIds(tableBodyId) {
    const checkboxes = document.querySelectorAll(`#${tableBodyId} input[type="checkbox"]:checked`);
    return Array.from(checkboxes).map(cb => cb.value);
}

function toggleSelectAll() {
    const selectAll = document.getElementById('selectAll');
    const checkboxes = document.querySelectorAll('tbody input[type="checkbox"]');
    checkboxes.forEach(cb => cb.checked = selectAll.checked);
}

// Confirm dialog
function confirmAction(message, callback) {
    if (confirm(message)) callback();
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Debounce
function debounce(func, wait) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

// ============================================
// MOBIL SIDEBAR YONETIMI
// ============================================

function openSidebar() {
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');
    if (sidebar) {
        sidebar.classList.add('open');
    }
    if (overlay) {
        overlay.classList.add('active');
    }
    document.body.style.overflow = 'hidden';
}

function closeSidebar() {
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');
    if (sidebar) {
        sidebar.classList.remove('open');
    }
    if (overlay) {
        overlay.classList.remove('active');
    }
    document.body.style.overflow = '';
}

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (sidebar && sidebar.classList.contains('open')) {
        closeSidebar();
    } else {
        openSidebar();
    }
}

// ESC tusu ile sidebar kapat
document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        closeSidebar();
    }
});

// Sidebar icerisinde link tiklandiginda mobilde sidebar kapat
document.addEventListener('DOMContentLoaded', function() {
    const sidebarLinks = document.querySelectorAll('.sidebar-nav .nav-link');
    sidebarLinks.forEach(function(link) {
        link.addEventListener('click', function() {
            if (window.innerWidth <= 768) {
                closeSidebar();
            }
        });
    });
});

// Pencere genisletildiginde sidebar'i sifirla
window.addEventListener('resize', debounce(function() {
    if (window.innerWidth > 768) {
        closeSidebar();
    }
}, 200));

