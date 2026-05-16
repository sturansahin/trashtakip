/**
 * Akıllı Belediye – Raporlar
 */
document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['admin', 'operator', 'viewer'])) return;
    Auth.setupNavbar();
    const today = new Date().toISOString().split('T')[0];
    const thirtyDaysAgo = new Date(Date.now() - 30*24*60*60*1000).toISOString().split('T')[0];
    document.getElementById('report-from').value = thirtyDaysAgo;
    document.getElementById('report-to').value = today;
    loadReport();
});

async function loadReport() {
    const from = document.getElementById('report-from').value;
    const to = document.getElementById('report-to').value;
    try {
        const res = await api.get(`/reports/summary?from=${from}&to=${to}`);
        const d = res.data;
        setText('report-total-kg', formatWeight(d.total_kg));
        setText('report-total-assignments', d.total_assignments);
        setText('report-completed', d.completed_assignments);
        setText('report-cancelled', d.cancelled_assignments);
        setText('report-rate', d.completion_rate + '%');
        renderDriverTable(d.top_drivers);
        renderTruckTable(d.top_trucks);
        renderReportCharts(d);
    } catch (e) { showToast(e.message, 'error'); }
}

function renderDriverTable(drivers) {
    const tbody = document.getElementById('report-drivers-tbody');
    if (!tbody) return;
    tbody.innerHTML = drivers.map((d, i) => `<tr>
        <td>${i+1}</td><td>${d.name}</td><td>${d.assignments}</td><td>${formatWeight(d.total_kg)}</td>
    </tr>`).join('');
}

function renderTruckTable(trucks) {
    const tbody = document.getElementById('report-trucks-tbody');
    if (!tbody) return;
    tbody.innerHTML = trucks.map((t, i) => `<tr>
        <td>${i+1}</td><td>${t.plate}</td><td>${t.model}</td><td>${formatWeight(t.total_kg)}</td>
    </tr>`).join('');
}

function renderReportCharts(data) {
    const ctx = document.getElementById('chart-report-districts');
    if (ctx && typeof Chart !== 'undefined') {
        if (ctx._chart) ctx._chart.destroy();
        ctx._chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.top_districts.map(d => d.district),
                datasets: [{ label: 'Toplam (kg)', data: data.top_districts.map(d => d.total_kg),
                    backgroundColor: ['#3b82f6','#22c55e','#f59e0b','#ef4444','#06b6d4','#8b5cf6'], borderRadius: 6 }]
            },
            options: { responsive: true, maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { x: { grid: { color: 'rgba(45,58,79,0.5)' }, ticks: { color: '#94a3b8' } },
                         y: { grid: { color: 'rgba(45,58,79,0.5)' }, ticks: { color: '#94a3b8' } } }
            }
        });
    }
}

function setText(id, text) { const el = document.getElementById(id); if (el) el.textContent = text; }
