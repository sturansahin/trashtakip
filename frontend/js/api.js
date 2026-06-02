/**
 * Akıllı Belediye – API İletişim Katmanı
 * Merkezi fetch wrapper, otomatik Bearer token, 401 retry
 */
const API_BASE = '/api';

const api = {
    async request(method, endpoint, data = null) {
        const headers = { 'Content-Type': 'application/json' };
        const token = Auth.getToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;
        const opts = { method, headers };
        if (data) opts.body = JSON.stringify(data);
        let res = await fetch(`${API_BASE}${endpoint}`, opts);
        // Token expired → refresh ve tekrar dene
        if (res.status === 401 && Auth.getRefreshToken()) {
            try {
                await Auth.refreshToken();
                headers['Authorization'] = `Bearer ${Auth.getToken()}`;
                opts.headers = headers;
                res = await fetch(`${API_BASE}${endpoint}`, opts);
            } catch { Auth.logout(); return; }
        }
        const json = await res.json();
        if (!res.ok) {
            const msg = json.error?.message || json.message || 'İşlem başarısız';
            throw { status: res.status, message: msg, code: json.error?.code };
        }
        return json;
    },
    get: (ep) => api.request('GET', ep),
    post: (ep, d) => api.request('POST', ep, d),
    put: (ep, d) => api.request('PUT', ep, d),
    delete: (ep) => api.request('DELETE', ep)
};

function showToast(message, type = 'success') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container';
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = `toast-item ${type}`;
    const indicator = document.createElement('span');
    indicator.className = 'toast-indicator';
    const text = document.createElement('span');
    text.textContent = message;
    toast.append(indicator, text);
    container.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 4000);
}

/* Format helpers */
function formatDate(dateStr) {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' });
}
function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleString('tr-TR');
}
function formatWeight(kg) {
    if (kg >= 1000) return (kg / 1000).toFixed(1) + ' ton';
    return kg.toFixed(0) + ' kg';
}
function getStatusText(status) {
    const driverMap = { available: 'Müsait', busy: 'Seferde', inactive: 'Pasif' };
    if (driverMap[status]) return driverMap[status];
    const map = { active: 'Aktif', idle: 'Boşta', maintenance: 'Bakımda', broken: 'Arızalı',
        pending: 'Bekliyor', in_progress: 'Devam Ediyor', completed: 'Tamamlandı', cancelled: 'İptal' };
    return map[status] || status;
}
function getRoleText(role) {
    const map = { admin: 'Admin', operator: 'Operatör', driver: 'Şoför', viewer: 'İzleyici' };
    return map[role] || role;
}
