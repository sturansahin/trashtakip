/**
 * Akıllı Belediye – Kimlik Doğrulama Modülü
 * JWT token yönetimi, rol kontrolü, otomatik yönlendirme
 */
const Auth = {
    setTokens(access, refresh) {
        localStorage.setItem('access_token', access);
        localStorage.setItem('refresh_token', refresh);
    },
    getToken() { return localStorage.getItem('access_token'); },
    getRefreshToken() { return localStorage.getItem('refresh_token'); },
    getUser() {
        const u = localStorage.getItem('user_info');
        return u ? JSON.parse(u) : null;
    },
    setUser(user) { localStorage.setItem('user_info', JSON.stringify(user)); },
    getRole() {
        const token = this.getToken();
        if (!token) return null;
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            return payload.role;
        } catch { return null; }
    },
    getUserId() {
        const token = this.getToken();
        if (!token) return null;
        try { return JSON.parse(atob(token.split('.')[1])).sub; } catch { return null; }
    },
    getDriverId() {
        const token = this.getToken();
        if (!token) return null;
        try { return JSON.parse(atob(token.split('.')[1])).driver_id; } catch { return null; }
    },
    isTokenExpired() {
        const token = this.getToken();
        if (!token) return true;
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            return payload.exp * 1000 < Date.now();
        } catch { return true; }
    },
    requireAuth(allowedRoles = []) {
        if (!this.getToken() || this.isTokenExpired()) {
            this.refreshToken().catch(() => {
                window.location.href = '/login.html';
            });
            return false;
        }
        if (allowedRoles.length > 0 && !allowedRoles.includes(this.getRole())) {
            if (this.getRole() === 'driver') {
                window.location.href = '/driver-dashboard.html';
            } else {
                window.location.href = '/index.html';
            }
            return false;
        }
        return true;
    },
    async refreshToken() {
        const refresh = this.getRefreshToken();
        if (!refresh) throw new Error('No refresh token');
        const res = await fetch('/api/auth/refresh', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refresh })
        });
        if (!res.ok) { this.logout(); throw new Error('Refresh failed'); }
        const data = await res.json();
        this.setTokens(data.data.access_token, data.data.refresh_token);
    },
    logout() {
        const token = this.getToken();
        if (token) {
            fetch('/api/auth/logout', {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            }).catch(() => {});
        }
        localStorage.clear();
        window.location.href = '/login.html';
    },
    setupNavbar() {
        const user = this.getUser();
        const role = this.getRole();
        const nameEl = document.getElementById('navbar-user-name');
        const roleEl = document.getElementById('navbar-user-role');
        if (nameEl && user) nameEl.textContent = user.full_name || user.username;
        if (roleEl && role) roleEl.textContent = role.charAt(0).toUpperCase() + role.slice(1);
        // Admin-only menü
        const usersNav = document.getElementById('nav-users');
        if (usersNav && role !== 'admin') usersNav.style.display = 'none';
        // Yönetim – admin/operator
        const mgmtNav = document.getElementById('nav-management');
        if (mgmtNav && !['admin', 'operator'].includes(role)) mgmtNav.style.display = 'none';
        // Çıkış
        const logoutBtn = document.getElementById('btn-logout');
        if (logoutBtn) logoutBtn.addEventListener('click', (e) => { e.preventDefault(); this.logout(); });
    }
};
