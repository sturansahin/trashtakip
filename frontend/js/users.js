/**
 * Akıllı Belediye – Kullanıcı Yönetimi (Admin Only)
 */
document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['admin'])) return;
    Auth.setupNavbar();
    loadUsers();
});

async function loadUsers() {
    try {
        const role = document.getElementById('filter-role')?.value || '';
        const q = role ? `?role=${role}&per_page=100` : '?per_page=100';
        const res = await api.get(`/users${q}`);
        const tbody = document.getElementById('users-tbody');
        tbody.innerHTML = res.data.users.map(u => `<tr>
            <td>${u.user_id}</td><td>${escapeHtml(u.full_name)}</td><td>${escapeHtml(u.username)}</td>
            <td><span class="role-badge ${u.role}">${getRoleText(u.role)}</span></td>
            <td><span class="status-badge ${u.is_active ? 'active' : 'broken'}">${u.is_active ? 'Aktif' : 'Pasif'}</span></td>
            <td>
                <button class="btn-sm-icon" onclick="editUser(${u.user_id})" title="Düzenle" aria-label="Düzenle"><i data-lucide="edit-3"></i></button>
                <button class="btn-sm-icon" onclick="resetPassword(${u.user_id})" title="Şifre sıfırla" aria-label="Şifre sıfırla"><i data-lucide="key-round"></i></button>
                <button class="btn-sm-icon danger" onclick="deleteUser(${u.user_id})" title="Sil" aria-label="Sil"><i data-lucide="trash-2"></i></button>
            </td>
        </tr>`).join('');
        UI.refreshIcons(tbody);
    } catch (e) { showToast(e.message, 'error'); }
}

async function saveUser() {
    const data = {
        username: document.getElementById('user-username').value,
        full_name: document.getElementById('user-fullname').value,
        email: document.getElementById('user-email').value,
        role: document.getElementById('user-role').value
    };
    const id = document.getElementById('user-id').value;
    const password = document.getElementById('user-password')?.value;
    if (!id && password) data.password = password;
    const driverId = document.getElementById('user-driver-id')?.value;
    if (data.role === 'driver' && driverId) data.driver_id = parseInt(driverId);
    try {
        if (id) { await api.put(`/users/${id}`, data); showToast('Kullanıcı güncellendi'); }
        else { await api.post('/users', data); showToast('Kullanıcı oluşturuldu'); }
        resetUserForm(); loadUsers();
    } catch (e) { showToast(e.message, 'error'); }
}

async function editUser(id) {
    const res = await api.get(`/users?per_page=100`);
    const user = res.data.users.find(u => u.user_id === id);
    if (!user) return;
    document.getElementById('user-id').value = user.user_id;
    document.getElementById('user-username').value = user.username;
    document.getElementById('user-fullname').value = user.full_name;
    document.getElementById('user-email').value = user.email || '';
    document.getElementById('user-role').value = user.role;
}

async function deleteUser(id) {
    if (!confirm('Kullanıcıyı silmek istiyor musunuz?')) return;
    try { await api.delete(`/users/${id}`); showToast('Kullanıcı silindi'); loadUsers(); }
    catch (e) { showToast(e.message, 'error'); }
}

async function resetPassword(id) {
    const pwd = prompt('Yeni şifre:');
    if (!pwd) return;
    try { await api.post(`/users/${id}/reset-password`, { new_password: pwd }); showToast('Şifre sıfırlandı'); }
    catch (e) { showToast(e.message, 'error'); }
}

function resetUserForm() {
    ['user-id','user-username','user-fullname','user-email','user-password'].forEach(id => {
        const el = document.getElementById(id); if (el) el.value = '';
    });
}

function filterUsers() { loadUsers(); }

function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, ch => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    }[ch]));
}
