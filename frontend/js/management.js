/**
 * Akıllı Belediye – Yönetim Paneli
 */
let currentTab = 'trucks';

document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['admin', 'operator'])) return;
    Auth.setupNavbar();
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

// === TRUCKS ===
async function loadTrucks() {
    const res = await api.get('/trucks?per_page=100');
    const tbody = document.getElementById('trucks-tbody');
    tbody.innerHTML = res.data.trucks.map(t => `<tr>
        <td>${t.truck_id}</td><td>${t.plate}</td><td>${t.model}</td>
        <td>${formatWeight(t.capacity)}</td>
        <td><span class="status-badge ${t.status}">${getStatusText(t.status)}</span></td>
        <td>
            <button class="btn-sm-icon" onclick="editTruck(${t.truck_id})">✏️</button>
            ${Auth.getRole()==='admin' ? `<button class="btn-sm-icon danger" onclick="deleteTruck(${t.truck_id})">🗑️</button>` : ''}
        </td>
    </tr>`).join('');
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
    resetForm('truck'); loadTrucks();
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
    try { await api.delete(`/trucks/${id}`); showToast('Kamyon silindi'); loadTrucks(); }
    catch (e) { showToast(e.message, 'error'); }
}

// === DRIVERS ===
async function loadDrivers() {
    const res = await api.get('/drivers');
    const tbody = document.getElementById('drivers-tbody');
    tbody.innerHTML = res.data.drivers.map(d => `<tr>
        <td>${d.driver_id}</td><td>${d.name}</td><td>${d.phone}</td><td>${d.license_type}</td>
        <td><span class="status-badge ${d.is_active?'active':'broken'}">${d.is_active?'Aktif':'Pasif'}</span></td>
        <td>
            <button class="btn-sm-icon" onclick="editDriver(${d.driver_id})">✏️</button>
            ${Auth.getRole()==='admin' ? `<button class="btn-sm-icon danger" onclick="deleteDriver(${d.driver_id})">🗑️</button>` : ''}
        </td>
    </tr>`).join('');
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
    resetForm('driver'); loadDrivers();
}

async function editDriver(id) {
    const res = await api.get(`/drivers/${id}`);
    const d = res.data;
    document.getElementById('driver-id').value = d.driver_id;
    document.getElementById('driver-name').value = d.name;
    document.getElementById('driver-phone').value = d.phone;
    document.getElementById('driver-license').value = d.license_type;
}

async function deleteDriver(id) {
    if (!confirm('Şoförü pasif yapmak istiyor musunuz?')) return;
    try { await api.delete(`/drivers/${id}`); showToast('Şoför pasif yapıldı'); loadDrivers(); }
    catch (e) { showToast(e.message, 'error'); }
}

// === ROUTES ===
async function loadRoutes() {
    const res = await api.get('/routes');
    const tbody = document.getElementById('routes-tbody');
    tbody.innerHTML = res.data.routes.map(r => `<tr>
        <td>${r.route_id}</td><td>${r.route_name}</td><td>${r.district}</td>
        <td>${r.estimated_distance} km</td>
        <td>${Auth.getRole()==='admin' ? `<button class="btn-sm-icon danger" onclick="deleteRoute(${r.route_id})">🗑️</button>` : '-'}</td>
    </tr>`).join('');
}

async function deleteRoute(id) {
    if (!confirm('Bu rotayı silmek istediğinize emin misiniz?')) return;
    try { await api.delete(`/routes/${id}`); showToast('Rota silindi'); loadRoutes(); }
    catch (e) { showToast(e.message, 'error'); }
}

// === ASSIGNMENTS ===
async function loadAssignments() {
    const res = await api.get('/assignments?per_page=50');
    const tbody = document.getElementById('assignments-tbody');
    tbody.innerHTML = res.data.assignments.map(a => `<tr>
        <td>${a.assignment_id}</td><td>${a.truck?.plate||'-'}</td><td>${a.driver?.name||'-'}</td>
        <td>${a.route?.route_name||'-'}</td><td>${formatDate(a.assignment_date)}</td>
        <td><span class="status-badge ${a.status}">${getStatusText(a.status)}</span></td>
    </tr>`).join('');
    // Dropdown'ları doldur
    await populateAssignmentDropdowns();
}

async function populateAssignmentDropdowns() {
    try {
        const [trucks, drivers, routes] = await Promise.all([
            api.get('/trucks?status=idle&per_page=100'), api.get('/drivers?active=true'), api.get('/routes')
        ]);
        fillSelect('assign-truck', trucks.data.trucks, 'truck_id', 'plate');
        fillSelect('assign-driver', drivers.data.drivers, 'driver_id', 'name');
        fillSelect('assign-route', routes.data.routes, 'route_id', 'route_name');
    } catch {}
}

async function saveAssignment() {
    const data = {
        truck_id: parseInt(document.getElementById('assign-truck').value),
        driver_id: parseInt(document.getElementById('assign-driver').value),
        route_id: parseInt(document.getElementById('assign-route').value),
        assignment_date: document.getElementById('assign-date').value
    };
    try { await api.post('/assignments', data); showToast('Atama oluşturuldu'); loadAssignments(); }
    catch (e) { showToast(e.message, 'error'); }
}

// === Helpers ===
function resetForm(prefix) {
    document.querySelectorAll(`[id^="${prefix}-"]`).forEach(el => {
        if (el.tagName === 'INPUT' || el.tagName === 'SELECT') el.value = el.defaultValue || '';
    });
}

function fillSelect(id, items, valueKey, labelKey) {
    const sel = document.getElementById(id);
    if (!sel) return;
    sel.innerHTML = '<option value="">Seçin...</option>' + items.map(i => `<option value="${i[valueKey]}">${i[labelKey]}</option>`).join('');
}
