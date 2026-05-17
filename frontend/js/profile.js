/**
 * Akıllı Belediye – Profil Sayfası
 */
document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth()) return;
    Auth.setupNavbar();
    loadProfile();
    loadLoginHistory();
});
async function loadProfile() {
    try {
        const res = await api.get('/reports/dashboard/stats'); // profile endpoint yoksa user info kullan
        const user = Auth.getUser();
        if (user) {
            setText('profile-name', user.full_name);
            setText('profile-role', getRoleText(Auth.getRole()));
            const roleEl = document.getElementById('profile-role');
            if (roleEl) roleEl.className = `role-badge ${Auth.getRole()}`;
            document.getElementById('profile-fullname').value = user.full_name || '';
            document.getElementById('profile-email').value = user.email || '';
        }
    } catch {}
}
async function updateProfile() {
    const data = {
        full_name: document.getElementById('profile-fullname').value,
        email: document.getElementById('profile-email').value
    };
    try { await api.put('/profile', data); showToast('Profil güncellendi'); Auth.setUser({...Auth.getUser(), ...data}); }
    catch(e) { showToast(e.message, 'error'); }
}
async function changePassword() {
    const cur = document.getElementById('pwd-current').value;
    const nw = document.getElementById('pwd-new').value;
    const cf = document.getElementById('pwd-confirm').value;
    if (!cur || !nw || !cf) { showToast('Tüm alanları doldurun', 'warning'); return; }
    if (nw !== cf) { showToast('Yeni şifreler eşleşmiyor', 'error'); return; }
    try {
        await api.post('/auth/change-password', { current_password: cur, new_password: nw, confirm_password: cf });
        showToast('Şifre değiştirildi! Yeniden giriş yapın.');
        setTimeout(() => Auth.logout(), 2000);
    } catch(e) { showToast(e.message, 'error'); }
}
async function loadLoginHistory() {
    try {
        const uid = Auth.getUserId();
        const res = await api.get(`/users/${uid}/login-history?per_page=10`);
        const list = document.getElementById('login-history-list');
        if (!list || !res.data?.history) return;
        list.innerHTML = res.data.history.map(h => `<div class="login-history-row">
            <span>${formatDateTime(h.logged_at)}</span>
            <span><span class="status-badge ${h.success ? 'completed' : 'cancelled'}">${h.success ? 'Başarılı' : 'Başarısız'}</span> ${h.ip_address || ''}</span>
        </div>`).join('');
    } catch {}
}
function setText(id, t) { const e = document.getElementById(id); if(e) e.textContent = t; }
