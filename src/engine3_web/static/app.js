/* TalentMesh Controller — Ambrel Gold Fibre Canvas + Scramble Intro + Semantic API */

const state = {
  theme: localStorage.getItem('talentmesh_theme') || 'dark',
  currentView: 'home',
  jobs: [],
  candidates: [],
  lastSearch: null,
  compareTab: 'like',
  selectedRowIndex: -1,
};

// ---------------- Theme Switcher (Dark Ambrel + Light Alabaster) ----------------
function applyTheme(theme) {
  state.theme = theme === 'light' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', state.theme);
  localStorage.setItem('talentmesh_theme', state.theme);
  document.querySelectorAll('[data-theme-choice]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.themeChoice === state.theme);
  });
}

// ---------------- Ambrel Hero Gold Fibre Canvas ----------------
function initFibreCanvas() {
  const canvas = document.getElementById('fibreCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let w = 0;
  let h = 0;
  let phase = 0;

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 1.6);
    w = rect.width;
    h = rect.height;
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resize();
  window.addEventListener('resize', resize);

  const strands = 90;
  function draw() {
    ctx.clearRect(0, 0, w, h);
    const isLight = state.theme === 'light';
    const ox = w * 1.02;
    const oy = h * 0.54;

    for (let i = 0; i < strands; i++) {
      const t = i / (strands - 1);
      const spread = (t - 0.5) * h * 1.15;
      const wave = Math.sin(phase + t * 5.2) * 14;
      const ex = w * 0.46 + Math.sin(t * 9.0) * 28;
      const ey = oy + spread + wave;

      const grad = ctx.createLinearGradient(ox, oy, ex, ey);
      if (isLight) {
        grad.addColorStop(0, 'rgba(183, 121, 31, 0.22)');
        grad.addColorStop(0.6, 'rgba(200, 145, 63, 0.10)');
        grad.addColorStop(1, 'rgba(200, 145, 63, 0.0)');
      } else {
        grad.addColorStop(0, 'rgba(247, 230, 196, 0.45)');
        grad.addColorStop(0.55, 'rgba(231, 189, 100, 0.22)');
        grad.addColorStop(1, 'rgba(165, 110, 54, 0.0)');
      }

      ctx.strokeStyle = grad;
      ctx.lineWidth = 1.0;
      ctx.beginPath();
      ctx.moveTo(ox, oy);
      ctx.quadraticCurveTo(w * 0.74, oy + spread * 0.42 + wave * 0.6, ex, ey);
      ctx.stroke();

      if (i % 4 === 0) {
        ctx.fillStyle = isLight ? 'rgba(183, 121, 31, 0.35)' : 'rgba(247, 230, 196, 0.55)';
        ctx.beginPath();
        ctx.arc(ex + 12, ey, 1.4, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    if (!reduced) {
      phase += 0.014;
      requestAnimationFrame(draw);
    }
  }
  draw();
}

// ---------------- Ambrel Left-to-Right Glyph Scramble Intro ----------------
function runHeroScramble() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const glyphs = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  document.querySelectorAll('.scramble-line').forEach((el, lineIdx) => {
    const target = el.dataset.text || el.textContent;
    let step = 0;
    const delay = lineIdx * 180;
    setTimeout(() => {
      const timer = setInterval(() => {
        step += 0.6;
        el.textContent = target
          .split('')
          .map((ch, idx) => {
            if (ch === ' ' || ch === '-') return ch;
            if (idx < step) return ch;
            return glyphs[Math.floor(Math.random() * glyphs.length)];
          })
          .join('');
        if (step >= target.length) {
          el.textContent = target;
          clearInterval(timer);
        }
      }, 28);
    }, delay);
  });
}

// ---------------- Toast & Navigation ----------------
function showToast(msg, isError = false) {
  const stack = document.getElementById('toastStack');
  const el = document.createElement('div');
  el.className = `toast${isError ? ' error' : ''}`;
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

function switchView(viewName) {
  state.currentView = viewName;
  document.querySelectorAll('.nav-link[data-view], .dash-nav-item[data-view]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.view === viewName);
  });
  document.querySelectorAll('.view').forEach((sec) => {
    sec.classList.toggle('active', sec.id === `view-${viewName}`);
  });
  document.getElementById('mobileNav').hidden = true;
  window.scrollTo({ top: 0, behavior: 'smooth' });

  if (viewName === 'candidates') loadCandidatesTable();
  if (viewName === 'jobs') renderJobsGrid();
  if (viewName === 'benchmarks') loadBenchmarkHistory();
}

async function apiFetch(url, options = {}) {
  const resp = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.error || data.detail || `Request failed (${resp.status})`);
  }
  return data;
}

// ---------------- Overview & Jobs ----------------
async function refreshOverview() {
  const data = await apiFetch('/api/overview');
  document.getElementById('kpiCandidates').textContent = data.total_candidates.toLocaleString();
  document.getElementById('kpiJobs').textContent = String(data.total_jobs);
  document.getElementById('kpiLatency').textContent =
    data.avg_response_ms < 1000 ? `${data.avg_response_ms} ms` : `${(data.avg_response_ms / 1000).toFixed(2)}s`;

  const idxLabel = data.indexes_enabled ? 'Indexed' : 'Unindexed';
  document.getElementById('datasetPillText').textContent = `${data.total_candidates.toLocaleString()} Profiles · ${idxLabel}`;
  document.getElementById('indexStateChip').textContent = idxLabel;
}

async function loadJobs() {
  const data = await apiFetch('/api/jobs');
  state.jobs = data.items || [];
  const opts = state.jobs.map((j) => `<option value="${j.job_id}">${escapeHtml(j.title)}</option>`).join('');
  document.getElementById('homeJobSelect').innerHTML = `<option value="">Any Job Role</option>${opts}`;
  document.getElementById('labJobSelect').innerHTML = `<option value="">Free-Text Query Mode</option>${opts}`;
  renderJobsGrid();
}

// ---------------- Search & Rendering ----------------
async function executeSearch({ query, job_id, min_gpa, top_k, randomize_db_order = false, source = 'home' }) {
  const errBanner = document.getElementById('labErrorBanner');
  if (errBanner) errBanner.hidden = true;

  try {
    const data = await apiFetch('/api/search', {
      method: 'POST',
      body: JSON.stringify({
        query: query || null,
        job_id: job_id ? Number(job_id) : null,
        min_gpa: Number(min_gpa || 0),
        top_k: Number(top_k || 10),
        randomize_db_order,
        compare_like: true,
      }),
    });
    state.lastSearch = data;
    renderHomeTopCandidates(data);
    renderLabResults(data);
    refreshOverview();
  } catch (err) {
    if (source === 'lab' && errBanner) {
      errBanner.textContent = err.message;
      errBanner.hidden = false;
    }
    showToast(err.message, true);
  }
}

function renderHomeTopCandidates(searchData) {
  const container = document.getElementById('homeTopCandidates');
  const subtitle = document.getElementById('homeMatchSubtitle');
  const bannerTitle = document.getElementById('insightTitle');
  const bannerDetail = document.getElementById('insightDetail');

  if (!searchData || !searchData.results || searchData.results.length === 0) {
    subtitle.textContent = searchData?.message || 'No matching candidates';
    container.innerHTML = `<div class="empty-box"><strong>${escapeHtml(searchData?.empty_state || 'NO_RESULTS')}</strong><p>${escapeHtml(searchData?.message || 'No candidates matched the active filters.')}</p></div>`;
    return;
  }

  const top3 = searchData.results.slice(0, 3);
  subtitle.textContent = `Showing top ${top3.length} of ${searchData.qualified_count.toLocaleString()} qualified (${searchData.timings_ms.total} ms)`;
  container.innerHTML = top3.map((c) => buildCandidateRowHtml(c, false)).join('');
  attachCandidateRowListeners(container, top3);

  const rescued = searchData.rescued_by_semantic || 0;
  const likeCount = (searchData.like_baseline || []).length;
  bannerTitle.textContent =
    rescued > 0
      ? `Semantic matching rescued ${rescued} candidate${rescued > 1 ? 's' : ''} missed by SQL LIKE`
      : 'Semantic cosine ranking active';
  bannerDetail.textContent = `Top-${searchData.results.length} returned in ${searchData.timings_ms.total} ms · SQL LIKE returned ${likeCount} match${likeCount === 1 ? '' : 'es'}.`;
}

function renderLabResults(searchData) {
  const semList = document.getElementById('labSemanticList');
  const rescuedBadge = document.getElementById('rescuedBadge');
  const timingsEl = document.getElementById('labTimings');
  if (!searchData) return;

  const t = searchData.timings_ms;
  timingsEl.innerHTML = `
    <span class="mono-chip">Embed: ${t.embed} ms</span>
    <span class="mono-chip">DB Fetch: ${t.db_fetch} ms</span>
    <span class="mono-chip">Cosine: ${t.scoring} ms</span>
    <span class="mono-chip">Heap: ${t.ranking} ms</span>
    <span class="mono-chip">Total: ${t.total} ms</span>
  `;

  if (!searchData.results || searchData.results.length === 0) {
    rescuedBadge.textContent = '0 Rescued';
    semList.innerHTML = `<div class="empty-box"><strong>Nothing Found (${escapeHtml(searchData.empty_state || 'EMPTY')})</strong><p>${escapeHtml(searchData.message || 'Try lowering Min. GPA or broadening your search.')}</p></div>`;
    renderBaselineComparison(searchData);
    return;
  }

  rescuedBadge.textContent = `${searchData.rescued_by_semantic} Missed by LIKE`;
  semList.innerHTML = searchData.results.map((c) => buildCandidateRowHtml(c, true)).join('');
  attachCandidateRowListeners(semList, searchData.results);
  renderBaselineComparison(searchData);
}

function renderBaselineComparison(searchData) {
  const baseList = document.getElementById('labBaselineList');
  if (!searchData) return;

  if (state.compareTab === 'like') {
    const likes = searchData.like_baseline || [];
    if (likes.length === 0) {
      baseList.innerHTML = `<div class="empty-box"><strong>SQL LIKE returned 0 rows</strong><p>Exact substring <code>LIKE '%${escapeHtml(searchData.query)}%'</code> failed due to vocabulary mismatch.</p></div>`;
      return;
    }
    baseList.innerHTML = likes
      .map(
        (c) => `
      <div class="cand-row">
        <div class="cand-left">
          <div class="cand-avatar">#${c.rank}</div>
          <div>
            <div class="cand-name">${escapeHtml(c.name)}</div>
            <div class="cand-meta">${escapeHtml(c.branch)} · ${c.graduation_year} · GPA ${c.gpa.toFixed(2)}</div>
          </div>
        </div>
        <div class="cand-right">
          <div class="skill-tags">${renderSkillTags(c.skills, 2)}</div>
          <span class="mono-chip">Unranked</span>
        </div>
      </div>`
      )
      .join('');
  } else {
    const dbOrder = searchData.db_insertion_order_comparison || [];
    if (dbOrder.length === 0) {
      baseList.innerHTML = `<div class="empty-box">No records to compare.</div>`;
      return;
    }
    baseList.innerHTML = dbOrder
      .map(
        (row) => `
      <div class="cand-row">
        <div class="cand-left">
          <div class="cand-avatar">DB#${row.db_row_position}</div>
          <div>
            <div class="cand-name">${escapeHtml(row.name)} <span class="cand-meta">(ID ${row.candidate_id})</span></div>
            <div class="cand-meta">Raw DB Row #${row.db_row_position} · GPA ${Number(row.gpa).toFixed(2)}</div>
          </div>
        </div>
        <div class="cand-right">
          <span class="mono-chip">App Rank #${row.semantic_rank}</span>
          <span class="score-pill">${row.similarity_pct.toFixed(1)}%</span>
        </div>
      </div>`
      )
      .join('');
  }
}

function buildCandidateRowHtml(c, showRankBadge = false) {
  const initials = c.name.split(' ').slice(0, 2).map((p) => p[0] || '').join('').toUpperCase();
  const scoreClass = c.similarity_pct >= 65 ? '' : 'mid';
  const rescuedBadge = !c.found_by_like && showRankBadge ? `<span class="rescued-tag">Semantic Match</span>` : '';
  return `
    <div class="cand-row" data-cid="${c.candidate_id}">
      <div class="cand-left">
        <div class="cand-avatar">${showRankBadge ? `#${c.rank}` : initials}</div>
        <div>
          <div class="cand-name">${escapeHtml(c.name)} ${rescuedBadge}</div>
          <div class="cand-meta">${escapeHtml(c.branch)} · ${c.graduation_year} · GPA ${Number(c.gpa).toFixed(2)}</div>
        </div>
      </div>
      <div class="cand-right">
        <div class="skill-tags">${renderSkillTags(c.skills, 2)}</div>
        <span class="score-pill ${scoreClass}">${c.similarity_pct.toFixed(1)}%</span>
      </div>
    </div>`;
}

function renderSkillTags(skillsText, maxTags = 3) {
  return skillsText
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
    .slice(0, maxTags)
    .map((s) => `<span class="skill-chip">${escapeHtml(s)}</span>`)
    .join('');
}

function attachCandidateRowListeners(container, items) {
  container.querySelectorAll('.cand-row[data-cid]').forEach((row) => {
    row.addEventListener('click', () => {
      const cid = Number(row.dataset.cid);
      const item = items.find((x) => x.candidate_id === cid);
      if (item) openCandidateDrawer(item);
    });
  });
}

// ---------------- Drawer & Modals ----------------
function openCandidateDrawer(c) {
  document.getElementById('drawerCid').textContent = `Candidate ID #${c.candidate_id}`;
  document.getElementById('drawerName').textContent = c.name;
  const conceptsHtml = (c.matched_concepts || []).map((label) => `<span class="skill-chip">${escapeHtml(label)}</span>`).join('');

  document.getElementById('drawerBody').innerHTML = `
    <div class="drawer-box">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong>Cosine Similarity</strong>
        <span class="score-pill">${c.similarity_pct.toFixed(1)}%</span>
      </div>
      <div class="meter-track"><div class="meter-fill" style="width:${Math.min(100, c.similarity_pct)}%"></div></div>
      <p class="bento-sub" style="margin-top:8px;">4-decimal key: <code>${c.score_4dp}</code> · Raw DB Row #${c.db_row_position}</p>
    </div>

    <div class="drawer-box">
      <strong>Deterministic Tie-Break Keys</strong>
      <p class="bento-sub" style="margin-top:6px;">
        1. Score (4dp): <code>${c.score_4dp}</code><br/>
        2. GPA: <code>${Number(c.gpa).toFixed(2)}</code><br/>
        3. Graduation Year: <code>${c.graduation_year}</code><br/>
        4. Candidate ID: <code>#${c.candidate_id}</code>
      </p>
    </div>

    <div>
      <strong>Skills &amp; Matched Concepts</strong>
      <div class="skill-tags" style="margin-top:8px;">${renderSkillTags(c.skills, 8)}</div>
      ${conceptsHtml ? `<div class="skill-tags" style="margin-top:8px;">${conceptsHtml}</div>` : ''}
    </div>

    <div>
      <strong>Profile Summary</strong>
      <p class="bento-sub">${escapeHtml(c.summary || 'No summary provided.')}</p>
    </div>

    <div class="btn-row">
      <button type="button" class="btn-subtle" id="drawerEditCandBtn">Edit Profile</button>
      <button type="button" class="btn-subtle" id="drawerTestCandBtn">Test in Search Lab</button>
      <button type="button" class="btn-subtle" id="drawerDeleteCandBtn" style="color:var(--err-ink);">Delete</button>
    </div>
  `;

  document.getElementById('drawerEditCandBtn').addEventListener('click', () => {
    closeCandidateDrawer();
    openCandidateModal('edit', c);
  });
  document.getElementById('drawerTestCandBtn').addEventListener('click', () => {
    closeCandidateDrawer();
    document.getElementById('labQueryInput').value = c.skills;
    document.getElementById('labJobSelect').value = '';
    switchView('search');
    executeSearch({ query: c.skills, min_gpa: 0, top_k: 10, source: 'lab' });
  });
  document.getElementById('drawerDeleteCandBtn').addEventListener('click', async () => {
    await deleteCandidateById(c.candidate_id, c.name);
    closeCandidateDrawer();
  });

  document.getElementById('drawerBackdrop').classList.add('open');
  document.getElementById('candidateDrawer').classList.add('open');
}

function closeCandidateDrawer() {
  document.getElementById('drawerBackdrop').classList.remove('open');
  document.getElementById('candidateDrawer').classList.remove('open');
}

async function loadCandidatesTable() {
  const data = await apiFetch('/api/candidates?limit=100&offset=0');
  state.candidates = data.items || [];
  document.getElementById('candTotalLabel').textContent = `Showing ${state.candidates.length} of ${data.total.toLocaleString()} total`;
  renderCandidatesTableRows(state.candidates);
}

function renderCandidatesTableRows(items) {
  const tbody = document.getElementById('candidatesTableBody');
  tbody.innerHTML = items
    .map(
      (c) => `
    <tr>
      <td><code>#${c.candidate_id}</code></td>
      <td><strong>${escapeHtml(c.name)}</strong></td>
      <td>${escapeHtml(c.branch)}</td>
      <td><div class="skill-tags">${renderSkillTags(c.skills, 3)}</div></td>
      <td>${Number(c.gpa).toFixed(2)}</td>
      <td>${c.graduation_year}</td>
      <td><span class="mono-chip">${c.embedding_dim}d</span></td>
      <td>
        <div class="btn-row">
          <button type="button" class="link-gold test-cand-btn" data-skills="${escapeHtml(c.skills)}">Test</button>
          <button type="button" class="link-gold edit-cand-btn" data-cid="${c.candidate_id}">Edit</button>
          <button type="button" class="link-gold del-cand-btn" data-cid="${c.candidate_id}" data-name="${escapeHtml(c.name)}" style="color:var(--err-ink);">Delete</button>
        </div>
      </td>
    </tr>`
    )
    .join('');

  tbody.querySelectorAll('.test-cand-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.getElementById('labQueryInput').value = btn.dataset.skills;
      document.getElementById('labJobSelect').value = '';
      switchView('search');
      executeSearch({ query: btn.dataset.skills, min_gpa: 0, top_k: 10, source: 'lab' });
    });
  });

  tbody.querySelectorAll('.edit-cand-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const c = await apiFetch(`/api/candidates/${btn.dataset.cid}`);
      openCandidateModal('edit', c);
    });
  });

  tbody.querySelectorAll('.del-cand-btn').forEach((btn) => {
    btn.addEventListener('click', () => deleteCandidateById(Number(btn.dataset.cid), btn.dataset.name));
  });
}

async function deleteCandidateById(cid, name) {
  try {
    await apiFetch(`/api/candidates/${cid}`, { method: 'DELETE' });
    await refreshOverview();
    if (state.currentView === 'candidates') await loadCandidatesTable();
    if (state.lastSearch) {
      await executeSearch({
        query: state.lastSearch.query,
        job_id: state.lastSearch.job_id,
        min_gpa: state.lastSearch.min_gpa,
        top_k: state.lastSearch.top_k,
        source: 'home',
      });
    }
    showToast(`Deleted candidate #${cid} (${name}).`);
  } catch (err) {
    showToast(err.message, true);
  }
}

function openCandidateModal(mode = 'create', cand = null) {
  document.getElementById('candFormError').hidden = true;
  document.getElementById('candFormMode').value = mode;
  document.getElementById('candidateModalTitle').textContent = mode === 'edit' ? `Edit Candidate #${cand.candidate_id}` : 'Add Candidate';

  const idInput = document.getElementById('candIdInput');
  idInput.value = cand ? cand.candidate_id : Math.floor(10001 + Math.random() * 89000);
  idInput.readOnly = mode === 'edit';

  document.getElementById('candNameInput').value = cand ? cand.name : '';
  document.getElementById('candBranchInput').value = cand ? cand.branch : 'B.Tech CSE';
  document.getElementById('candGpaInput').value = cand ? cand.gpa : '';
  document.getElementById('candYearInput').value = cand ? cand.graduation_year : 2025;
  document.getElementById('candSkillsInput').value = cand ? cand.skills : '';
  document.getElementById('candSummaryInput').value = cand ? cand.summary : '';
  document.getElementById('candidateModalBackdrop').hidden = false;
}

function closeCandidateModal() {
  document.getElementById('candidateModalBackdrop').hidden = true;
}

function renderJobsGrid() {
  const grid = document.getElementById('jobsGrid');
  grid.innerHTML = state.jobs
    .map(
      (j) => `
    <div class="surface-card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <span class="mono-chip">Job #${j.job_id}</span>
        <span class="bento-sub">Min GPA: ${Number(j.min_gpa).toFixed(1)}</span>
      </div>
      <h3>${escapeHtml(j.title)}</h3>
      <p class="bento-sub" style="margin:6px 0 12px;">${escapeHtml(j.description || 'No description.')}</p>
      <div class="skill-tags" style="margin-bottom:14px;">${renderSkillTags(j.required_skills, 4)}</div>
      <div class="btn-row">
        <button type="button" class="action-submit-btn match-job-btn" data-jid="${j.job_id}" style="flex:1;justify-content:center;">
          <span>Find Best Matches</span>
          <span>&rarr;</span>
        </button>
        <button type="button" class="btn-subtle del-job-btn" data-jid="${j.job_id}" style="color:var(--err-ink);">Delete</button>
      </div>
    </div>`
    )
    .join('');

  grid.querySelectorAll('.del-job-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        await apiFetch(`/api/jobs/${btn.dataset.jid}`, { method: 'DELETE' });
        await loadJobs();
        await refreshOverview();
        showToast(`Deleted Job #${btn.dataset.jid}.`);
      } catch (err) {
        showToast(err.message, true);
      }
    });
  });

  grid.querySelectorAll('.match-job-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const jid = btn.dataset.jid;
      const job = state.jobs.find((x) => String(x.job_id) === String(jid));
      document.getElementById('labJobSelect').value = jid;
      document.getElementById('labQueryInput').value = '';
      document.getElementById('labMinGpa').value = job ? job.min_gpa : 0;
      switchView('search');
      executeSearch({ query: '', job_id: jid, min_gpa: job ? job.min_gpa : 0, top_k: 10, source: 'lab' });
    });
  });
}

// ---------------- Benchmarks ----------------
async function runLiveBenchmark() {
  showToast('Running 100 vs 10,000 × (Unindexed/Indexed) benchmark...');
  try {
    const data = await apiFetch('/api/benchmark/run', {
      method: 'POST',
      body: JSON.stringify({ query_text: 'Backend JavaScript', min_gpa: 8.0, sizes: [100, 10000] }),
    });
    document.getElementById('benchObservationText').textContent = data.observation;
    loadBenchmarkHistory();
    showToast('4-matrix benchmark completed!');
  } catch (err) {
    showToast(err.message, true);
  }
}

async function loadBenchmarkHistory() {
  const data = await apiFetch('/api/benchmark/history?limit=20');
  const tbody = document.getElementById('benchHistoryTableBody');
  const items = data.items || [];
  if (items.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" style="text-align:center;color:var(--ink-muted);">No benchmark runs recorded yet. Click "Run 4-Matrix Benchmark".</td></tr>`;
    return;
  }
  tbody.innerHTML = items
    .map(
      (r) => `
    <tr>
      <td>#${r.run_id}</td>
      <td>${Number(r.dataset_size).toLocaleString()}</td>
      <td>${r.indexed ? 'Indexed' : 'No Index'}</td>
      <td>${Number(r.min_gpa_applied).toFixed(1)}</td>
      <td>${Number(r.db_fetch_ms).toFixed(2)}</td>
      <td>${Number(r.scoring_ms).toFixed(2)}</td>
      <td>${Number(r.ranking_ms).toFixed(2)}</td>
      <td><strong>${Number(r.total_ms).toFixed(2)}</strong></td>
      <td><span class="chip-gold">${r.total_ms < 3000 ? 'PASS' : 'SLOW'}</span></td>
    </tr>`
    )
    .join('');
}

async function seedDataset(count, indexed = true) {
  showToast(`Generating ${count.toLocaleString()} synthetic profiles...`);
  try {
    await apiFetch('/api/datasets/seed', {
      method: 'POST',
      body: JSON.stringify({ count, indexed }),
    });
    await refreshOverview();
    if (state.currentView === 'candidates') await loadCandidatesTable();
    showToast(`Ready: ${count.toLocaleString()} synthetic profiles.`);
  } catch (err) {
    showToast(err.message, true);
  }
}

function escapeHtml(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

// ---------------- Event Wiring ----------------
document.addEventListener('DOMContentLoaded', async () => {
  applyTheme(state.theme);
  initFibreCanvas();
  runHeroScramble();

  document.querySelectorAll('[data-theme-choice]').forEach((btn) => {
    btn.addEventListener('click', () => applyTheme(btn.dataset.themeChoice));
  });

  document.querySelectorAll('.nav-link[data-view], .dash-nav-item[data-view], .ambrel-brand[data-nav]').forEach((el) => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      switchView(el.dataset.view || el.dataset.nav);
    });
  });

  document.getElementById('mobileMenuBtn').addEventListener('click', () => {
    const mob = document.getElementById('mobileNav');
    mob.hidden = !mob.hidden;
  });

  document.getElementById('navQuickSearchBtn').addEventListener('click', () => {
    document.getElementById('dashboardCard').scrollIntoView({ behavior: 'smooth' });
  });
  document.getElementById('heroStartBtn').addEventListener('click', () => {
    document.getElementById('dashboardCard').scrollIntoView({ behavior: 'smooth' });
  });
  document.getElementById('heroBenchBtn').addEventListener('click', () => {
    switchView('benchmarks');
    runLiveBenchmark();
  });

  document.getElementById('homeSearchForm').addEventListener('submit', (e) => {
    e.preventDefault();
    executeSearch({
      query: document.getElementById('homeQueryInput').value,
      job_id: document.getElementById('homeJobSelect').value,
      min_gpa: document.getElementById('homeMinGpaSelect').value,
      top_k: 10,
      source: 'home',
    });
  });

  document.getElementById('homeJobSelect').addEventListener('change', (e) => {
    const jid = e.target.value;
    if (jid) {
      document.getElementById('homeQueryInput').value = '';
      executeSearch({
        query: '',
        job_id: jid,
        min_gpa: document.getElementById('homeMinGpaSelect').value,
        top_k: 10,
        source: 'home',
      });
    }
  });

  document.getElementById('homeQueryInput').addEventListener('input', () => {
    if (document.getElementById('homeJobSelect').value) {
      document.getElementById('homeJobSelect').value = '';
    }
  });

  document.querySelectorAll('.opp-tile[data-preset]').forEach((tile) => {
    tile.addEventListener('click', () => {
      document.getElementById('homeQueryInput').value = tile.dataset.preset;
      document.getElementById('homeJobSelect').value = '';
      executeSearch({
        query: tile.dataset.preset,
        min_gpa: document.getElementById('homeMinGpaSelect').value,
        top_k: 10,
        source: 'home',
      });
    });
  });

  document.getElementById('viewAllSearchBtn').addEventListener('click', () => {
    document.getElementById('labQueryInput').value = document.getElementById('homeQueryInput').value;
    document.getElementById('labMinGpa').value = document.getElementById('homeMinGpaSelect').value;
    switchView('search');
    executeSearch({
      query: document.getElementById('labQueryInput').value,
      job_id: document.getElementById('labJobSelect').value,
      min_gpa: document.getElementById('labMinGpa').value,
      top_k: document.getElementById('labTopK').value,
      source: 'lab',
    });
  });

  document.getElementById('labSearchForm').addEventListener('submit', (e) => {
    e.preventDefault();
    executeSearch({
      query: document.getElementById('labQueryInput').value,
      job_id: document.getElementById('labJobSelect').value,
      min_gpa: document.getElementById('labMinGpa').value,
      top_k: document.getElementById('labTopK').value,
      randomize_db_order: document.getElementById('labRandomizeDb').checked,
      source: 'lab',
    });
  });

  document.getElementById('labJobSelect').addEventListener('change', (e) => {
    const jid = e.target.value;
    if (jid) {
      const job = state.jobs.find((x) => String(x.job_id) === String(jid));
      document.getElementById('labQueryInput').value = '';
      if (job && Number(document.getElementById('labMinGpa').value || 0) === 0) {
        document.getElementById('labMinGpa').value = job.min_gpa;
      }
      executeSearch({
        query: '',
        job_id: jid,
        min_gpa: document.getElementById('labMinGpa').value,
        top_k: document.getElementById('labTopK').value,
        randomize_db_order: document.getElementById('labRandomizeDb').checked,
        source: 'lab',
      });
    }
  });

  document.getElementById('labQueryInput').addEventListener('input', () => {
    if (document.getElementById('labJobSelect').value) {
      document.getElementById('labJobSelect').value = '';
    }
  });

  document.querySelectorAll('.mini-seg[data-compare-tab]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.compareTab = btn.dataset.compareTab;
      document.querySelectorAll('.mini-seg[data-compare-tab]').forEach((b) => b.classList.toggle('active', b === btn));
      renderBaselineComparison(state.lastSearch);
    });
  });

  document.getElementById('closeDrawerBtn').addEventListener('click', closeCandidateDrawer);
  document.getElementById('drawerBackdrop').addEventListener('click', closeCandidateDrawer);

  document.getElementById('openAddCandidateBtn').addEventListener('click', () => openCandidateModal('create'));
  document.getElementById('closeCandidateModalBtn').addEventListener('click', closeCandidateModal);
  document.getElementById('cancelCandidateModalBtn').addEventListener('click', closeCandidateModal);

  document.getElementById('candidateForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = document.getElementById('candFormError');
    errEl.hidden = true;
    const mode = document.getElementById('candFormMode').value;
    const cid = Number(document.getElementById('candIdInput').value);
    const body = {
      candidate_id: cid,
      name: document.getElementById('candNameInput').value,
      branch: document.getElementById('candBranchInput').value,
      gpa: Number(document.getElementById('candGpaInput').value),
      graduation_year: Number(document.getElementById('candYearInput').value),
      skills: document.getElementById('candSkillsInput').value,
      summary: document.getElementById('candSummaryInput').value,
    };
    try {
      await apiFetch(mode === 'edit' ? `/api/candidates/${cid}` : '/api/candidates', {
        method: mode === 'edit' ? 'PUT' : 'POST',
        body: JSON.stringify(body),
      });
      closeCandidateModal();
      await loadCandidatesTable();
      await refreshOverview();
      showToast(`Candidate #${cid} saved & vector updated.`);
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    }
  });

  document.getElementById('candFilterInput').addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase().trim();
    const filtered = state.candidates.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.skills.toLowerCase().includes(q) ||
        c.branch.toLowerCase().includes(q)
    );
    renderCandidatesTableRows(filtered);
  });

  document.getElementById('openAddJobBtn').addEventListener('click', () => {
    document.getElementById('jobFormError').hidden = true;
    document.getElementById('jobIdInput').value = Math.floor(100 + Math.random() * 900);
    document.getElementById('jobModalBackdrop').hidden = false;
  });
  document.getElementById('closeJobModalBtn').addEventListener('click', () => {
    document.getElementById('jobModalBackdrop').hidden = true;
  });
  document.getElementById('cancelJobModalBtn').addEventListener('click', () => {
    document.getElementById('jobModalBackdrop').hidden = true;
  });

  document.getElementById('jobForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = document.getElementById('jobFormError');
    errEl.hidden = true;
    try {
      const body = {
        job_id: Number(document.getElementById('jobIdInput').value),
        title: document.getElementById('jobTitleInput').value,
        department: document.getElementById('jobDeptInput').value,
        min_gpa: Number(document.getElementById('jobMinGpaInput').value || 0),
        required_skills: document.getElementById('jobSkillsInput').value,
        description: document.getElementById('jobDescInput').value,
      };
      await apiFetch('/api/jobs', { method: 'POST', body: JSON.stringify(body) });
      document.getElementById('jobModalBackdrop').hidden = true;
      await loadJobs();
      await refreshOverview();
      showToast('Job posting published & embedded.');
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    }
  });

  document.getElementById('homeRunBenchBtn').addEventListener('click', runLiveBenchmark);
  document.getElementById('benchPageRunBtn').addEventListener('click', runLiveBenchmark);
  document.getElementById('seed100Btn').addEventListener('click', () => seedDataset(100, true));
  document.getElementById('seed10kBtn').addEventListener('click', () => seedDataset(10000, true));
  document.getElementById('settingsSeed100').addEventListener('click', () => seedDataset(100, true));
  document.getElementById('settingsSeed10k').addEventListener('click', () => seedDataset(10000, true));
  document.getElementById('settingsSeed10kNoIdx').addEventListener('click', () => seedDataset(10000, false));

  await Promise.all([refreshOverview(), loadJobs()]);
  await executeSearch({ query: 'Backend JavaScript', min_gpa: 0, top_k: 10, source: 'home' });
});
