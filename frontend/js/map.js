/**
 * Akıllı Belediye – Harita Modülü (Leaflet.js)
 */
let map, markers = {}, polylines = {}, refreshInterval;

document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['admin', 'operator', 'viewer'])) return;
    Auth.setupNavbar();
    initMap();
    loadLocations();
    refreshInterval = setInterval(loadLocations, 2000);
});

function initMap() {
    map = L.map('map-container', { zoomControl: true }).setView([41.0082, 28.9784], 12);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap', maxZoom: 19
    }).addTo(map);
}

async function loadLocations() {
    try {
        const res = await api.get('/trucks/location');
        const locations = res.data.locations;
        updateSidebar(locations);
        locations.forEach(loc => updateMarker(loc));
    } catch (e) { console.error('Location error:', e); }
}

function updateMarker(loc) {
    const latlng = [loc.latitude, loc.longitude];
    const colors = { active: '#22c55e', idle: '#6b7280', maintenance: '#f59e0b', broken: '#ef4444' };
    const color = colors[loc.status] || '#6b7280';
    if (markers[loc.truck_id]) {
        markers[loc.truck_id].setLatLng(latlng);
        markers[loc.truck_id].setPopupContent(popupContent(loc));
    } else {
        const icon = L.divIcon({
            className: 'truck-marker-icon',
            html: `<div style="background:${color};width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;border:3px solid white;box-shadow:0 2px 8px rgba(0,0,0,0.3);font-size:14px;">🚛</div>`,
            iconSize: [32, 32], iconAnchor: [16, 16]
        });
        markers[loc.truck_id] = L.marker(latlng, { icon }).addTo(map).bindPopup(popupContent(loc));
    }
}

function popupContent(loc) {
    return `<div style="font-family:Inter,sans-serif;font-size:13px">
        <strong>${loc.plate}</strong><br>
        <span>Model: ${loc.model}</span><br>
        <span>Hız: ${loc.speed || 0} km/h</span><br>
        <span>Durum: ${getStatusText(loc.status)}</span><br>
        <small style="color:#888">${formatDateTime(loc.timestamp)}</small>
    </div>`;
}

function updateSidebar(locations) {
    const list = document.getElementById('truck-list');
    if (!list) return;
    const search = (document.getElementById('truck-search')?.value || '').toLowerCase();
    const filtered = locations.filter(l => !search || l.plate.toLowerCase().includes(search) || (l.model||'').toLowerCase().includes(search));
    list.innerHTML = filtered.map(l => `
        <div class="sidebar-truck-item" onclick="focusTruck(${l.truck_id}, ${l.latitude}, ${l.longitude})">
            <div style="display:flex;justify-content:space-between;align-items:center">
                <strong style="font-size:0.85rem">${l.plate}</strong>
                <span class="status-badge ${l.status}" style="font-size:0.7rem">${getStatusText(l.status)}</span>
            </div>
            <div style="font-size:0.75rem;color:var(--text-muted);margin-top:2px">${l.speed||0} km/h</div>
        </div>
    `).join('');
}

function focusTruck(truckId, lat, lng) {
    map.setView([lat, lng], 16);
    if (markers[truckId]) markers[truckId].openPopup();
}

function filterTrucks() { loadLocations(); }
