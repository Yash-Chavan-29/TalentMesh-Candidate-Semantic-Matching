/* TalentMesh Candidate Portal (User Page) */
const $ = (id) => document.getElementById(id);

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => { el.hidden = true; }, 3200);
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

function collectProfile() {
  return {
    name: $("uName").value.trim(),
    email: $("uEmail").value.trim(),
    branch: $("uBranch").value,
    gpa: parseFloat($("uGpa").value),
    graduation_year: parseInt($("uYear").value, 10) || 2026,
    experience_months: parseInt($("uExp").value, 10) || 0,
    headline: $("uHeadline").value.trim(),
    portfolio_url: $("uPortfolio").value.trim(),
    skills: $("uSkills").value.trim(),
    languages: $("uLanguages").value.trim(),
    frameworks: $("uFrameworks").value.trim(),
    projects: $("uProjects").value.trim(),
    certifications: $("uCerts").value.trim(),
    summary: $("uSummary").value.trim(),
    is_synthetic: 0,
  };
}

function setBanner(kind, html) {
  $("statusBanner").innerHTML = `<div class="alert alert-${kind}">${html}</div>`;
  $("statusBanner").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderMatches(matches, label) {
  $("matchesSection").hidden = false;
  $("matchesMeta").textContent = label;
  $("matchCountBadge").textContent = `${matches.length} roles`;
  const list = $("matchList");
  if (!matches.length) {
    list.innerHTML = `<div class="alert alert-info">No open job roles found yet.</div>`;
    return;
  }
  list.innerHTML = matches.map((m, idx) => `
    <div class="match-item">
      <div style="min-width:0;">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <span class="badge badge-muted">#${idx + 1}</span>
          <strong>${esc(m.title)}</strong>
          <span class="badge ${m.eligible ? "badge-green" : "badge-warn"}">
            ${m.eligible ? "Eligible" : `Min CGPA ${m.min_gpa}`}
          </span>
        </div>
        <div style="font-size:13px;color:var(--ink-secondary);margin-top:4px;">${esc(m.department)} · Min CGPA ${m.min_gpa}</div>
        <div style="font-size:13px;margin-top:6px;"><strong>Required Skills:</strong> ${esc(m.required_skills)}</div>
        ${m.description ? `<div style="font-size:12.5px;color:var(--ink-secondary);margin-top:4px;">${esc(m.description)}</div>` : ""}
      </div>
      <div style="text-align:right;">
        <div class="match-score">${m.similarity_pct}%</div>
        <div style="font-size:11.5px;color:var(--ink-muted);font-family:var(--mono);">${m.score_4dp.toFixed(4)}</div>
      </div>
    </div>
  `).join("");
  $("matchesSection").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function handleSubmit(e) {
  e.preventDefault();
  const profile = collectProfile();
  if (!profile.name || !profile.skills || Number.isNaN(profile.gpa)) {
    setBanner("error", "Please fill in your <strong>Full Name</strong>, <strong>CGPA</strong>, and <strong>Core Technical Skills</strong>.");
    return;
  }
  if (profile.gpa < 0 || profile.gpa > 10) {
    setBanner("error", "CGPA must be between <strong>0.0</strong> and <strong>10.0</strong>.");
    return;
  }

  const btn = $("submitBtn");
  btn.disabled = true;
  btn.textContent = "Saving & Matching...";
  try {
    const res = await fetch("/api/candidates", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profile),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Could not save profile.");

    const concepts = (data.concepts || []).length ? ` · Detected concepts: <strong>${esc(data.concepts.join(", "))}</strong>` : "";
    setBanner(
      "success",
      `Profile saved as <strong>Candidate #${data.candidate_id} (${esc(data.name)})</strong> with a ${data.embedding_dim}-d semantic vector${concepts}. It is now live in the Admin Console.`
    );
    showToast(`Saved as Candidate #${data.candidate_id}`);

    const mRes = await fetch("/api/user/match-jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ candidate_id: data.candidate_id }),
    });
    const mData = await mRes.json();
    if (mRes.ok) {
      renderMatches(mData.matches || [], `Matched live for ${profile.name} (Candidate #${data.candidate_id}).`);
    }
  } catch (err) {
    setBanner("error", esc(err.message));
  } finally {
    btn.disabled = false;
    btn.textContent = "Submit Profile & Match Jobs";
  }
}

async function handlePreview() {
  const profile = collectProfile();
  if (!profile.skills) {
    setBanner("error", "Enter your <strong>Core Technical Skills</strong> to preview matching roles.");
    return;
  }
  try {
    const res = await fetch("/api/user/match-jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profile),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Could not match jobs.");
    renderMatches(data.matches || [], "Live preview — profile not saved yet.");
  } catch (err) {
    setBanner("error", esc(err.message));
  }
}

function initMotion() {
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const reveals = document.querySelectorAll(".reveal");

  if (reduced || !("IntersectionObserver" in window)) {
    reveals.forEach((el) => el.classList.add("in-view"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("in-view");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.1, rootMargin: "0px 0px -36px 0px" }
  );

  reveals.forEach((el) => {
    if (!el.classList.contains("in-view")) observer.observe(el);
  });

  const heroImg = $("heroParallaxImg");
  if (heroImg) {
    let ticking = false;
    window.addEventListener(
      "scroll",
      () => {
        if (ticking) return;
        ticking = true;
        window.requestAnimationFrame(() => {
          const y = Math.min(window.scrollY || 0, 640);
          heroImg.style.transform = `translate3d(0, ${(y * 0.08).toFixed(1)}px, 0) scale(1.04)`;
          ticking = false;
        });
      },
      { passive: true }
    );
  }
}

initTheme();
initMotion();
if ($("heroSampleBtn")) {
  $("heroSampleBtn").addEventListener("click", () => {
    $("uName").value = "Aarav Kulkarni";
    $("uEmail").value = "aarav@kletech.ac.in";
    $("uBranch").value = "B.Tech CSE";
    $("uGpa").value = "8.85";
    $("uYear").value = "2026";
    $("uExp").value = "6";
    $("uSkills").value = "Node.js, Express, REST API, PostgreSQL, Docker";
    handlePreview();
  });
}
$("profileForm").addEventListener("submit", handleSubmit);
$("previewBtn").addEventListener("click", handlePreview);
$("resetBtn").addEventListener("click", () => {
  $("statusBanner").innerHTML = "";
  $("matchesSection").hidden = true;
});
