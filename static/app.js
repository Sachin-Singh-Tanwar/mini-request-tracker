const $ = (s) => document.querySelector(s);
const esc = (s='') => String(s).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function load() {
  const q = encodeURIComponent($('#q').value.trim());
  const status = encodeURIComponent($('#fstatus').value);
  const res = await fetch(`/api/requests?q=${q}&status=${status}`);
  const data = await res.json();
  const s = data.stats;
  $('#stats').innerHTML = [['Total',s.total],['New',s.new],['In Progress',s.in_progress],['Done',s.done]].map(([k,v])=>`<div class="stat"><div class="k">${k}</div><div class="v">${v}</div></div>`).join('');
  $('#tbody').innerHTML = data.items.map(r => {
    const cls = r.status==='In Progress' ? 's-In' : 's-'+r.status;
    return `<tr>
      <td><strong>${esc(r.name)}</strong><div class="muted" style="font-size:12px">${esc(r.email)}</div></td>
      <td>${esc(r.service)}</td><td>${esc(r.budget||'-')}</td>
      <td><span class="badge ${cls}">${esc(r.status)}</span></td>
      <td>${esc(r.notes||'-')}</td>
      <td style="white-space:nowrap">
        <select class="small" data-id="${r.id}" data-act="status">${['New','In Progress','Done','Closed'].map(s=>`<option ${s===r.status?'selected':''}>${s}</option>`).join('')}</select>
        <button class="small danger" data-id="${r.id}" data-act="del">Delete</button>
      </td>
    </tr>`;
  }).join('') || `<tr><td colspan="6" class="muted">No requests found.</td></tr>`;
  document.querySelectorAll('[data-act="status"]').forEach(el=>el.addEventListener('change', async e=>{
    await fetch(`/api/requests/${e.target.dataset.id}`, {method:'PATCH', headers:{'Content-Type':'application/json'}, body:JSON.stringify({status:e.target.value})});
    load();
  }));
  document.querySelectorAll('[data-act="del"]').forEach(el=>el.addEventListener('click', async e=>{
    if(!confirm('Delete this request?')) return;
    await fetch(`/api/requests/${e.target.dataset.id}`, {method:'DELETE'}); load();
  }));
}
$('#form').addEventListener('submit', async e=>{
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = Object.fromEntries(fd.entries());
  const res = await fetch('/api/requests', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  if (res.ok) { e.target.reset(); $('#msg').textContent='Request added.'; setTimeout(()=>$('#msg').textContent='',2000); load(); }
  else { const d = await res.json(); $('#msg').textContent = d.error || 'Error'; }
});
$('#q').addEventListener('input', load);
$('#fstatus').addEventListener('change', load);
load();
