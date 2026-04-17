/* ================================================================
   DIDS  |  frontend/static/js/ui.js
   Shared UI helpers — sidebar, topbar, badges, score bars, toasts
================================================================ */

// ── SVG icons ─────────────────────────────────────────────────
const ICONS = {
  home:     `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>`,
  analysis: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/></svg>`,
  results:  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>`,
  reports:  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`,
  admin:    `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  logout:   `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>`,
};

// ── Nav items ─────────────────────────────────────────────────
const NAV = [
  { id: "home",     label: "Dashboard",        icon: "home",     href: "home.html"     },
  { id: "analysis", label: "Profile Analysis", icon: "analysis", href: "analysis.html" },
  { id: "results",  label: "Analysis Results", icon: "results",  href: "results.html"  },
  { id: "reports",  label: "Case Reports",     icon: "reports",  href: "reports.html"  },
  { id: "admin",    label: "User Management",  icon: "admin",    href: "admin.html", adminOnly: true },
];

// ── Render sidebar ────────────────────────────────────────────
function renderSidebar(active) {
  const el   = document.getElementById("sidebar");
  const user = DIDS.User.get();
  if (!el || !user) return;

  const items = NAV
    .filter(n => !n.adminOnly || user.role === "Administrator")
    .map(n => `
      <div class="sb-item ${n.id === active ? "active" : ""}" onclick="location.href='${n.href}'">
        ${ICONS[n.icon]} <span>${n.label}</span>
      </div>`)
    .join("");

  el.innerHTML = `
    <div class="sb-head">
      <div class="sb-logo">
        <div class="sb-logo-mark">DI</div>
        <div class="sb-logo-text">DIDS <span>Detection System v1.0</span></div>
      </div>
    </div>
    <nav class="sb-nav">
      <div class="sb-group">Navigation</div>
      ${items}
    </nav>
    <div class="sb-foot">
      <div class="sb-name">${user.full_name}</div>
      <div class="sb-role">${user.role}</div>
      <div class="sb-logout" onclick="DIDS.Auth.logout()">
        ${ICONS.logout} <span>Sign Out</span>
      </div>
    </div>`;
}

// ── Render topbar ─────────────────────────────────────────────
function renderTopbar(crumb, title) {
  const el = document.getElementById("topbar");
  if (!el) return;
  el.innerHTML = `
    <div>
      <div class="topbar-crumb">${crumb}</div>
      <div class="topbar-title">${title}</div>
    </div>
    <div class="topbar-right">
      <div class="topbar-clock" id="clk"></div>
      <span class="tag">${DIDS.User.get()?.role || ""}</span>
    </div>`;
  const tick = () => {
    const c = document.getElementById("clk");
    if (c) c.textContent = new Date().toLocaleTimeString("en-KE", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  };
  tick();
  setInterval(tick, 1000);
}

// ── Risk badge ────────────────────────────────────────────────
function badge(risk) {
  const labels = { high: "High Risk", medium: "Medium Risk", low: "Low Risk" };
  return `<span class="badge badge-${risk}">${labels[risk] || risk}</span>`;
}

// ── Score bar ─────────────────────────────────────────────────
function scoreBar(label, weight, score) {
  const cls = score >= 75 ? "fill-red" : score >= 45 ? "fill-amber" : "fill-green";
  const col  = score >= 75 ? "var(--red)" : score >= 45 ? "#d4821a" : "var(--green)";
  return `
    <div class="srow">
      <div class="srow-lbl">
        <div class="srow-lbl-name">${label}</div>
        <div class="srow-lbl-weight">Weight: ${weight}</div>
      </div>
      <div class="srow-track"><div class="srow-fill ${cls}" style="width:${score}%"></div></div>
      <div class="srow-pct" style="color:${col}">${score}%</div>
    </div>`;
}

// ── Toast notifications ───────────────────────────────────────
function toast(message, type = "info") {
  let box = document.getElementById("toasts");
  if (!box) { box = document.createElement("div"); box.id = "toasts"; document.body.appendChild(box); }
  const t   = document.createElement("div");
  t.className = `toast toast-${type === "success" ? "ok" : type === "error" ? "err" : "info"}`;
  t.textContent = message;
  box.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}
