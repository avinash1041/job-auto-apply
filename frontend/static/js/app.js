/* ─── CONFIG ────────────────────────────────────────────── */
const API = '/api/v1';

/* ─── AUTH HELPERS ──────────────────────────────────────── */
function getToken()           { return localStorage.getItem('token'); }
function setToken(t)          { localStorage.setItem('token', t); }
function getUser()            { try { return JSON.parse(localStorage.getItem('user') || 'null'); } catch { return null; } }
function setUser(u)           { localStorage.setItem('user', JSON.stringify(u)); }
function clearAuth()          { localStorage.removeItem('token'); localStorage.removeItem('user'); }

function authHeaders(extra = {}) {
  return { 'Authorization': `Bearer ${getToken()}`, 'Content-Type': 'application/json', ...extra };
}

async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: authHeaders(),
    ...opts,
  });
  if (res.status === 401) { clearAuth(); showAuthOverlay(); return null; }
  return res;
}

/* ─── INIT ──────────────────────────────────────────────── */
function initApp() {
  const token = getToken();
  const user  = getUser();
  const overlay = document.getElementById('authOverlay');
  const content = document.getElementById('appContent');

  if (!token || !user) {
    if (overlay) { overlay.classList.remove('hidden'); overlay.style.display = 'flex'; }
    if (content) content.style.display = 'none';
  } else {
    if (overlay) { overlay.classList.add('hidden'); overlay.style.display = 'none'; }
    if (content) content.style.display = 'block';
    updateSidebarUser(user);
  }

  // Add toast container
  if (!document.getElementById('toast')) {
    const t = document.createElement('div');
    t.id = 'toast';
    document.body.appendChild(t);
  }
}

function showAuthOverlay() {
  const overlay = document.getElementById('authOverlay');
  const content = document.getElementById('appContent');
  if (overlay) { overlay.classList.remove('hidden'); overlay.style.display = 'flex'; }
  if (content) content.style.display = 'none';
}

function updateSidebarUser(user) {
  const nameEl   = document.getElementById('sidebarName');
  const emailEl  = document.getElementById('sidebarEmail');
  const avatarEl = document.getElementById('userAvatar');
  if (nameEl)   nameEl.textContent  = user.full_name || user.email;
  if (emailEl)  emailEl.textContent = user.email;
  if (avatarEl) avatarEl.textContent = (user.full_name || user.email || '?')[0].toUpperCase();
}

/* ─── AUTH ACTIONS ──────────────────────────────────────── */
async function doLogin(email, password) {
  const errEl = document.getElementById('loginError');
  if (errEl) errEl.textContent = '';
  try {
    const form = new URLSearchParams({ username: email, password });
    const res  = await fetch(`${API}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: form,
    });
    const data = await res.json();
    if (!res.ok) { if (errEl) errEl.textContent = data.detail || 'Login failed'; return; }
    setToken(data.access_token);
    setUser({ id: data.user_id, email: data.email, full_name: data.full_name });
    location.reload();
  } catch (e) {
    if (errEl) errEl.textContent = 'Network error. Is the server running?';
  }
}

async function doRegister(fullName, email, password) {
  const errEl = document.getElementById('registerError');
  if (errEl) errEl.textContent = '';
  try {
    const res  = await fetch(`${API}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ full_name: fullName, email, password }),
    });
    const data = await res.json();
    if (!res.ok) { if (errEl) errEl.textContent = data.detail || 'Registration failed'; return; }
    setToken(data.access_token);
    setUser({ id: data.user_id, email: data.email, full_name: data.full_name });
    location.reload();
  } catch (e) {
    if (errEl) errEl.textContent = 'Network error. Is the server running?';
  }
}

function doLogout() {
  clearAuth();
  location.href = '/';
}

function switchTab(tab) {
  document.getElementById('loginForm').classList.toggle('hidden', tab !== 'login');
  document.getElementById('registerForm').classList.toggle('hidden', tab !== 'register');
  document.getElementById('tabLogin').classList.toggle('active', tab === 'login');
  document.getElementById('tabRegister').classList.toggle('active', tab === 'register');
}

/* ─── TOAST ─────────────────────────────────────────────── */
function showToast(msg, type = 'info', duration = 3000) {
  const el = document.getElementById('toast');
  if (!el) return;
  el.textContent = msg;
  el.className = `show ${type}`;
  setTimeout(() => { el.classList.remove('show'); }, duration);
}

/* ─── STATUS BADGE ──────────────────────────────────────── */
function statusBadge(status) {
  const map = {
    applied: '✓ Applied',
    pending: '⏳ Pending',
    failed:  '✕ Failed',
    skipped: '⏭ Skipped',
    queued:  '⚡ Queued',
  };
  return `<span class="badge badge-${status}">${map[status] || status}</span>`;
}

function scoreColor(score) {
  if (!score) return 'score-low';
  if (score >= 75) return 'score-high';
  if (score >= 50) return 'score-mid';
  return 'score-low';
}

function formatDate(dt) {
  if (!dt) return '—';
  return new Date(dt).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}

/* ─── DASHBOARD ─────────────────────────────────────────── */
async function loadDashboard() {
  if (!getToken()) return;

  // Load stats
  const res = await apiFetch('/dashboard/stats');
  if (!res) return;
  const stats = await res.json();

  setText('totalApps',   stats.total_applications);
  setText('appliedApps', stats.applied);
  setText('pendingApps', stats.pending);
  setText('failedApps',  stats.failed);
  setText('avgMatch',    stats.avg_match_score ? stats.avg_match_score + '%' : '—');
  setText('resumeCount', stats.resume_count);
  setText('limitUsed',   stats.daily_limit_used);

  drawDonut(stats);
  drawBarChart(stats.platform_breakdown || []);

  // Recent applications
  const r2 = await apiFetch('/dashboard/recent-applications');
  if (!r2) return;
  const recent = await r2.json();
  renderRecentTable(recent);
}

function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val ?? '—';
}

function renderRecentTable(rows) {
  const tbody = document.getElementById('recentTable');
  if (!tbody) return;
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-row">No applications yet. Search for jobs and start applying!</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(r => `
    <tr>
      <td>${r.job_title}</td>
      <td>${r.company}</td>
      <td><span class="job-tag platform">${r.platform}</span></td>
      <td class="job-score ${scoreColor(r.match_score)}">${r.match_score ? r.match_score + '%' : '—'}</td>
      <td>${statusBadge(r.status)}</td>
      <td>${formatDate(r.created_at)}</td>
    </tr>
  `).join('');
}

/* ─── DONUT CHART ───────────────────────────────────────── */
function drawDonut(stats) {
  const svg = document.getElementById('donutChart');
  const legend = document.getElementById('donutLegend');
  if (!svg || !legend) return;

  const data = [
    { label: 'Applied',  value: stats.applied  || 0, color: '#30d97e' },
    { label: 'Pending',  value: stats.pending  || 0, color: '#f5b942' },
    { label: 'Failed',   value: stats.failed   || 0, color: '#f0516a' },
    { label: 'Skipped',  value: stats.skipped  || 0, color: '#555b6e' },
  ];
  const total = data.reduce((s, d) => s + d.value, 0) || 1;

  const cx = 80, cy = 80, r = 54, strokeW = 18;
  const circ = 2 * Math.PI * r;
  let offset = 0;

  svg.innerHTML = data.map(d => {
    const pct = d.value / total;
    const dash = pct * circ;
    const gap  = circ - dash;
    const el = `<circle cx="${cx}" cy="${cy}" r="${r}"
      fill="none" stroke="${d.color}" stroke-width="${strokeW}"
      stroke-dasharray="${dash} ${gap}"
      stroke-dashoffset="${-offset}"
      transform="rotate(-90 ${cx} ${cy})"/>`;
    offset += dash;
    return el;
  }).join('') + `<text x="${cx}" y="${cy+5}" text-anchor="middle" fill="#e2e4ea" font-size="18" font-weight="700" font-family="JetBrains Mono">${total}</text>`;

  legend.innerHTML = data.map(d => `
    <div class="legend-item">
      <div class="legend-dot" style="background:${d.color}"></div>
      <span style="color:var(--text2)">${d.label}: <strong style="color:var(--text)">${d.value}</strong></span>
    </div>
  `).join('');
}

/* ─── BAR CHART ─────────────────────────────────────────── */
function drawBarChart(breakdown) {
  const el = document.getElementById('platformChart');
  if (!el) return;
  if (!breakdown.length) { el.innerHTML = '<div style="color:var(--text3);font-size:13px;padding:8px">No data yet</div>'; return; }
  const max = Math.max(...breakdown.map(b => b.count), 1);
  el.innerHTML = breakdown.map(b => `
    <div class="bar-row">
      <div class="bar-label">${b.platform}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${(b.count/max)*100}%"></div></div>
      <div class="bar-count">${b.count}</div>
    </div>
  `).join('');
}

/* ─── QUICK SEARCH (dashboard) ──────────────────────────── */
async function quickSearch() {
  const role     = document.getElementById('qRole')?.value?.trim();
  const location = document.getElementById('qLocation')?.value?.trim() || 'Remote';
  const workType = document.getElementById('qWorkType')?.value || 'any';
  if (!role) { showToast('Enter a role to search', 'error'); return; }

  const btn = document.getElementById('searchBtn');
  if (btn) { btn.disabled = true; btn.textContent = 'Searching...'; }

  const res = await apiFetch(`/jobs/search?role=${encodeURIComponent(role)}&location=${encodeURIComponent(location)}&work_type=${workType}`);
  if (btn) { btn.disabled = false; btn.textContent = 'Search Jobs'; }
  if (!res) return;

  const data = await res.json();
  const container = document.getElementById('searchResults');
  if (!container) return;

  if (!data.jobs?.length) {
    container.innerHTML = '<div style="color:var(--text3);padding:12px">No jobs found. Try a different role or location.</div>';
    return;
  }

  container.innerHTML = `
    <div style="color:var(--text2);font-size:13px;margin-bottom:10px">Found ${data.total} jobs</div>
    <div class="jobs-grid" style="margin-bottom:0">
      ${data.jobs.slice(0, 6).map(j => jobCardHTML(j)).join('')}
    </div>
  `;
  showToast(`Found ${data.total} jobs!`, 'success');
}

function jobCardHTML(j) {
  const score = j.match_score;
  const scoreClass = score >= 75 ? 'score-high' : score >= 50 ? 'score-mid' : 'score-low';
  const skills = Array.isArray(j.required_skills) ? j.required_skills : [];
  return `
    <div class="job-card" onclick='openJobModal(${JSON.stringify(j).replace(/'/g, "&#39;")})'>
      <div class="job-card-top">
        <div>
          <div class="job-title">${j.title}</div>
          <div class="job-company">${j.company}</div>
        </div>
        ${score ? `<div class="job-score ${scoreClass}">${score}%</div>` : ''}
      </div>
      <div class="job-meta">
        <span class="job-tag platform">${j.platform}</span>
        ${j.work_type && j.work_type !== 'any' ? `<span class="job-tag remote">${j.work_type}</span>` : ''}
        ${j.location ? `<span class="job-tag">${j.location}</span>` : ''}
      </div>
      ${skills.slice(0,4).map(s => `<span class="skill-chip">${s}</span>`).join(' ')}
      <div class="job-card-footer">
        <div class="job-salary">${j.salary_raw || 'Salary not disclosed'}</div>
        <button class="btn-apply" onclick="event.stopPropagation(); triggerApply('${j.id}', this)">⚡ Apply</button>
      </div>
    </div>
  `;
}

/* ─── APPLY TRIGGER ─────────────────────────────────────── */
async function triggerApply(jobId, btn) {
  if (!jobId) { showToast('Invalid job ID', 'error'); return; }
  if (btn) { btn.disabled = true; btn.textContent = '⏳ Applying...'; }

  const res = await apiFetch(`/applications/apply/${jobId}`, { method: 'POST' });
  if (btn) { btn.disabled = false; btn.textContent = '⚡ Apply'; }
  if (!res) return;

  const data = await res.json();
  if (res.status === 409) { showToast('Already applied to this job', 'info'); return; }
  if (res.status === 429) { showToast('Daily limit reached (50/day)', 'error'); return; }
  if (res.status === 400) { showToast(data.detail || 'Upload a resume first', 'error'); return; }
  if (!res.ok)            { showToast(data.detail || 'Apply failed', 'error'); return; }

  showToast('Application queued! AI agent is applying...', 'success');
  if (btn) { btn.textContent = '✓ Queued'; btn.style.color = 'var(--green)'; }
}

/* ─── JOB MODAL ─────────────────────────────────────────── */
function openJobModal(job) {
  const modal = document.getElementById('jobModal');
  const content = document.getElementById('modalContent');
  if (!modal || !content) return;

  const skills = Array.isArray(job.required_skills) ? job.required_skills : [];
  content.innerHTML = `
    <div style="margin-bottom:16px">
      <h2 style="font-size:18px;font-weight:700;margin-bottom:4px">${job.title}</h2>
      <div style="color:var(--text2);font-size:14px">${job.company} · ${job.location || 'Location N/A'}</div>
    </div>
    <div class="job-meta" style="margin-bottom:14px">
      <span class="job-tag platform">${job.platform}</span>
      ${job.work_type ? `<span class="job-tag remote">${job.work_type}</span>` : ''}
      ${job.salary_raw ? `<span class="job-tag">${job.salary_raw}</span>` : ''}
    </div>
    ${skills.length ? `<div style="margin-bottom:14px"><div class="parsed-key" style="margin-bottom:6px">Required Skills</div><div class="skill-chips">${skills.map(s=>`<span class="skill-chip">${s}</span>`).join('')}</div></div>` : ''}
    ${job.description ? `<div style="font-size:13.5px;color:var(--text2);line-height:1.7;margin-bottom:16px;max-height:200px;overflow-y:auto">${job.description}</div>` : ''}
    <div style="display:flex;gap:10px;margin-top:16px">
      <button class="btn-apply" style="font-size:13px;padding:9px 16px" onclick="triggerApply('${job.id}', this)">⚡ Auto Apply</button>
      <a href="${job.apply_url}" target="_blank" class="btn-secondary" style="text-decoration:none;padding:9px 16px;font-size:13px;display:inline-flex;align-items:center">↗ Direct Link</a>
    </div>
  `;
  modal.classList.remove('hidden');
}

function closeModal() {
  const modal = document.getElementById('jobModal');
  if (modal) modal.classList.add('hidden');
}
