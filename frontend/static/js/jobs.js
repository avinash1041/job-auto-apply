let allJobs = [];
let currentPage = 0;
const PAGE_SIZE = 12;

async function searchJobs() {
  const role     = document.getElementById('roleInput')?.value?.trim();
  const location = document.getElementById('locationInput')?.value?.trim() || 'Remote';
  const workType = document.getElementById('workTypeInput')?.value || 'any';
  const exp      = document.getElementById('expInput')?.value || 0;

  if (!role) { showToast('Please enter a job role', 'error'); return; }

  const loader  = document.getElementById('searchLoader');
  const grid    = document.getElementById('jobsGrid');
  const meta    = document.getElementById('jobsMeta');
  const moreRow = document.getElementById('loadMoreRow');

  if (loader) loader.classList.remove('hidden');
  if (grid)   grid.innerHTML = '';
  if (meta)   meta.textContent = '';
  if (moreRow) moreRow.style.display = 'none';

  const res = await apiFetch(
    `/jobs/search?role=${encodeURIComponent(role)}&location=${encodeURIComponent(location)}&work_type=${workType}&experience=${exp}`
  );

  if (loader) loader.classList.add('hidden');
  if (!res) return;

  const data = await res.json();
  allJobs = data.jobs || [];
  currentPage = 0;

  if (meta) meta.textContent = `Found ${allJobs.length} jobs across all platforms`;
  renderJobsPage();

  if (allJobs.length > PAGE_SIZE && moreRow) moreRow.style.display = 'block';
  showToast(`${allJobs.length} jobs found!`, 'success');
}

function renderJobsPage() {
  const grid = document.getElementById('jobsGrid');
  if (!grid) return;

  const slice = allJobs.slice(0, (currentPage + 1) * PAGE_SIZE);

  if (!slice.length) {
    grid.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">◉</div>
        <div class="empty-text">No jobs found. Try a different role or location.</div>
      </div>`;
    return;
  }

  grid.innerHTML = slice.map(j => jobCardHTML(j)).join('');

  // Load more button
  const moreBtn = document.getElementById('loadMoreBtn');
  const moreRow = document.getElementById('loadMoreRow');
  if (moreRow) {
    moreRow.style.display = slice.length < allJobs.length ? 'block' : 'none';
  }
  if (moreBtn) {
    moreBtn.onclick = () => {
      currentPage++;
      renderJobsPage();
    };
  }
}

// Allow Enter key in search inputs
document.addEventListener('DOMContentLoaded', () => {
  ['roleInput','locationInput','expInput'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('keydown', e => { if (e.key === 'Enter') searchJobs(); });
  });
});
