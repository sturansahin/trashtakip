/**
 * Akıllı Belediye - Harita Modülü (Leaflet.js)
 */
let map, refreshInterval, routeRefreshInterval;
let assignedRoutesFitDone = false;
const markers = {};
const polylines = { assignmentRoutes: [] };
const truckTrails = {};
const TARSUS_CENTER = [36.9177, 34.8928];

const routeDraft = {
    pointMode: null,
    points: [],
    pointMarkers: [],
    activeTruckId: null
};

document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['admin', 'operator', 'viewer'])) return;
    Auth.setupNavbar();
    initMap();
    setupRouteBuilder();
    loadLocations();
    loadAssignedRoutes();
    refreshInterval = setInterval(loadLocations, 2000);
    routeRefreshInterval = setInterval(loadAssignedRoutes, 15000);
});

function initMap() {
    map = L.map('map-container', { zoomControl: true }).setView(TARSUS_CENTER, 13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap',
        maxZoom: 19
    }).addTo(map);
    map.on('click', handleRouteMapClick);
}

async function setupRouteBuilder() {
    const builder = document.getElementById('route-builder');
    if (!builder) return;

    const role = Auth.getRole();
    if (!['admin', 'operator'].includes(role)) {
        builder.style.display = 'none';
        return;
    }

    const dateInput = document.getElementById('route-date');
    if (dateInput && !dateInput.value) dateInput.value = todayValue();
    if (dateInput) dateInput.addEventListener('change', loadRouteBuilderData);

    const truckSelect = document.getElementById('route-truck');
    if (truckSelect) {
        truckSelect.addEventListener('change', () => {
            routeDraft.activeTruckId = parseInt(truckSelect.value, 10) || null;
            prefillRouteName();
            showSelectedTruckRoute(true);
        });
    }

    await loadRouteBuilderData();
    setRoutePointMode('point');
    renderRoutePointList();
}

async function loadRouteBuilderData() {
    try {
        const assignmentDate = document.getElementById('route-date')?.value || todayValue();
        const [trucksRes, driversRes] = await Promise.all([
            api.get(`/trucks?available=true&assignment_date=${encodeURIComponent(assignmentDate)}&per_page=100`),
            api.get(`/drivers?active=true&available=true&assignment_date=${encodeURIComponent(assignmentDate)}`)
        ]);
        const trucks = trucksRes.data.trucks || [];
        const drivers = driversRes.data.drivers || [];

        fillSelect('route-truck', trucks, t => t.truck_id, t => `${t.plate} - ${getStatusText(t.status)}`);
        fillSelect('route-driver', drivers, d => d.driver_id, d => `${d.name} (${d.license_type})`);
    } catch (e) {
        setRouteStatus(e.message || 'Liste verileri alınamadı', 'error');
    }
}

async function loadLocations() {
    try {
        const res = await api.get('/trucks/location');
        const locations = res.data.locations || [];
        updateSidebar(locations);
        locations.forEach(loc => {
            updateMarker(loc);
            drawTruckTrail(loc);
        });
    } catch (e) {
        console.error('Location error:', e);
    }
}

async function loadAssignedRoutes() {
    try {
        clearAssignedRouteLines();
        const date = todayValue();
        const res = await api.get(`/assignments?date=${encodeURIComponent(date)}&per_page=100`);
        let assignments = (res.data.assignments || [])
            .filter(a => ['pending', 'in_progress'].includes(a.status));
        if (assignments.length === 0) {
            const fallback = await api.get('/assignments?status=in_progress&per_page=100');
            assignments = (fallback.data.assignments || []);
        }
        const routeIds = [...new Set(assignments.map(a => a.route_id).filter(Boolean))];
        if (routeIds.length === 0) return;

        const routePairs = await Promise.all(routeIds.map(async id => {
            const routeRes = await api.get(`/routes/${id}`);
            return [id, routeRes.data];
        }));
        const routesById = Object.fromEntries(routePairs);
        const bounds = L.latLngBounds([]);

        polylines.assignmentRoutes = assignments
            .map(assignment => {
                const route = routesById[assignment.route_id];
                const coordinates = normalizeCoordinates(route?.coordinates);
                if (!route || coordinates.length < 2) return null;

                const line = L.polyline(coordinates, {
                    color: assignment.status === 'in_progress' ? '#2563eb' : '#64748b',
                    weight: 4,
                    opacity: 0.36
                }).addTo(map);
                line.bindPopup(assignmentPopup(assignment, route));
                line.getBounds().isValid() && bounds.extend(line.getBounds());
                if (line.bringToBack) line.bringToBack();
                return line;
            })
            .filter(Boolean);

        if (!assignedRoutesFitDone && bounds.isValid()) {
            map.fitBounds(bounds, { padding: [24, 24], maxZoom: 14 });
            assignedRoutesFitDone = true;
        }
        bringTrailsToFront();
    } catch (e) {
        console.error('Assigned route error:', e);
    }
}

function clearAssignedRouteLines() {
    (polylines.assignmentRoutes || []).forEach(line => map.removeLayer(line));
    polylines.assignmentRoutes = [];
}

function assignmentPopup(assignment, route) {
    return `<div style="font-family:Inter,sans-serif;font-size:13px">
        <strong>${escapeHtml(route.route_name)}</strong><br>
        <span>Mahalle: ${escapeHtml(route.district || '-')}</span><br>
        <span>Kamyon: ${escapeHtml(assignment.truck?.plate || '-')}</span><br>
        <span>Şoför: ${escapeHtml(assignment.driver?.name || '-')}</span><br>
        <span>Tarih: ${escapeHtml(assignment.assignment_date || '-')}</span><br>
        <span>Durum: ${getStatusText(assignment.status)}</span>
    </div>`;
}

function updateMarker(loc) {
    const latlng = [loc.latitude, loc.longitude];
    const colors = { active: '#22c55e', idle: '#6b7280', maintenance: '#f59e0b', broken: '#ef4444' };
    const color = colors[loc.status] || '#6b7280';
    const icon = truckIcon(color);

    if (markers[loc.truck_id]) {
        markers[loc.truck_id].setLatLng(latlng);
        markers[loc.truck_id].setIcon(icon);
        markers[loc.truck_id].setPopupContent(popupContent(loc));
    } else {
        markers[loc.truck_id] = L.marker(latlng, { icon }).addTo(map).bindPopup(popupContent(loc));
    }
}

function drawTruckTrail(loc) {
    const coordinates = normalizeCoordinates(loc.trail_coordinates);
    const truckId = loc.truck_id;
    if (coordinates.length < 2) {
        if (truckTrails[truckId]) {
            map.removeLayer(truckTrails[truckId]);
            delete truckTrails[truckId];
        }
        return;
    }

    if (truckTrails[truckId]) {
        truckTrails[truckId].setLatLngs(coordinates);
    } else {
        truckTrails[truckId] = L.polyline(coordinates, {
            color: '#facc15',
            weight: 6,
            opacity: 0.95,
            lineCap: 'round',
            lineJoin: 'round'
        }).addTo(map);
    }
    if (truckTrails[truckId].bringToFront) truckTrails[truckId].bringToFront();
    if (markers[truckId]?.bringToFront) markers[truckId].bringToFront();
}

function bringTrailsToFront() {
    Object.values(truckTrails).forEach(line => line.bringToFront && line.bringToFront());
    Object.values(markers).forEach(marker => marker.bringToFront && marker.bringToFront());
}

function truckIcon(color) {
    return L.divIcon({
        className: 'truck-marker-icon',
        html: `<div style="background:${color};width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;border:3px solid white;box-shadow:0 2px 8px rgba(0,0,0,0.3);font-size:12px;font-weight:800;color:white;">T</div>`,
        iconSize: [32, 32],
        iconAnchor: [16, 16]
    });
}

function popupContent(loc) {
    const routeText = loc.route_count > 1
        ? `${escapeHtml(loc.route_name || '-')} (${loc.route_count} rota)`
        : escapeHtml(loc.route_name || '-');
    return `<div style="font-family:Inter,sans-serif;font-size:13px">
        <strong>${escapeHtml(loc.plate)}</strong><br>
        <span>Model: ${escapeHtml(loc.model || '-')}</span><br>
        <span>Aktif mahalle: ${escapeHtml(loc.district || '-')}</span><br>
        <span>Rota planı: ${routeText}</span><br>
        <span>Hiz: ${loc.speed || 0} km/h</span><br>
        <span>Durum: ${getStatusText(loc.status)}</span><br>
        <small style="color:#888">${formatDateTime(loc.timestamp)}</small>
    </div>`;
}

function updateSidebar(locations) {
    const list = document.getElementById('truck-list');
    if (!list) return;

    const search = (document.getElementById('truck-search')?.value || '').toLowerCase();
    const filtered = locations.filter(l => {
        const plate = (l.plate || '').toLowerCase();
        const model = (l.model || '').toLowerCase();
        const route = (l.route_name || '').toLowerCase();
        const district = (l.district || '').toLowerCase();
        return !search || plate.includes(search) || model.includes(search)
            || route.includes(search) || district.includes(search);
    });

    if (filtered.length === 0) {
        list.innerHTML = '<div class="route-readout">Kayıt bulunamadı</div>';
        return;
    }

    list.innerHTML = filtered.map(l => `
        <div class="sidebar-truck-item" onclick="focusTruck(${l.truck_id}, ${l.latitude}, ${l.longitude})">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem">
                <strong style="font-size:0.85rem">${escapeHtml(l.plate)}</strong>
                <span class="status-badge ${l.status}" style="font-size:0.7rem">${getStatusText(l.status)}</span>
            </div>
            <div style="font-size:0.75rem;color:var(--text-muted);margin-top:2px">${l.speed || 0} km/h</div>
            <div style="font-size:0.72rem;color:var(--text-secondary);margin-top:2px">
                ${escapeHtml(l.district || 'Atama yok')}${l.route_count > 1 ? ` +${l.route_count - 1} rota` : ''}
            </div>
        </div>
    `).join('');
}

function focusTruck(truckId, lat, lng) {
    routeDraft.activeTruckId = truckId;
    map.setView([lat, lng], 16);
    if (markers[truckId]) markers[truckId].openPopup();

    const truckSelect = document.getElementById('route-truck');
    if (truckSelect && truckSelect.querySelector(`option[value="${truckId}"]`)) {
        truckSelect.value = String(truckId);
        prefillRouteName();
        showSelectedTruckRoute(true);
    }
}

function filterTrucks() {
    loadLocations();
}

function setRoutePointMode(mode) {
    routeDraft.pointMode = mode;
    document.getElementById('pick-point')?.classList.toggle('active', mode === 'point');

    if (mode === 'point') setRouteStatus('Haritaya tıklayarak rota noktaları ekleyin');
    else setRouteStatus('');
}

function handleRouteMapClick(event) {
    if (routeDraft.pointMode !== 'point') return;
    addRoutePoint(event.latlng);
}

function addRoutePoint(latlng) {
    routeDraft.points.push([roundCoord(latlng.lat), roundCoord(latlng.lng)]);
    refreshRoutePointMarkers();
    drawDraftLine();
    updateRouteReadout();
}

function undoLastRoutePoint() {
    if (routeDraft.points.length === 0) return;
    routeDraft.points.pop();
    refreshRoutePointMarkers();
    drawDraftLine();
    updateRouteReadout();
}

function refreshRoutePointMarkers() {
    routeDraft.pointMarkers.forEach(marker => map.removeLayer(marker));
    routeDraft.pointMarkers = routeDraft.points.map((point, index) => {
        const isStart = index === 0;
        const isEnd = index === routeDraft.points.length - 1 && routeDraft.points.length > 1;
        const label = isStart ? 'A' : isEnd ? 'B' : String(index + 1);
        const kind = isStart ? 'start' : isEnd ? 'end' : 'mid';
        return L.marker(point, { icon: routePointIcon(label, kind) }).addTo(map);
    });
    renderRoutePointList();
}

function routePointIcon(label, kind) {
    return L.divIcon({
        className: '',
        html: `<div class="route-marker ${kind}">${label}</div>`,
        iconSize: [26, 26],
        iconAnchor: [13, 13]
    });
}

function drawDraftLine() {
    if (polylines.draft) {
        map.removeLayer(polylines.draft);
        delete polylines.draft;
    }

    if (routeDraft.points.length >= 2) {
        polylines.draft = L.polyline(routeDraft.points, {
            color: '#94a3b8',
            weight: 3,
            opacity: 0.8,
            dashArray: '6 6'
        }).addTo(map);
    }
}

async function createVehicleRoute() {
    const button = document.getElementById('create-route-btn');
    const form = getRouteForm();
    const errors = validateRouteForm(form);

    if (errors.length > 0) {
        setRouteStatus(errors.join(', '), 'error');
        return;
    }

    try {
        if (button) {
            button.disabled = true;
            button.textContent = 'Kaydediliyor...';
        }

        setRouteStatus('En hızlı rota üretiliyor ve atama kaydediliyor...');
        const res = await api.post('/routes/generate-and-assign', {
            route_name: form.routeName,
            district: 'Tarsus',
            points: form.points,
            truck_id: form.truckId,
            driver_id: form.driverId,
            assignment_date: form.assignmentDate
        });

        const route = res.data.route;
        const assignment = res.data.assignment;
        const updated = res.data.updated_existing_assignment;

        removeDraftPoints();
        drawRouteLine(route, '#22c55e');
        assignedRoutesFitDone = false;
        await loadAssignedRoutes();
        await loadLocations();
        await loadRouteBuilderData();

        const message = updated
            ? `Mevcut atama güncellendi (#${assignment.assignment_id})`
            : `Rota atandı (#${assignment.assignment_id})`;
        showToast(message);
        setRouteStatus(message, 'success');
    } catch (e) {
        const message = e.message || 'Rota oluşturulamadı';
        setRouteStatus(message, 'error');
        showToast(message, 'error');
    } finally {
        if (button) {
            button.disabled = false;
            button.innerHTML = '<i data-lucide="send"></i>Rota Oluştur ve Ata';
            UI.refreshIcons(button);
        }
    }
}

async function showSelectedTruckRoute(quiet = false) {
    const truckId = parseInt(document.getElementById('route-truck')?.value, 10) || routeDraft.activeTruckId;
    if (!truckId) {
        if (!quiet) setRouteStatus('Kamyon seçin', 'warning');
        return;
    }

    try {
        if (!quiet) setRouteStatus('Atama aranıyor...');
        const res = await api.get(`/assignments?truck_id=${truckId}&per_page=50`);
        const assignments = res.data.assignments || [];
        const assignment = assignments.find(a => ['in_progress', 'pending'].includes(a.status)) || assignments[0];

        if (!assignment) {
            if (!quiet) setRouteStatus('Seçili kamyon için atama bulunamadı', 'warning');
            return;
        }

        const routeRes = await api.get(`/routes/${assignment.route_id}`);
        drawRouteLine(routeRes.data, '#22c55e');

        const driverSelect = document.getElementById('route-driver');
        const dateInput = document.getElementById('route-date');
        if (driverSelect) driverSelect.value = String(assignment.driver_id);
        if (dateInput && assignment.assignment_date) dateInput.value = assignment.assignment_date;

        setRouteStatus(`${routeRes.data.route_name} haritada gösteriliyor`, 'success');
    } catch (e) {
        if (!quiet) setRouteStatus(e.message || 'Atama rotası alınamadı', 'error');
    }
}

function drawRouteLine(route, color) {
    const coordinates = normalizeCoordinates(route?.coordinates);
    if (!route || coordinates.length < 2) {
        setRouteStatus('Rota koordinatı bulunamadı', 'warning');
        return;
    }

    if (polylines.activeRoute) {
        map.removeLayer(polylines.activeRoute);
    }

    polylines.activeRoute = L.polyline(coordinates, {
        color,
        weight: 5,
        opacity: 0.92
    }).addTo(map);

    map.fitBounds(polylines.activeRoute.getBounds(), { padding: [32, 32] });
    bringTrailsToFront();
}

function clearRouteDraft() {
    removeDraftPoints();
    if (polylines.activeRoute) {
        map.removeLayer(polylines.activeRoute);
        delete polylines.activeRoute;
    }
    setRoutePointMode('point');
}

function removeDraftPoints() {
    routeDraft.pointMarkers.forEach(marker => map.removeLayer(marker));
    routeDraft.pointMarkers = [];
    routeDraft.points = [];
    if (polylines.draft) {
        map.removeLayer(polylines.draft);
        delete polylines.draft;
    }
    updateRouteReadout();
    renderRoutePointList();
}

function getRouteForm() {
    return {
        truckId: parseInt(document.getElementById('route-truck')?.value, 10),
        driverId: parseInt(document.getElementById('route-driver')?.value, 10),
        assignmentDate: document.getElementById('route-date')?.value || todayValue(),
        routeName: (document.getElementById('route-name')?.value || '').trim(),
        points: routeDraft.points
    };
}

function validateRouteForm(form) {
    const errors = [];
    if (!form.truckId) errors.push('Kamyon seçin');
    if (!form.driverId) errors.push('Şoför seçin');
    if (!form.assignmentDate) errors.push('Tarih seçin');
    if (!form.routeName) errors.push('Rota adı girin');
    if (!Array.isArray(form.points) || form.points.length < 2) errors.push('En az iki nokta ekleyin');
    return errors;
}

function prefillRouteName() {
    const nameInput = document.getElementById('route-name');
    const truckSelect = document.getElementById('route-truck');
    if (!nameInput || nameInput.value.trim() || !truckSelect?.value) return;

    const selected = truckSelect.options[truckSelect.selectedIndex]?.text || 'Kamyon';
    const plate = selected.split(' - ')[0];
    nameInput.value = `${plate} Tarsus rotası ${todayValue()}`;
}

function updateRouteReadout() {
    const startLabel = document.getElementById('route-start-label');
    const endLabel = document.getElementById('route-end-label');
    const start = routeDraft.points[0];
    const end = routeDraft.points.length > 1 ? routeDraft.points[routeDraft.points.length - 1] : null;
    if (startLabel) startLabel.textContent = `Başlangıç: ${formatPoint(start)}`;
    if (endLabel) endLabel.textContent = `Bitiş: ${formatPoint(end)}`;
}

function renderRoutePointList() {
    const list = document.getElementById('route-points-list');
    if (!list) return;

    if (routeDraft.points.length === 0) {
        list.innerHTML = '<div class="route-readout">Henüz nokta eklenmedi</div>';
        return;
    }

    list.innerHTML = routeDraft.points.map((point, index) => {
        const label = index === 0
            ? 'Başlangıç'
            : index === routeDraft.points.length - 1
                ? 'Bitiş'
                : `Durak ${index + 1}`;
        return `<div class="route-point-row"><span>${label}</span><span>${formatPoint(point)}</span></div>`;
    }).join('');
}

function setRouteStatus(message, type = '') {
    const status = document.getElementById('route-builder-status');
    if (!status) return;
    status.className = `route-status ${type}`.trim();
    status.textContent = message || '';
}

function fillSelect(id, items, valueFn, labelFn) {
    const select = document.getElementById(id);
    if (!select) return;
    select.innerHTML = '';
    select.add(new Option('Seçin...', ''));
    items.forEach(item => select.add(new Option(labelFn(item), String(valueFn(item)))));
}

function formatPoint(point) {
    if (!point) return 'seçilmedi';
    return `${point[0].toFixed(5)}, ${point[1].toFixed(5)}`;
}

function normalizeCoordinates(value) {
    let coordinates = value || [];
    if (typeof coordinates === 'string') {
        try {
            coordinates = JSON.parse(coordinates);
        } catch {
            return [];
        }
    }
    if (!Array.isArray(coordinates)) return [];
    return coordinates
        .filter(point => Array.isArray(point) && point.length === 2)
        .map(point => [Number(point[0]), Number(point[1])])
        .filter(point => Number.isFinite(point[0]) && Number.isFinite(point[1]));
}

function roundCoord(value) {
    return Math.round(value * 1000000) / 1000000;
}

function todayValue() {
    const date = new Date();
    date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
    return date.toISOString().slice(0, 10);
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
