"""Zero-CDN interactive HTML5/SVG Overworld Atlas prototype generator (EXP-0015).

Produces a single self-contained ``overworld_atlas_prototype.html`` file that
illustrates the proposed **EP-0120 Overworld Atlas -> Micro-Laboratory**
landing view (with zero external CDNs, frameworks, or network calls).
"""

from __future__ import annotations

import json
from typing import Any

_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AlgebraX Overworld Atlas — EP-0120 × EXP-0015 Interactive Prototype</title>
  <style>
    :root {
      --bg: #070d19;
      --bg-panel: rgba(15, 23, 42, 0.88);
      --bg-card: rgba(30, 41, 59, 0.72);
      --border: rgba(148, 163, 184, 0.22);
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --accent: #38bdf8;
      --amber: #fbbf24;
      --crimson: #fb7185;
      --magenta: #e879f9;
      --emerald: #10b981;
      --font-sans: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Consolas, monospace;
    }
    html[data-theme="light"] {
      --bg: #f1f5f9;
      --bg-panel: rgba(255, 255, 255, 0.94);
      --bg-card: rgba(248, 250, 252, 0.96);
      --border: rgba(15, 23, 42, 0.14);
      --text: #0f172a;
      --text-muted: #475569;
      --accent: #0284c7;
      --amber: #b45309;
      --crimson: #be123c;
      --magenta: #a21caf;
      --emerald: #047857;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--font-sans);
      background: var(--bg);
      color: var(--text);
      display: flex;
      flex-direction: column;
      min-height: 100vh;
    }
    header {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 14px 22px;
      background: var(--bg-panel);
      border-bottom: 1px solid var(--border);
      backdrop-filter: blur(12px);
      position: sticky;
      top: 0;
      z-index: 10;
    }
    .brand h1 { margin: 0; font-size: 1.12rem; letter-spacing: 0.2px; }
    .brand p { margin: 2px 0 0; font-size: 0.78rem; color: var(--text-muted); }
    .controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .tab-btn, .util-btn {
      border: 1px solid var(--border);
      background: var(--bg-card);
      color: var(--text);
      padding: 7px 13px;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 140ms ease;
    }
    .tab-btn:hover, .util-btn:hover { border-color: var(--accent); }
    .tab-btn.active {
      background: var(--accent);
      color: #04131e;
      border-color: var(--accent);
    }
    .search-input {
      background: var(--bg-card);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 7px 13px;
      font-size: 0.82rem;
      width: 205px;
    }
    .kpi-strip {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      padding: 10px 22px;
      border-bottom: 1px solid var(--border);
      background: var(--bg-panel);
      font-size: 0.8rem;
    }
    .kpi {
      padding: 5px 11px;
      border-radius: 8px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      font-family: var(--font-mono);
    }
    .kpi strong { color: var(--accent); }
    .kpi.warn strong { color: var(--amber); }
    .kpi.alert strong { color: var(--crimson); }
    .kpi.inv strong { color: var(--magenta); }
    main {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 390px;
      gap: 16px;
      padding: 16px 22px 26px;
      flex: 1;
    }
    @media (max-width: 1080px) {
      main { grid-template-columns: 1fr; }
    }
    .stage {
      background: var(--bg-panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px;
      overflow: auto;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .stage svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 10px;
    }
    .continent-node { cursor: pointer; transition: opacity 150ms ease; }
    .continent-node:hover { filter: brightness(1.18); }
    .continent-node.dimmed { opacity: 0.22; }
    .continent-node.selected path { stroke-width: 3.6 !important; }
    .drawer {
      background: var(--bg-panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      max-height: calc(100vh - 150px);
      overflow-y: auto;
    }
    .badge {
      display: inline-block;
      padding: 2px 9px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-family: var(--font-mono);
      font-weight: 700;
      border: 1px solid currentColor;
      text-transform: uppercase;
    }
    .badge.live { color: var(--emerald); }
    .badge.partial { color: var(--accent); }
    .badge.shell { color: var(--amber); }
    .badge.planned { color: var(--text-muted); }
    .badge.alert { color: var(--crimson); }
    .badge.inv { color: var(--magenta); }
    .card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
    }
    .card h3 { margin: 0 0 8px; font-size: 0.88rem; }
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
      font-family: var(--font-mono);
      font-size: 0.78rem;
    }
    .stat-box {
      padding: 7px 9px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: rgba(15, 23, 42, 0.35);
    }
    html[data-theme="light"] .stat-box { background: rgba(15, 23, 42, 0.04); }
    .list-item {
      padding: 7px 9px;
      border-radius: 8px;
      border-left: 3px solid var(--accent);
      background: rgba(15, 23, 42, 0.32);
      margin-bottom: 7px;
      font-size: 0.79rem;
    }
    html[data-theme="light"] .list-item { background: rgba(15, 23, 42, 0.04); }
    .list-item.missing { border-left-color: var(--amber); }
    .list-item.anomaly { border-left-color: var(--crimson); }
    .list-item.inversion { border-left-color: var(--magenta); }
    .mono { font-family: var(--font-mono); font-size: 0.75rem; color: var(--text-muted); }
    .duality-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 10px;
    }
    .duality-card {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
      background: var(--bg-card);
    }
    .duality-card.verified { border-top: 3px solid var(--accent); }
    .duality-card.planned { border-top: 3px solid var(--amber); }
    .pill-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
    .mod-pill {
      font-family: var(--font-mono);
      font-size: 0.72rem;
      padding: 2px 7px;
      border-radius: 6px;
      background: rgba(56, 189, 248, 0.12);
      border: 1px solid rgba(56, 189, 248, 0.35);
    }
    .lab-cta {
      margin-top: 8px;
      padding: 8px 10px;
      border-radius: 8px;
      background: rgba(16, 185, 129, 0.12);
      border: 1px solid rgba(16, 185, 129, 0.35);
      font-size: 0.78rem;
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <h1>AlgebraX Overworld Atlas — Oracle Δ Code Prototype</h1>
      <p>EXP-0015 × EP-0120 · Zero-CDN Offline Macroscope · North Star: Executable Atlas + Research Workbench</p>
    </div>
    <div class="controls">
      <button class="tab-btn active" data-lens="atlas">Continent Atlas</button>
      <button class="tab-btn" data-lens="transit">Transit Map</button>
      <button class="tab-btn" data-lens="matrix">12×12 Directed Matrix</button>
      <button class="tab-btn" data-lens="dualities">Noether Dualities</button>
      <button class="tab-btn" data-lens="radar">Debt &amp; Roadmap Radar</button>
      <input id="searchBox" class="search-input" type="search" placeholder="Filter continent / MSC..." />
      <button id="themeBtn" class="util-btn" title="Toggle Dark/Light Theme">Theme</button>
    </div>
  </header>

  <section id="kpiStrip" class="kpi-strip"></section>

  <main>
    <section id="stage" class="stage"></section>
    <aside id="drawer" class="drawer"></aside>
  </main>

  <script id="atlas-data" type="application/json">__ATLAS_JSON__</script>
  <script>
    const PAYLOAD = JSON.parse(document.getElementById("atlas-data").textContent);
    const { oracle, diff, svgs } = PAYLOAD;
    const continentById = Object.fromEntries(diff.continents.map(c => [c.id, c]));
    const oracleContinentById = Object.fromEntries(oracle.continents.map(c => [c.id, c]));

    let currentLens = "atlas";
    let selectedId = "core";
    let searchTerm = "";

    function esc(s) {
      return String(s).replace(/[&<>"']/g, ch => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      }[ch]));
    }

    function stateClass(st) {
      if (st === "implemented") return "live";
      if (st === "partial") return "partial";
      if (st === "protocol_shell") return "shell";
      return "planned";
    }

    function renderKpis() {
      const s = diff.summary;
      document.getElementById("kpiStrip").innerHTML = `
        <div class="kpi">
          Continents: <strong>${s.total_continents}</strong> (6 live · 4 partial · 1 shell · 1 planned)
        </div>
        <div class="kpi">
          Audited: <strong>${s.total_mapped_files}</strong> files ·
          <strong>${s.total_mapped_loc.toLocaleString()}</strong> LOC
        </div>
        <div class="kpi">Verified Oracle: <strong>${s.verified_bridges}/${s.total_oracle_bridges}</strong></div>
        <div class="kpi warn">Missing Radar: <strong>${s.missing_oracle_bridges}</strong></div>
        <div class="kpi inv">Layering Inversions: <strong>${s.layering_inversions}</strong></div>
        <div class="kpi alert">Cross-Continent Leaks: <strong>${s.unexpected_code_couplings}</strong></div>
      `;
    }

    function bindSvgInteractivity() {
      const stage = document.getElementById("stage");
      const nodes = stage.querySelectorAll("[data-continent-id]");
      nodes.forEach(el => {
        const cid = el.getAttribute("data-continent-id");
        el.classList.add("continent-node");
        const c = continentById[cid];
        const hay = `${c.id} ${c.name} ${c.msc2020.join(" ")} ${c.empirical_state}`.toLowerCase();
        const matches = !searchTerm || hay.includes(searchTerm);
        el.classList.toggle("dimmed", !matches);
        el.classList.toggle("selected", cid === selectedId);
        el.addEventListener("click", () => {
          selectedId = cid;
          renderStage();
          renderDrawer();
        });
      });
    }

    function renderDualities() {
      const cards = oracle.duality_pairs.map(p => {
        const cls = p.status === "verified" ? "verified" : "planned";
        const badge = p.status === "verified" ? "LIVE" : p.status.toUpperCase();
        return `
          <div class="duality-card ${cls}">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <strong>${esc(p.bridge)}</strong>
              <span class="badge ${cls === "verified" ? "live" : "shell"}">${esc(badge)}</span>
            </div>
            <div class="mono">${esc(p.left)}</div>
            <div style="text-align:center;margin:4px 0;color:var(--accent);">⟷</div>
            <div class="mono">${esc(p.right)}</div>
          </div>
        `;
      }).join("");
      return `
        <div>
          <h2 style="margin:4px 0 6px;font-size:1.08rem;">Noether Duality Compass (8 Canonical Dualities)</h2>
          <p class="mono" style="margin:0 0 12px;">
            Fundamental mirror dualities linking algebraic continents with geometric, spectral, and logical duals.
          </p>
          <div class="duality-grid">${cards}</div>
        </div>
      `;
    }

    function renderRadar() {
      const leaks = diff.unexpected_code_couplings.map(u => `
        <div class="list-item anomaly">
          <div>
            <strong>${esc(u.source)} → ${esc(u.target)}</strong>
            <span class="badge alert">Leak (${u.runtime_refs} refs)</span>
          </div>
          <div class="mono">${esc(u.files.join(", "))}</div>
        </div>
      `).join("") || `<p class="mono">Zero cross-continent leaks detected.</p>`;

      const inversions = diff.layering_inversions.map(inv => `
        <div class="list-item inversion">
          <div>
            <strong>${esc(inv.source)} → ${esc(inv.target)}</strong>
            <span class="badge inv">Inversion (${inv.total_refs} refs)</span>
          </div>
          <div style="font-size:0.78rem;margin:2px 0;">
            Reverse of normative: <em>${esc(inv.normative_label)}</em>
          </div>
          <div class="mono">${esc(inv.files.join(", "))}</div>
        </div>
      `).join("") || `<p class="mono">Zero layering inversions detected.</p>`;

      const missing = diff.missing_oracle_bridges.map(m => `
        <div class="list-item missing">
          <div>
            <strong>${esc(m.source)} → ${esc(m.target)}</strong>
            <span class="badge shell">${esc(m.kind)}</span>
          </div>
          <div>${esc(m.label)}</div>
        </div>
      `).join("");

      return `
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;">
          <div class="card">
            <h3>Class-A Cross-Continent Leaks (${diff.unexpected_code_couplings.length})</h3>
            ${leaks}
            <h3 style="margin-top:14px;">Class-A Layering Inversions (${diff.layering_inversions.length})</h3>
            ${inversions}
          </div>
          <div class="card">
            <h3>Missing Oracle Bridges — Roadmap Radar (${diff.missing_oracle_bridges.length})</h3>
            ${missing}
          </div>
        </div>
      `;
    }

    function renderStage() {
      const stage = document.getElementById("stage");
      if (currentLens === "atlas") {
        stage.innerHTML = svgs.atlas;
        bindSvgInteractivity();
      } else if (currentLens === "transit") {
        stage.innerHTML = svgs.transit;
        bindSvgInteractivity();
      } else if (currentLens === "matrix") {
        stage.innerHTML = svgs.matrix;
        bindSvgInteractivity();
      } else if (currentLens === "dualities") {
        stage.innerHTML = renderDualities();
      } else {
        stage.innerHTML = renderRadar();
      }
    }

    function renderDrawer() {
      const c = continentById[selectedId];
      const oc = oracleContinentById[selectedId];
      const drawer = document.getElementById("drawer");
      const lab = oc.ep0120_lab || { title: "Planned Laboratory", mode: "planned_pyodide", summary: "" };
      const labModeLabel = lab.mode === "ep0120_phase2"
        ? "EP-0120 Core Studio Tab (Vanilla ES2024 / Pyodide-Ready)"
        : "Planned Pyodide / Pure-Python Browser Lab";

      const vBridges = diff.verified_bridges.filter(b => b.source === selectedId || b.target === selectedId);
      const mBridges = diff.missing_oracle_bridges.filter(b => b.source === selectedId || b.target === selectedId);
      const invs = diff.layering_inversions.filter(b => b.source === selectedId || b.target === selectedId);
      const leaks = diff.unexpected_code_couplings.filter(b => b.source === selectedId || b.target === selectedId);

      const modPills = oc.modules.map(m => `<span class="mod-pill">algebrax.${esc(m)}</span>`).join("");

      const vHtml = vBridges.map(b => `
        <div class="list-item">
          <div>
            <strong>${esc(b.source)} → ${esc(b.target)}</strong>
            <span class="mono">(${b.forward_refs} refs · ${esc(b.kind)})</span>
          </div>
          <div>${esc(b.label)}</div>
        </div>
      `).join("") || `<div class="mono">No verified bridges yet.</div>`;

      const mHtml = mBridges.map(b => `
        <div class="list-item missing">
          <div><strong>${esc(b.source)} → ${esc(b.target)}</strong> <span class="mono">(${esc(b.kind)})</span></div>
          <div>${esc(b.label)}</div>
        </div>
      `).join("") || `<div class="mono">All Oracle bridges connected.</div>`;

      const debtHtml = [
        ...leaks.map(u => `
          <div class="list-item anomaly">
            <div><strong>Leak: ${esc(u.source)} → ${esc(u.target)}</strong> (${u.runtime_refs} refs)</div>
            <div class="mono">${esc(u.files.join(", "))}</div>
          </div>
        `),
        ...invs.map(inv => `
          <div class="list-item inversion">
            <div><strong>Inversion: ${esc(inv.source)} → ${esc(inv.target)}</strong> (${inv.total_refs} refs)</div>
            <div class="mono">${esc(inv.files.join(", "))}</div>
          </div>
        `)
      ].join("") || `<div class="mono">Zero Class-A architectural alerts for this continent.</div>`;

      drawer.innerHTML = `
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="badge ${stateClass(c.empirical_state)}">${esc(c.empirical_state)}</span>
            <span class="mono">MSC ${esc(c.msc2020.join(" · "))}</span>
          </div>
          <h2 style="margin:8px 0 4px;font-size:1.15rem;color:${esc(c.color)};">${esc(c.name)}</h2>
          <div class="pill-row">${modPills}</div>
        </div>

        <div class="card">
          <h3>Empirical Surface Census</h3>
          <div class="stats-grid">
            <div class="stat-box">Files: <strong>${c.stats.files_count}</strong></div>
            <div class="stat-box">LOC: <strong>${c.stats.loc.toLocaleString()}</strong></div>
            <div class="stat-box">Protocols: <strong>${c.stats.protocols}</strong></div>
            <div class="stat-box">Law* Mixins: <strong>${c.stats.law_mixins}</strong></div>
            <div class="stat-box">Classes: <strong>${c.stats.concrete_classes}</strong></div>
            <div class="stat-box">Functions: <strong>${c.stats.functions}</strong></div>
          </div>
        </div>

        <div class="card">
          <h3>EP-0120 Micro-Laboratory Drill-Down</h3>
          <div style="font-weight:700;font-size:0.86rem;margin-bottom:4px;">${esc(lab.title)}</div>
          <div style="font-size:0.8rem;color:var(--text-muted);">${esc(lab.summary)}</div>
          <div class="lab-cta"><strong>Runtime Target:</strong> ${esc(labModeLabel)}</div>
        </div>

        <div class="card">
          <h3>Verified Oracle Bridges (${vBridges.length})</h3>
          ${vHtml}
        </div>

        <div class="card">
          <h3>Missing Oracle Bridges (${mBridges.length})</h3>
          ${mHtml}
        </div>

        <div class="card">
          <h3>Class-A Architectural Alerts (${leaks.length + invs.length})</h3>
          ${debtHtml}
        </div>
      `;
    }

    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentLens = btn.dataset.lens;
        renderStage();
      });
    });

    document.getElementById("searchBox").addEventListener("input", e => {
      searchTerm = e.target.value.trim().toLowerCase();
      renderStage();
    });

    document.getElementById("themeBtn").addEventListener("click", () => {
      const root = document.documentElement;
      root.setAttribute("data-theme", root.getAttribute("data-theme") === "dark" ? "light" : "dark");
    });

    renderKpis();
    renderStage();
    renderDrawer();
  </script>
</body>
</html>
"""


def render_overworld_html(
    oracle: dict[str, Any],
    diff: dict[str, Any],
    *,
    atlas_svg: str,
    transit_svg: str,
    matrix_svg: str,
) -> str:
    """Embed live Oracle Δ Code data and interactive SVG lenses into one offline HTML file."""
    payload = {
        "oracle": oracle,
        "diff": diff,
        "svgs": {
            "atlas": atlas_svg,
            "transit": transit_svg,
            "matrix": matrix_svg,
        },
    }
    safe_json = json.dumps(payload).replace("</", "<\\/")
    return _HTML_TEMPLATE.replace("__ATLAS_JSON__", safe_json)
