/**
 * Akıllı Belediye - Yönetim Paneli
 */
let currentTab = 'trucks';

document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['admin', 'operator'])) return;
    Auth.setupNavbar();
    setupAssignmentDate();
    switchTab('trucks');
});

function switchTab(tab) {
    currentTab = tab;
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
    document.querySelectorAll('.tab-content').forEach(c => c.style.display = c.id === `tab-${tab}` ? 'block' : 'none');
    loadTabData(tab);
}

async function loadTabData(tab) {
    try {
        if (tab === 'trucks') await loadTrucks();
        else if (tab === 'drivers') await loadDrivers();
        else if (tab === 'routes') await loadRoutes();
        else if (tab === 'assignments') await loadAssignments();
    } catch (e) { showToast(e.message, 'error'); }
}

function setupAssignmentDate() {
    const input = document.getElementById('assign-date');
    if (!input) return;
    if (!input.value) input.value = todayValue();
    input.addEventListener('change', () => {
        if (currentTab === 'assignments') populateAssignmentDropdowns();
    });
}

// === TRUCKS ===
async function loadTrucks() {
    const res = await api.get('/trucks?per_page=100');
    const tbody = document.getElementById('trucks-tbody');
    tbody.innerHTML = res.data.trucks.map(t => `<tr>
        <td>${t.truck_id}</td><td>${escapeHtml(t.plate)}</td><td>${escapeHtml(t.model)}</td>
        <td>${formatWeight(t.capacity)}</td>
        <td><span class="status-badge ${t.status}">${getStatusText(t.status)}</span></td>
        <td>
            <button class="btn-sm-icon" onclick="editTruck(${t.truck_id})" title="Düzenle" aria-label="Düzenle"><i data-lucide="edit-3"></i></button>
            ${Auth.getRole()==='admin' ? `<button class="btn-sm-icon danger" onclick="deleteTruck(${t.truck_id})" title="Sil" aria-label="Sil"><i data-lucide="trash-2"></i></button>` : ''}
        </td>
    </tr>`).join('');
    UI.refreshIcons(tbody);
}

async function saveTruck() {
    const data = {
        plate: document.getElementById('truck-plate').value,
        model: document.getElementById('truck-model').value,
        capacity: parseInt(document.getElementById('truck-capacity').value),
        status: document.getElementById('truck-status').value
    };
    const id = document.getElementById('truck-id').value;
    if (id) { await api.put(`/trucks/${id}`, data); showToast('Kamyon güncellendi'); }
    else { await api.post('/trucks', data); showToast('Kamyon eklendi'); }
    resetForm('truck');
    await loadTrucks();
}

async function editTruck(id) {
    const res = await api.get(`/trucks/${id}`);
    const t = res.data;
    document.getElementById('truck-id').value = t.truck_id;
    document.getElementById('truck-plate').value = t.plate;
    document.getElementById('truck-model').value = t.model;
    document.getElementById('truck-capacity').value = t.capacity;
    document.getElementById('truck-status').value = t.status;
}

async function deleteTruck(id) {
    if (!confirm('Bu kamyonu silmek istediğinize emin misiniz?')) return;
    try { await api.delete(`/trucks/${id}`); showToast('Kamyon silindi'); await loadTrucks(); }
    catch (e) { showToast(e.message, 'error'); }
}

// === DRIVERS ===
async function loadDrivers() {
    const res = await api.get(`/drivers?assignment_date=${encodeURIComponent(todayValue())}`);
    const tbody = document.getElementById('drivers-tbody');
    tbody.innerHTML = res.data.drivers.map(d => `<tr>
        <td>${d.driver_id}</td><td>${escapeHtml(d.name)}</td><td>${escapeHtml(d.phone)}</td><td>${escapeHtml(d.license_type)}</td>
        <td><span class="status-badge ${driverStatusClass(d)}">${driverStatusText(d)}</span></td>
        <td>
            <button class="btn-sm-icon" onclick="editDriver(${d.driver_id})" title="Düzenle" aria-label="Düzenle"><i data-lucide="edit-3"></i></button>
            ${driverActivationButton(d)}
        </td>
    </tr>`).join('');
    UI.refreshIcons(tbody);
}

function driverActivationButton(driver) {
    if (Auth.getRole() !== 'admin') return '';
    if (driver.is_active) {
        return `<button class="btn-sm-icon danger" onclick="deactivateDriver(${driver.driver_id})" title="Pasif yap" aria-label="Pasif yap"><i data-lucide="user-x"></i></button>`;
    }
    return `<button class="btn-sm-icon success" onclick="activateDriver(${driver.driver_id})" title="Aktif yap" aria-label="Aktif yap"><i data-lucide="user-check"></i></button>`;
}

async function saveDriver() {
    const data = {
        name: document.getElementById('driver-name').value,
        phone: document.getElementById('driver-phone').value,
        license_type: document.getElementById('driver-license').value
    };
    const id = document.getElementById('driver-id').value;
    if (id) { await api.put(`/drivers/${id}`, data); showToast('Şoför güncellendi'); }
    else { await api.post('/drivers', data); showToast('Şoför eklendi'); }
    resetForm('driver');
    await loadDrivers();
}

async function editDriver(id) {
    const res = await api.get(`/drivers/${id}`);
    const d = res.data;
    document.getElementById('driver-id').value = d.driver_id;
    document.getElementById('driver-name').value = d.name;
    document.getElementById('driver-phone').value = d.phone;
    document.getElementById('driver-license').value = d.license_type;
}

async function deactivateDriver(id) {
    if (!confirm('Şoförü pasif yapmak istiyor musunuz?')) return;
    try { await api.delete(`/drivers/${id}`); showToast('Şoför pasif yapıldı'); await loadDrivers(); }
    catch (e) { showToast(e.message, 'error'); }
}

async function activateDriver(id) {
    if (!confirm('Şoförü aktif yapmak istiyor musunuz?')) return;
    try { await api.put(`/drivers/${id}`, { is_active: true }); showToast('Şoför aktif yapıldı'); await loadDrivers(); }
    catch (e) { showToast(e.message, 'error'); }
}

async function deleteDriver(id) {
    return deactivateDriver(id);
}

// === ROUTES ===
async function loadRoutes() {
    const res = await api.get('/routes');
    const tbody = document.getElementById('routes-tbody');
    tbody.innerHTML = res.data.routes.map(r => `<tr>
        <td>${r.route_id}</td><td>${escapeHtml(r.route_name)}</td><td>${escapeHtml(r.district)}</td>
        <td>${r.estimated_distance} km</td>
        <td>${Auth.getRole()==='admin' ? `<button class="btn-sm-icon danger" onclick="deleteRoute(${r.route_id})" title="Sil" aria-label="Sil"><i data-lucide="trash-2"></i></button>` : '-'}</td>
    </tr>`).join('');
    UI.refreshIcons(tbody);
}

async function deleteRoute(id) {
    if (!confirm('Bu rotayı silmek istediğinize emin misiniz?')) return;
    try { await api.delete(`/routes/${id}`); showToast('Rota silindi'); await loadRoutes(); }
    catch (e) { showToast(e.message, 'error'); }
}

// === ASSIGNMENTS ===
async function loadAssignments() {
    const res = await api.get('/assignments?per_page=50');
    const tbody = document.getElementById('assignments-tbody');
    tbody.innerHTML = res.data.assignments.map(a => `<tr>
        <td>${a.assignment_id}</td><td>${escapeHtml(a.truck?.plate || '-')}</td><td>${escapeHtml(a.driver?.name || '-')}</td>
        <td>${escapeHtml(a.route?.route_name || '-')}</td><td>${formatDate(a.assignment_date)}</td>
        <td><span class="status-badge ${a.status}">${getStatusText(a.status)}</span></td>
    </tr>`).join('');
    UI.refreshIcons(tbody);
    await populateAssignmentDropdowns();
}

async function populateAssignmentDropdowns() {
    const assignmentDate = getAssignmentDate();
    try {
        const [trucks, drivers, routes] = await Promise.all([
            api.get(`/trucks?available=true&assignment_date=${encodeURIComponent(assignmentDate)}&per_page=100`),
            api.get(`/drivers?active=true&available=true&assignment_date=${encodeURIComponent(assignmentDate)}`),
            api.get('/routes')
        ]);
        fillSelect('assign-truck', trucks.data.trucks, 'truck_id', t => `${t.plate} - ${getStatusText(t.status)}`, 'Uygun kamyon yok');
        fillSelect('assign-driver', drivers.data.drivers, 'driver_id', d => `${d.name} (${d.license_type})`, 'Uygun şoför yok');
        fillSelect('assign-route', routes.data.routes, 'route_id', 'route_name', 'Rota yok');
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function saveAssignment() {
    const data = {
        truck_id: parseInt(document.getElementById('assign-truck').value),
        driver_id: parseInt(document.getElementById('assign-driver').value),
        route_id: parseInt(document.getElementById('assign-route').value),
        assignment_date: getAssignmentDate()
    };
    try {
        await api.post('/assignments', data);
        showToast('Atama başlatıldı');
        await loadAssignments();
        await loadTrucks();
        await loadDrivers();
    }
    catch (e) { showToast(e.message, 'error'); }
}

// === Helpers ===
function resetForm(prefix) {
    document.querySelectorAll(`[id^="${prefix}-"]`).forEach(el => {
        if (el.tagName === 'INPUT' || el.tagName === 'SELECT') el.value = el.defaultValue || '';
    });
}

function fillSelect(id, items, valueKey, labelKey, emptyLabel = 'Seçin...') {
    const sel = document.getElementById(id);
    if (!sel) return;
    if (!items.length) {
        sel.innerHTML = `<option value="">${escapeHtml(emptyLabel)}</option>`;
        return;
    }
    sel.innerHTML = '<option value="">Seçin...</option>' + items.map(item => {
        const label = typeof labelKey === 'function' ? labelKey(item) : item[labelKey];
        return `<option value="${item[valueKey]}">${escapeHtml(label)}</option>`;
    }).join('');
}

function getAssignmentDate() {
    const input = document.getElementById('assign-date');
    if (!input.value) input.value = todayValue();
    return input.value;
}

function todayValue() {
    const date = new Date();
    date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
    return date.toISOString().slice(0, 10);
}

function driverStatusClass(driver) {
    if (driver.availability_status === 'busy' || driver.availability_status === 'assigned') return 'active';
    if (driver.availability_status === 'available') return 'idle';
    return 'broken';
}

function driverStatusText(driver) {
    if (driver.availability_status === 'busy') {
        const count = Number(driver.current_assignment_count || 0);
        return count > 0 ? `Seferde (${count} rota)` : 'Seferde';
    }
    if (driver.availability_status === 'assigned') {
        const count = Number(driver.current_assignment_count || 0);
        return count > 0 ? `Atanmis (${count} rota)` : 'Atanmis';
        return `Atanmış (${count} rota)`;
    }
    if (driver.availability_status === 'available') return 'Müsait';
    return 'Pasif';
}

function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, ch => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    }[ch]));
}
