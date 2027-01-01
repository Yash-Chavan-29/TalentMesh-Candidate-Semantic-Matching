/* TalentMesh Admin Console */
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let cachedJobs = [];

function toast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.hidden = true; }, 3200);
}

function initTheme() {
  const saved = localStorage.getItem("tm_theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  $("themeToggle").textContent = saved === "dark" ? "Light" : "Dark";
  $("themeToggle").addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("tm_theme", next);
    $("themeToggle").textContent = next === "dark" ? "Light" : "Dark";
  });
}

function openModal(title, html) {
  $("modalTitle").textContent = title;
  $("modalBody").innerHTML = html;
  $("modalBackdrop").hidden = false;
}
function closeModal() { $("modalBackdrop").hidden = true; }

function switchTab(name) {
  document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".admin-view").forEach((v) => v.classList.toggle("active", v.id === `tab-${name}`));
  if (name === "candidates") loadCandidates();
  if (name === "jobs") loadJobs();
  if (name === "benchmarks") loadBenchHistory();
}

async function checkSession() {
  const res = await fetch("/api/admin/session");
  const data = await res.json();
  if (data.authenticated) {
    showAdmin();
  } else {
    $("loginView").hidden = false;
    $("adminApp").hidden = true;
    $("adminNav").hidden = true;
    $("logoutBtn").hidden = true;
  }
}

async function showAdmin() {
  $("loginView").hidden = true;
  $("adminApp").hidden = false;
  $("adminNav").hidden = false;
  $("logoutBtn").hidden = false;
  await Promise.all([loadOverview(), loadJobs()]);
  resetSearchState();
}

function resetSearchState() {
  $("timingRow").innerHTML = "";
  $("rescuedBadge").textContent = "Ready";
  $("likeBadge").textContent = "Ready";
  $("semanticResults").innerHTML = `<div class="alert alert-info">Enter a concept query or choose a job role, then click <strong>Run Semantic Search</strong>.</div>`;
  $("likeResults").innerHTML = `<div class="alert alert-info">Click <strong>Run Semantic Search</strong> to compare with literal SQL <code>LIKE</code>.</div>`;
}

async function loadOverview() {
  const res = await fetch("/api/overview", { cache: "no-store" });
  const d = await res.json();
  $("kCands").textContent = d.total_candidates;
  $("kJobs").textContent = d.total_jobs;
  $("kMs").textContent = `${d.avg_response_ms} ms`;
  $("kIdx").textContent = `${d.embedding_dim}-d · ${d.indexes_enabled ? "ON" : "OFF"}`;
}

async function runSearch() {
  const jobIdVal = $("sJob").value;
  const queryVal = $("sQuery").value.trim();
  const payload = {
    query: queryVal || null,
    job_id: jobIdVal ? parseInt(jobIdVal, 10) : null,
    min_gpa: parseFloat($("sGpa").value) || 0.0,
    top_k: parseInt($("sTopK").value, 10) || 10,
    randomize_db_order: $("sRand").checked,
    compare_like: true,
  };
  const res = await fetch("/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const d = await res.json();
  if (!res.ok) {
    toast(d.error || "Search failed.");
    return;
  }
  const t = d.timings_ms || {};
  $("timingRow").innerHTML = [
    `Embed: ${t.embed ?? 0} ms`,
    `DB Fetch: ${t.db_fetch ?? 0} ms`,
    `Cosine: ${t.scoring ?? 0} ms`,
    `Heap: ${t.ranking ?? 0} ms`,
    `Total: ${t.total ?? 0} ms`,
  ].map((s) => `<span class="chip">${s}</span>`).join("");

  const sem = d.results || [];
  const like = d.like_baseline || (d.baseline && d.baseline.like_results) || d.like_results || [];
  const likeIds = new Set(like.map((r) => r.candidate_id));
  const rescued = sem.filter((r) => !likeIds.has(r.candidate_id)).length;
  $("rescuedBadge").textContent = `${rescued} rescued`;
  $("likeBadge").textContent = `${like.length} rows`;

  $("semanticResults").innerHTML = sem.length
    ? sem.map((r, i) => `
      <div class="match-item">
        <div style="min-width:0;">
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
            <span class="badge badge-muted">#${i + 1}</span>
            <strong>${esc(r.name)}</strong>
            <span class="badge badge-blue">ID ${r.candidate_id}</span>
            ${!likeIds.has(r.candidate_id) ? `<span class="badge badge-green">Semantic Rescue</span>` : ""}
          </div>
          <div class="hint" style="margin-top:4px;">${esc(r.branch)} · ${r.graduation_year} · CGPA ${Number(r.gpa).toFixed(2)}</div>
          <div style="font-size:12.5px;margin-top:4px;">${esc(r.skills)}</div>
          ${r.email ? `<div style="margin-top:6px;font-size:12px;"><a href="mailto:${esc(r.email)}?subject=${encodeURIComponent("Opportunity via TalentMesh")}">${esc(r.email)}</a></div>` : ""}
        </div>
        <div style="text-align:right;display:flex;flex-direction:column;align-items:flex-end;gap:6px;">
          <div>
            <div class="match-score">${r.similarity_pct}%</div>
            <div class="hint" style="font-family:var(--mono);">${Number(r.score_4dp).toFixed(4)}</div>
          </div>
          ${r.email ? `<a class="btn btn-secondary btn-sm" href="mailto:${esc(r.email)}?subject=${encodeURIComponent("Opportunity via TalentMesh")}">Contact</a>` : `<button type="button" class="btn btn-secondary btn-sm" onclick="viewCand(${r.candidate_id})">View</button>`}
        </div>
      </div>`).join("")
    : `<div class="alert alert-info">No matches found (${esc(d.empty_state || "empty")}).</div>`;

  $("likeResults").innerHTML = like.length
    ? `<div class="alert alert-info" style="margin-top:0;">SQL <code>LIKE</code> returned <strong>${like.length} rows</strong> in raw DB scan order (unranked by relevance or CGPA).</div>` +
      like.map((r, i) => `
      <div class="match-item">
        <div>
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
            <span class="badge badge-muted">DB #${i + 1}</span>
            <strong>${esc(r.name)}</strong>
            <span class="badge badge-muted">ID ${r.candidate_id}</span>
            <span class="badge badge-warn">CGPA ${Number(r.gpa).toFixed(2)}</span>
          </div>
          <div class="hint" style="margin-top:4px;">${esc(r.skills)}</div>
        </div>
      </div>`).join("")
    : `<div class="alert alert-info">SQL <code>LIKE</code> returned <strong>0 rows</strong> because the exact phrase did not match literally in skills/summary. Try <strong>Machine Learning</strong>, <strong>Python</strong>, or <strong>Docker</strong> above to compare unsorted SQL rows.</div>`;
  loadOverview();
}

async function loadCandidates() {
  const res = await fetch("/api/candidates?limit=150", { cache: "no-store" });
  const d = await res.json();
  if (typeof d.total === "number") $("kCands").textContent = d.total;
  const tbody = $("candTableBody");
  tbody.innerHTML = (d.items || []).map((c) => `
    <tr>
      <td><code>#${c.candidate_id}</code></td>
      <td>
        <div style="font-weight:600;display:flex;align-items:center;gap:6px;">
          ${esc(c.name)}
          ${c.is_synthetic === 0 ? `<span class="badge badge-blue">User</span>` : ""}
        </div>
        <div class="hint">${esc(c.headline || c.branch)}</div>
      </td>
      <td style="white-space:nowrap;">
        ${c.email ? `<a href="mailto:${esc(c.email)}?subject=${encodeURIComponent("Opportunity via TalentMesh")}">${esc(c.email)}</a>` : `<span class="hint">—</span>`}
      </td>
      <td>${Number(c.gpa).toFixed(2)}</td>
      <td>${c.graduation_year}</td>
      <td style="max-width:300px;">${esc(c.skills)}${c.languages ? `<div class="hint">${esc(c.languages)}</div>` : ""}</td>
      <td style="white-space:nowrap;">
        <button class="btn btn-secondary btn-sm" onclick="viewCand(${c.candidate_id})">View</button>
        <button class="btn btn-secondary btn-sm" onclick="testCand(${c.candidate_id})">Test</button>
        <button class="btn btn-danger btn-sm" onclick="deleteCand(${c.candidate_id})">Delete</button>
      </td>
    </tr>`).join("");
}

window.viewCand = async (id) => {
  const res = await fetch(`/api/candidates/${id}`);
  const c = await res.json();
  openModal(`Candidate #${c.candidate_id} — ${c.name}`, `
    <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px;">
      <span class="badge badge-blue">${esc(c.branch)}</span>
      <span class="badge badge-green">CGPA ${Number(c.gpa).toFixed(2)}</span>
      <span class="badge badge-muted">Class of ${c.graduation_year}</span>
      ${c.experience_months ? `<span class="badge badge-muted">${c.experience_months} mo exp</span>` : ""}
    </div>
    ${c.headline ? `<p><strong>Headline:</strong> ${esc(c.headline)}</p>` : ""}
    ${c.email ? `<p><strong>Email:</strong> <a href="mailto:${esc(c.email)}?subject=${encodeURIComponent("Opportunity via TalentMesh")}">${esc(c.email)}</a></p>` : `<p><strong>Email:</strong> <span class="hint">Not provided</span></p>`}
    <p><strong>Core Skills:</strong> ${esc(c.skills)}</p>
    ${c.languages ? `<p><strong>Languages:</strong> ${esc(c.languages)}</p>` : ""}
    ${c.frameworks ? `<p><strong>Frameworks &amp; Tools:</strong> ${esc(c.frameworks)}</p>` : ""}
    ${c.projects ? `<p><strong>Projects:</strong> ${esc(c.projects)}</p>` : ""}
    ${c.certifications ? `<p><strong>Certifications:</strong> ${esc(c.certifications)}</p>` : ""}
    ${c.summary ? `<p><strong>Summary:</strong> ${esc(c.summary)}</p>` : ""}
    ${c.portfolio_url ? `<p><strong>Portfolio:</strong> <a href="${esc(c.portfolio_url)}" target="_blank" rel="noopener">${esc(c.portfolio_url)}</a></p>` : ""}
    ${c.email ? `<div class="btn-row"><a class="btn btn-primary btn-sm" href="mailto:${esc(c.email)}?subject=${encodeURIComponent("Opportunity via TalentMesh")}">Contact Candidate</a></div>` : ""}
  `);
};

window.testCand = async (id) => {
  const res = await fetch(`/api/candidates/${id}`);
  const c = await res.json();
  $("sJob").value = "";
  $("sQuery").value = c.skills.split(",").slice(0, 3).join(", ").trim();
  $("sGpa").value = Math.max(0, Math.floor(c.gpa) - 1);
  switchTab("search");
  await runSearch();
};

window.deleteCand = async (id) => {
  const res = await fetch(`/api/candidates/${id}`, { method: "DELETE" });
  if (res.ok) {
    const d = await res.json();
    if (typeof d.total_candidates === "number") $("kCands").textContent = d.total_candidates;
    toast(`Deleted candidate #${id}`);
    await Promise.all([loadCandidates(), loadOverview()]);
  } else {
    const d = await res.json();
    toast(d.error || "Delete failed.");
  }
};

function openAddCandidateModal() {
  openModal("Add Candidate Profile", `
    <form id="admAddCandForm">
      <div class="grid-2">
        <div class="field"><label>Full Name *</label><input id="mcName" required /></div>
        <div class="field"><label>Email</label><input id="mcEmail" type="email" /></div>
        <div class="field"><label>Branch</label><input id="mcBranch" value="BCA" /></div>
        <div class="field"><label>CGPA (0–10) *</label><input id="mcGpa" type="number" step="0.01" min="0" max="10" required /></div>
        <div class="field"><label>Graduation Year *</label><input id="mcYear" type="number" value="2026" required /></div>
        <div class="field"><label>Headline</label><input id="mcHead" placeholder="Backend Developer" /></div>
        <div class="field span-2"><label>Core Skills *</label><input id="mcSkills" placeholder="Node.js, Express, REST API" required /></div>
        <div class="field"><label>Languages</label><input id="mcLangs" placeholder="Python, JavaScript, SQL" /></div>
        <div class="field"><label>Frameworks</label><input id="mcFw" placeholder="FastAPI, React" /></div>
        <div class="field span-2"><label>Projects</label><textarea id="mcProj"></textarea></div>
      </div>
      <div class="btn-row">
        <button type="submit" class="btn btn-primary">Save Candidate</button>
      </div>
    </form>
  `);
  $("admAddCandForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/candidates", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: $("mcName").value.trim(),
        email: $("mcEmail").value.trim(),
        branch: $("mcBranch").value.trim() || "BCA",
        gpa: parseFloat($("mcGpa").value),
        graduation_year: parseInt($("mcYear").value, 10) || 2026,
        headline: $("mcHead").value.trim(),
        skills: $("mcSkills").value.trim(),
        languages: $("mcLangs").value.trim(),
        frameworks: $("mcFw").value.trim(),
        projects: $("mcProj").value.trim(),
        is_synthetic: 0,
      }),
    });
    const d = await res.json();
    if (res.ok) {
      closeModal();
      if (typeof d.total_candidates === "number") $("kCands").textContent = d.total_candidates;
      toast(`Added Candidate #${d.candidate_id}`);
      await Promise.all([loadCandidates(), loadOverview()]);
    } else {
      toast(d.error || "Could not add candidate.");
    }
  });
}

async function loadJobs() {
  const res = await fetch("/api/jobs");
  const d = await res.json();
  cachedJobs = d.items || [];
  const sel = $("sJob");
  const prev = sel.value;
  sel.innerHTML = `<option value="">Free-text query</option>` + cachedJobs.map((j) => `<option value="${j.job_id}">${esc(j.title)}</option>`).join("");
  if (prev) sel.value = prev;

  $("jobsGrid").innerHTML = cachedJobs.map((j) => `
    <div class="card" style="margin-bottom:0;">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
        <div>
          <strong style="font-size:16px;">${esc(j.title)}</strong>
          <div class="hint">${esc(j.department)} · Min CGPA ${j.min_gpa}</div>
        </div>
        <span class="badge badge-muted">#${j.job_id}</span>
      </div>
      <p style="font-size:13px;margin:10px 0 14px;">${esc(j.required_skills)}</p>
      <div style="display:flex;gap:8px;">
        <button class="btn btn-primary btn-sm" onclick="matchJob(${j.job_id})">Match Candidates</button>
        <button class="btn btn-danger btn-sm" onclick="deleteJob(${j.job_id})">Delete</button>
      </div>
    </div>`).join("");
}

window.matchJob = async (jobId) => {
  const j = cachedJobs.find((x) => x.job_id === jobId);
  if (j) {
    $("sJob").value = String(j.job_id);
    $("sQuery").value = j.title;
    $("sGpa").value = j.min_gpa;
  }
  switchTab("search");
  await runSearch();
};

window.deleteJob = async (id) => {
  const res = await fetch(`/api/jobs/${id}`, { method: "DELETE" });
  if (res.ok) { toast(`Deleted job #${id}`); loadJobs(); loadOverview(); }
};

function openAddJobModal() {
  openModal("Add Job Role", `
    <form id="admAddJobForm">
      <div class="grid-2">
        <div class="field"><label>Job ID *</label><input id="mjId" type="number" min="1" required /></div>
        <div class="field"><label>Min CGPA</label><input id="mjGpa" type="number" step="0.1" min="0" max="10" value="7.0" /></div>
        <div class="field span-2"><label>Title *</label><input id="mjTitle" required /></div>
        <div class="field span-2"><label>Required Skills *</label><input id="mjSkills" required /></div>
        <div class="field span-2"><label>Description</label><textarea id="mjDesc"></textarea></div>
      </div>
      <div class="btn-row"><button type="submit" class="btn btn-primary">Save Job Role</button></div>
    </form>
  `);
  $("admAddJobForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        job_id: parseInt($("mjId").value, 10),
        title: $("mjTitle").value.trim(),
        required_skills: $("mjSkills").value.trim(),
        description: $("mjDesc").value.trim(),
        min_gpa: parseFloat($("mjGpa").value) || 0.0,
      }),
    });
    const d = await res.json();
    if (res.ok) { closeModal(); toast(`Added Job #${d.job_id}`); loadJobs(); loadOverview(); }
    else { toast(d.error || "Could not save job."); }
  });
}

async function runBench() {
  const btn = $("runBenchBtn");
  btn.disabled = true;
  btn.textContent = "Running Matrix...";
  try {
    const res = await fetch("/api/benchmark/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query_text: $("bQuery").value.trim() || "Backend JavaScript", min_gpa: parseFloat($("bGpa").value) || 8.0, sizes: [100, 10000] }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || "Benchmark failed.");
    $("benchObs").innerHTML = `<div class="alert alert-success">${esc(d.observation)}</div>`;
    renderBenchRows(d.runs || []);
    loadOverview();
  } catch (err) {
    toast(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Run 100 vs 10k Matrix";
  }
}

async function loadBenchHistory() {
  const res = await fetch("/api/benchmark/history?limit=12");
  const d = await res.json();
  renderBenchRows(d.items || []);
}

function renderBenchRows(rows) {
  $("benchTableBody").innerHTML = rows.length
    ? rows.map((r) => `
      <tr>
        <td><strong>${Number(r.dataset_size).toLocaleString()}</strong></td>
        <td><span class="badge ${r.indexed ? "badge-green" : "badge-muted"}">${r.indexed ? "ON" : "OFF"}</span></td>
        <td>${r.db_fetch_ms} ms</td>
        <td>${r.scoring_ms} ms</td>
        <td>${r.ranking_ms} ms</td>
        <td><strong>${r.total_ms} ms</strong></td>
        <td>${r.like_ms !== undefined ? `${r.like_ms} ms` : "—"}</td>
      </tr>`).join("")
    : `<tr><td colspan="7" class="hint" style="text-align:center;padding:20px;">No benchmark runs yet. Click Run 100 vs 10k Matrix above.</td></tr>`;
}

function initAdminMotion() {
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) return;
  const img = $("adminParallaxImg");
  if (!img) return;
  let ticking = false;
  window.addEventListener(
    "scroll",
    () => {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(() => {
        const y = Math.min(window.scrollY || 0, 520);
        img.style.transform = `translate3d(0, ${(y * 0.06).toFixed(1)}px, 0) scale(1.04)`;
        ticking = false;
      });
    },
    { passive: true }
  );
}

initTheme();
initAdminMotion();
$("modalCloseBtn").addEventListener("click", closeModal);
$("modalBackdrop").addEventListener("click", (e) => { if (e.target === $("modalBackdrop")) closeModal(); });
document.querySelectorAll(".nav-tab").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
document.querySelectorAll(".demo-pill").forEach((btn) => {
  btn.addEventListener("click", () => {
    $("sJob").value = "";
    $("sQuery").value = btn.dataset.demo || "";
    $("sGpa").value = "0";
    runSearch();
  });
});
$("runSearchBtn").addEventListener("click", runSearch);
$("sJob").addEventListener("change", () => {
  const j = cachedJobs.find((x) => String(x.job_id) === $("sJob").value);
  if (j) { $("sQuery").value = j.title; $("sGpa").value = j.min_gpa; }
});
$("sQuery").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { e.preventDefault(); runSearch(); }
});
$("openAddCandBtn").addEventListener("click", openAddCandidateModal);
if ($("heroAddCandBtn")) $("heroAddCandBtn").addEventListener("click", openAddCandidateModal);
if ($("heroBenchBtn")) $("heroBenchBtn").addEventListener("click", () => switchTab("benchmarks"));
$("openAddJobBtn").addEventListener("click", openAddJobModal);
$("runBenchBtn").addEventListener("click", runBench);
$("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("loginError").innerHTML = "";
  const res = await fetch("/api/admin/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: $("admUser").value.trim(), password: $("admPass").value }),
  });
  const d = await res.json();
  if (res.ok) { toast("Signed in as Admin"); showAdmin(); }
  else { $("loginError").innerHTML = `<div class="alert alert-error">${esc(d.error || "Invalid credentials.")}</div>`; }
});
$("logoutBtn").addEventListener("click", async () => {
  await fetch("/api/admin/logout", { method: "POST" });
  checkSession();
});

checkSession();
