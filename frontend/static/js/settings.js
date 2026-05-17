async function loadSettings() {
  const res = await apiFetch('/preferences/');
  if (!res) return;
  const prefs = await res.json();

  if (prefs.preferred_roles)
    document.getElementById('prefRoles').value = prefs.preferred_roles.join(', ');
  if (prefs.preferred_locations)
    document.getElementById('prefLocations').value = prefs.preferred_locations.join(', ');
  if (prefs.work_type)
    document.getElementById('prefWorkType').value = prefs.work_type;
  if (prefs.salary_min)
    document.getElementById('prefSalMin').value = prefs.salary_min;
  if (prefs.salary_max)
    document.getElementById('prefSalMax').value = prefs.salary_max;
  if (prefs.daily_limit)
    document.getElementById('prefLimit').value = prefs.daily_limit;
  if (prefs.naukri_email)
    document.getElementById('naukriEmail').value = prefs.naukri_email;
  if (prefs.linkedin_email)
    document.getElementById('linkedinEmail').value = prefs.linkedin_email;
}

async function saveSettings() {
  const rolesRaw = document.getElementById('prefRoles').value;
  const locsRaw  = document.getElementById('prefLocations').value;

  const payload = {
    preferred_roles:     rolesRaw.split(',').map(s => s.trim()).filter(Boolean),
    preferred_locations: locsRaw.split(',').map(s => s.trim()).filter(Boolean),
    work_type:           document.getElementById('prefWorkType').value,
    salary_min:          parseFloat(document.getElementById('prefSalMin').value) || null,
    salary_max:          parseFloat(document.getElementById('prefSalMax').value) || null,
    daily_limit:         parseInt(document.getElementById('prefLimit').value) || 50,
    naukri_email:        document.getElementById('naukriEmail').value || null,
    naukri_password:     document.getElementById('naukriPass').value || null,
    linkedin_email:      document.getElementById('linkedinEmail').value || null,
    linkedin_password:   document.getElementById('linkedinPass').value || null,
  };

  const res = await apiFetch('/preferences/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

  if (!res) return;
  if (res.ok) {
    showToast('Settings saved!', 'success');
    const msg = document.getElementById('saveMsg');
    if (msg) {
      msg.classList.remove('hidden');
      setTimeout(() => msg.classList.add('hidden'), 3000);
    }
  } else {
    const err = await res.json();
    showToast(err.detail || 'Save failed', 'error');
  }
}
