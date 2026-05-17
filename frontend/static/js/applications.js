let currentFilter = 'all';
let currentPage   = 0;
const PER_PAGE    = 15;

async function loadApplications(page = 0) {
  const tbody = document.getElementById('appsTable');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="8" class="empty-row">Loading...</td></tr>';

  const status = currentFilter !== 'all' ? `&status=${currentFilter}` : '';
  const res = await apiFetch(`/applications/?skip=${page * PER_PAGE}&limit=${PER_PAGE}${status}`);
  if (!res) return;

  const apps = await res.json();

  if (!apps.length) {
    tbody.innerHTML = '<tr><td colspan="8" class="empty-row">No applications found</td></tr>';
    renderPagination(page, false);
    return;
  }

  tbody.innerHTML = apps.map(a => `
    <tr>
      <td><strong>${a.job.title}</strong></td>
      <td>${a.job.company}</td>
      <td><span class="job-tag platform">${a.job.platform}</span></td>
      <td>${a.job.location || '—'}</td>
      <td class="job-score ${scoreColor(a.match_score)}">${a.match_score ? a.match_score + '%' : '—'}</td>
      <td>${statusBadge(a.status)}</td>
      <td>${formatDate(a.applied_at || a.created_at)}</td>
      <td>
        <a href="${a.job.apply_url}" target="_blank" class="link-sm">↗ View</a>
      </td>
    </tr>
  `).join('');

  renderPagination(page, apps.length === PER_PAGE);
}

function filterApps(status, btn) {
  currentFilter = status;
  currentPage   = 0;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  loadApplications(0);
}

function renderPagination(page, hasMore) {
  const el = document.getElementById('pagination');
  if (!el) return;
  const btns = [];
  if (page > 0) btns.push(`<button class="page-btn" onclick="goPage(${page-1})">← Prev</button>`);
  btns.push(`<span class="page-btn active">Page ${page + 1}</span>`);
  if (hasMore) btns.push(`<button class="page-btn" onclick="goPage(${page+1})">Next →</button>`);
  el.innerHTML = btns.join('');
}

function goPage(p) {
  currentPage = p;
  loadApplications(p);
}
