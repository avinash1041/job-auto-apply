async function handleResumeUpload(e) {
  const file = e.target.files[0];
  if (file) uploadResume(file);
}

async function uploadResume(file) {
  const progress = document.getElementById('uploadProgress');
  const fill     = document.getElementById('progressFill');
  const label    = document.getElementById('progressLabel');
  const parsed   = document.getElementById('parsedCard');

  if (progress) progress.classList.remove('hidden');
  if (fill)  fill.style.width = '20%';
  if (label) label.textContent = 'Uploading resume...';

  const formData = new FormData();
  formData.append('file', file);

  try {
    if (fill) fill.style.width = '50%';
    if (label) label.textContent = 'Parsing with AI...';

    const res = await fetch('/api/v1/resumes/upload', {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${getToken()}` },
      body: formData,
    });

    if (fill) fill.style.width = '100%';

    if (!res.ok) {
      const err = await res.json();
      showToast(err.detail || 'Upload failed', 'error');
      if (progress) progress.classList.add('hidden');
      return;
    }

    const data = await res.json();
    if (label) label.textContent = '✅ Resume uploaded and parsed!';
    showToast('Resume uploaded successfully!', 'success');

    if (data.parsed && parsed) {
      parsed.classList.remove('hidden');
      renderParsedData(data.parsed);
    }

    setTimeout(() => {
      if (progress) progress.classList.add('hidden');
      loadResumes();
    }, 1500);

  } catch (e) {
    showToast('Upload failed: ' + e.message, 'error');
    if (progress) progress.classList.add('hidden');
  }
}

function renderParsedData(p) {
  const grid = document.getElementById('parsedGrid');
  if (!grid) return;

  const items = [
    { key: 'Name',        val: p.full_name || '—' },
    { key: 'Email',       val: p.email || '—' },
    { key: 'Phone',       val: p.phone || '—' },
    { key: 'Experience',  val: p.years_experience != null ? p.years_experience + ' years' : '—' },
    { key: 'Summary',     val: p.summary ? p.summary.slice(0, 120) + (p.summary.length > 120 ? '...' : '') : '—' },
  ];

  const skillsHTML = p.skills?.length
    ? `<div class="parsed-item" style="grid-column:1/-1">
        <div class="parsed-key">Skills</div>
        <div class="skill-chips">${p.skills.map(s => `<span class="skill-chip">${s}</span>`).join('')}</div>
       </div>`
    : '';

  const titlesHTML = p.job_titles?.length
    ? `<div class="parsed-item"><div class="parsed-key">Job Titles</div><div class="parsed-value">${p.job_titles.join(', ')}</div></div>`
    : '';

  grid.innerHTML = items.map(i => `
    <div class="parsed-item">
      <div class="parsed-key">${i.key}</div>
      <div class="parsed-value">${i.val}</div>
    </div>
  `).join('') + titlesHTML + skillsHTML;
}

async function loadResumes() {
  const tbody = document.getElementById('resumeTable');
  if (!tbody) return;

  const res = await apiFetch('/resumes/');
  if (!res) return;
  const resumes = await res.json();

  if (!resumes.length) {
    tbody.innerHTML = '<tr><td colspan="4" class="empty-row">No resumes uploaded yet</td></tr>';
    return;
  }

  tbody.innerHTML = resumes.map(r => `
    <tr>
      <td>📄 ${r.file_name}</td>
      <td>${r.ats_score ? r.ats_score + '%' : '—'}</td>
      <td>${formatDate(r.created_at)}</td>
      <td>
        <button class="btn-secondary" style="font-size:12px;padding:5px 10px"
          onclick="viewResumeParsed('${r.id}')">View Parsed</button>
      </td>
    </tr>
  `).join('');
}

async function viewResumeParsed(resumeId) {
  const res = await apiFetch(`/resumes/${resumeId}`);
  if (!res) return;
  const data = await res.json();

  const card = document.getElementById('parsedCard');
  if (card) {
    card.classList.remove('hidden');
    renderParsedData(data.parsed || {});
    card.scrollIntoView({ behavior: 'smooth' });
  }
}
