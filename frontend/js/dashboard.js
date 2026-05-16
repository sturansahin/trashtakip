/**
 * Akıllı Belediye – Dashboard
 */
document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['admin', 'operator', 'viewer'])) return;
    Auth.setupNavbar();
    loadStats();
    loadTodayAssignments();
    loadCharts();
    // Auto-refresh her 30 saniye
    setInterval(loadStats, 30000);
});

async function loadStats() {
    try {
        const res = await api.get('/reports/dashboard/stats');
        const s = res.data;
        setText('stat-active-trucks', `${s.active_trucks}/${s.total_trucks}`);
        setText('stat-today-weight', `${s.today_weight_ton} ton`);
        setText('stat-today-tasks', `${s.completed_today}/${s.today_assignments}`);
        setText('stat-broken', `${s.broken_trucks} araç`);
        const changeEl = document.getElementById('stat-weight-change');
        if (changeEl) {
            const pct = s.weight_change_pct;
            changeEl.textContent = `${pct > 0 ? '▲' : '▼'} %${Math.abs(pct)}`;
            changeEl.className = `stat-change ${pct >= 0 ? 'up' : 'down'}`;
        }
    } catch (e) { console.error('Stats error:', e); }
}

async function loadTodayAssignments() {
    try {
        const today = new Date().toISOString().split('T')[0];
        const res = await api.get(`/assignments?date=${today}&per_page=10`);
        const tbody = document.getElementById('assignments-tbody');
        if (!tbody) return;
        tbody.innerHTML = '';
        if (!res.data.assignments.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center" style="color:var(--text-muted);padding:2rem">Bugün atama yok</td></tr>';
            return;
        }
        res.data.assignments.forEach(a => {
            tbody.innerHTML += `<tr>
                <td>${a.driver?.name || '-'}</td>
                <td>${a.truck?.plate || '-'}</td>
                <td>${a.route?.route_name || '-'}</td>
                <td><span class="status-badge ${a.status}">${getStatusText(a.status)}</span></td>
                <td>${formatDateTime(a.created_at)}</td>
            </tr>`;
        });
    } catch (e) { console.error('Assignments error:', e); }
}

async function loadCharts() {
    try {
        // Günlük çöp toplama trendi
        const dailyRes = await api.get('/reports/dashboard/collections/daily?days=30');
        const dailyData = dailyRes.data.collections;
        const ctx1 = document.getElementById('chart-daily');
        if (ctx1 && typeof Chart !== 'undefined') {
            new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: dailyData.map(d => d.date.slice(5)),
                    datasets: [{
                        label: 'Günlük Toplam (kg)',
                        data: dailyData.map(d => d.total_kg),
                        borderColor: '#3b82f6', backgroundColor: 'rgba(59,130,246,0.1)',
                        fill: true, tension: 0.4, pointRadius: 2
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: { x: { grid: { color: 'rgba(45,58,79,0.5)' }, ticks: { color: '#94a3b8', font: { size: 10 } } },
                             y: { grid: { color: 'rgba(45,58,79,0.5)' }, ticks: { color: '#94a3b8' } } }
                }
            });
        }
        // İlçe dağılımı
        const distRes = await api.get('/reports/dashboard/districts');
        const districts = distRes.data.districts;
        const ctx2 = document.getElementById('chart-districts');
        if (ctx2 && typeof Chart !== 'undefined') {
            new Chart(ctx2, {
                type: 'bar',
                data: {
                    labels: districts.map(d => d.district),
                    datasets: [{
                        label: 'Toplam (kg)',
                        data: districts.map(d => d.total_kg),
                        backgroundColor: ['#3b82f6','#22c55e','#f59e0b','#ef4444','#06b6d4','#8b5cf6'],
                        borderRadius: 6
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false, indexAxis: 'y',
                    plugins: { legend: { display: false } },
                    scales: { x: { grid: { color: 'rgba(45,58,79,0.5)' }, ticks: { color: '#94a3b8' } },
                             y: { grid: { display: false }, ticks: { color: '#94a3b8', font: { size: 11 } } } }
                }
            });
        }
    } catch (e) { console.error('Charts error:', e); }
}

function setText(id, text) { const el = document.getElementById(id); if (el) el.textContent = text; }
