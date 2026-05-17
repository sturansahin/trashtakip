/**
 * Akıllı Belediye – Şoför Paneli
 */
document.addEventListener('DOMContentLoaded', () => {
    if (!Auth.requireAuth(['driver'])) return;
    Auth.setupNavbar();
    loadTodayTask();
    loadHistory();
});
async function loadTodayTask() {
    try {
        const res = await api.get('/reports/driver/today');
        const t = res.data;
        if (!t) {
            const task = document.getElementById('today-task');
            task.innerHTML = '<div class="empty-state"><div class="icon"><i data-lucide="clipboard-list"></i></div><div class="title">Bugün görev yok</div></div>';
            UI.refreshIcons(task);
            return;
        }
        setText('task-route', t.route?.route_name||'-');
        setText('task-truck', `${t.truck?.plate||'-'} – ${t.truck?.model||''}`);
        setText('task-distance', `${t.route?.estimated_distance||0} km`);
        setText('task-date', formatDate(t.assignment_date));
        const s = document.getElementById('task-status');
        if(s){s.textContent=getStatusText(t.status);s.className=`status-badge ${t.status}`;}
        const bs=document.getElementById('btn-start-task'), bf=document.getElementById('btn-finish-task');
        if(bs){bs.disabled=t.status!=='pending';bs.onclick=()=>updateStatus(t.assignment_id,'in_progress');}
        if(bf){bf.disabled=t.status!=='in_progress';bf.onclick=()=>updateStatus(t.assignment_id,'completed');}
        document.getElementById('collection-assignment-id').value=t.assignment_id;
    } catch(e){showToast(e.message,'error');}
}
async function updateStatus(id,status) {
    try { await api.put(`/assignments/${id}/status`,{status}); showToast('Durum güncellendi!'); loadTodayTask(); }
    catch(e){showToast(e.message,'error');}
}
async function saveCollection() {
    const aid=document.getElementById('collection-assignment-id').value;
    const w=parseFloat(document.getElementById('collection-weight').value);
    if(!w||w<=0){showToast('Geçerli ağırlık girin','warning');return;}
    try { await api.post('/collections',{assignment_id:parseInt(aid),collected_weight:w}); showToast('Kayıt eklendi!'); document.getElementById('collection-weight').value=''; loadTodayTask(); }
    catch(e){showToast(e.message,'error');}
}
async function loadHistory() {
    try {
        const res=await api.get('/reports/driver/history?days=7');
        const tb=document.getElementById('history-tbody'); if(!tb) return;
        tb.innerHTML=res.data.assignments.map(a=>`<tr><td>${formatDate(a.assignment_date)}</td><td>${a.route?.route_name||'-'}</td><td>${formatWeight(a.total_weight||0)}</td><td><span class="status-badge ${a.status}">${getStatusText(a.status)}</span></td></tr>`).join('');
    } catch(e){console.error(e);}
}
function setText(id,t){const e=document.getElementById(id);if(e)e.textContent=t;}
