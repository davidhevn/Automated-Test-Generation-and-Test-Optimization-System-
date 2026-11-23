/* AutoTestOpt Workbench (Phase 7B - Trang).
 *
 * Talks to the REST API of Phase 7A (docs/CONTRACTS.md 4.7 + 4.13). While an endpoint answers
 * 404/405/501 (not implemented yet) the page falls back to clearly labelled demo data, so the UI
 * can be developed and demonstrated before the backend is finished.
 * All server data is inserted with textContent (never innerHTML) to avoid XSS.
 */
"use strict";

// ------------------------------------------------------------------ helpers
const byId = (id) => document.querySelector(`[data-testid="${id}"]`);
const SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]; // reference palette slots 1-4
const BEFORE = "#898781";
const STRATEGIES = ["risk", "greedy", "random", "original"]; // fixed entity -> colour order

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "dataset") Object.assign(node.dataset, v);
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined) continue;
    node.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return node;
}

const fmtPct = (v) => (v === undefined || v === null ? "–" : `${Number(v).toFixed(1)}%`);
const fmtJson = (v) => (typeof v === "string" ? v : JSON.stringify(v));

let toastTimer;
function toast(message) {
  const t = byId("toast");
  t.textContent = message;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.hidden = true), 3500);
}

// ------------------------------------------------------------------ API with demo fallback
const state = {
  demo: false, results: null, specId: null, generated: [], queue: [], selected: null,
  lastRun: null, metric: "line", charts: {},
};

function setDemo(on) {
  state.demo = state.demo || on;
  byId("demo-banner").hidden = !state.demo;
}

async function api(method, path, body) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try { detail = (await res.json()).detail || detail; } catch { /* not JSON */ }
    const err = new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    err.status = res.status;
    throw err;
  }
  return res.json();
}

async function call(method, path, body, demoFn) {
  try {
    return await api(method, path, body);
  } catch (err) {
    const notReady = err.status === undefined || [404, 405, 501].includes(err.status);
    if (!notReady) throw err;
    setDemo(true);
    return demoFn();
  }
}

// ------------------------------------------------------------------ demo data (made-up numbers)
const DEMO_SPEC = `module: pricing_engine
functions:
  - name: validate_quantity
    params:
      - {name: qty, type: int, min: 1, max: 100, step: 1}
    raises: {exception: InvalidQuantityError, when: out_of_range}
    returns: {echo: qty}
  - name: calculate_discount
    params:
      - {name: tier, type: enum, values: [STANDARD, SILVER, GOLD]}
      - {name: coupon, type: enum, values: [NONE, WELCOME10, VIP20]}
      - {name: is_flash_sale, type: bool}
    decision_table:
      conditions: [tier, coupon, is_flash_sale]
      rules:
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: false}, expect: 0.20}
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: true}, expect: 0.30}
`;

const MODULES = ["pricing_engine", "inventory_service", "checkout_controller", "auth_service", "refund_service"];
const DEMO = {
  dashboard() {
    const positions = {
      risk: [1, 2, 3, 5, 6, 8, 9, 12, 14, 15, 18, 21, 24, 27, 30, 33, 38, 41, 47, 55],
      greedy: [2, 4, 7, 9, 13, 16, 20, 24, 29, 33, 38, 44, 50, 57, 63, 70, 78, 81, 85, 88],
      random: [5, 9, 12, 20, 31, 40, 49, 58, 63, 70, 74, 80, 86, 95, 101, 110, 116, 120, 129, 133],
      original: [23, 30, 41, 47, 52, 60, 66, 71, 79, 82, 88, 92, 99, 104, 111, 118, 122, 128, 131, 136],
    };
    const dynamicAdded = (state.generated || []).length + (state.queue || []).length;
    return {
      kpis: {
        total_tests: 140 + dynamicAdded,
        faults_detected: 19,
        faults_total: 20,
        pending_reviews: (state.queue || []).filter((q) => q.review_status === "PENDING_REVIEW").length || 3,
      },
      coverage: {
        before: { label: "Baseline manual (18 tests)", total: { line: 50.0, branch: 33.0 },
          modules: Object.fromEntries(MODULES.map((m, i) => [m, { line: 40 + 5 * i, branch: 25 + 4 * i }])) },
        after: { label: "Optimized suite", total: { line: 92.0, branch: 86.0 },
          modules: Object.fromEntries(MODULES.map((m, i) => [m, { line: 90 + i, branch: 82 + 2 * i }])) },
      },
      prioritization: { n_tests: 140 + dynamicAdded, n_faults: 20, first_fault_positions: positions,
        apfd: { risk: 0.887, greedy: 0.682, random: 0.476, original: 0.428 } },
      latest_run: state.lastRun || {
        run_id: 1,
        strategy: "risk",
        total: 140 + dynamicAdded,
        passed: 140 + dynamicAdded,
        failed: 0,
        started_at: new Date().toISOString(),
      },
    };
  },
  specs: () => ({ id: 1, name: "pricing.spec.yaml", format: "yaml" }),
  combinatorial() {
    const t = (id, tech, fn, inputs, expected) => ({ test_id: id, technique: tech, target_function: fn, inputs, expected });
    return { tests: [
      t("TC-EP-PRI-001", "EP", "validate_quantity", { qty: -9 }, { raises: "InvalidQuantityError" }),
      t("TC-EP-PRI-002", "EP", "validate_quantity", { qty: 50 }, 50),
      t("TC-EP-PRI-003", "EP", "validate_quantity", { qty: 110 }, { raises: "InvalidQuantityError" }),
      t("TC-EP-PRI-004", "EP", "calculate_discount", { tier: "GOLD", coupon: "NONE", is_flash_sale: false }, 0.1),
      ...[0, 1, 2, 99, 100, 101].map((q, i) => t(`TC-BVA-PRI-00${i + 1}`, "BVA", "validate_quantity", { qty: q },
        q >= 1 && q <= 100 ? q : { raises: "InvalidQuantityError" })),
      t("TC-DT-PRI-001", "DT", "calculate_discount", { tier: "GOLD", coupon: "VIP20", is_flash_sale: false }, 0.2),
      t("TC-DT-PRI-002", "DT", "calculate_discount", { tier: "GOLD", coupon: "VIP20", is_flash_sale: true }, 0.3),
    ] };
  },
  ai: () => ({ queued: 1 }),
  queue() {
    const code = (name, body) => `from sut_orderbooker import inventory_service\n\n\ndef ${name}():\n${body}\n`;
    return [
      { id: 101, test_id: "TC-AI-001", target_module: "inventory_service", target_function: "reserve", review_status: "PENDING_REVIEW",
        code: code("test_reserve_rolls_back_on_failure", "    inv = inventory_service.InventoryService()\n    inv.restock(\"SKU-1\", 5)\n    try:\n        inv.reserve(\"SKU-1\", 6)\n    except inventory_service.OutOfStockError:\n        pass\n    assert inv.stock_of(\"SKU-1\") == 5") },
      { id: 102, test_id: "TC-AI-002", target_module: "inventory_service", target_function: "release", review_status: "PENDING_REVIEW",
        code: code("test_release_returns_units", "    inv = inventory_service.InventoryService()\n    inv.restock(\"SKU-2\", 3)\n    inv.reserve(\"SKU-2\", 2)\n    inv.release(\"SKU-2\", 2)\n    assert inv.stock_of(\"SKU-2\") == 3") },
      { id: 103, test_id: "TC-AI-003", target_module: "inventory_service", target_function: "stock_of", review_status: "PENDING_REVIEW",
        code: code("test_unknown_sku_has_zero_stock", "    assert inventory_service.InventoryService().stock_of(\"NOPE\") == 0") },
    ];
  },
  review(item, action, body) {
    const status = action === "reject" ? "REJECTED" : "APPROVED";
    return { ...item, code: body.code ?? item.code, review_status: status, reviewer: body.reviewer };
  },
  execute(strategy) {
    const baseTests = ["TC-BVA-PRI-005", "TC-DT-PRI-018", "TC-UI-WF01", "TC-EP-INV-002", "TC-AI-001", "TC-BVA-PRI-001",
      "TC-UI-WF03", "TC-DT-PRI-004", "TC-EP-PRI-002", "TC-UI-WF02", "TC-BVA-INV-005", "TC-EP-PRI-009"];
    const generatedIds = (state.generated || []).map((t) => t.test_id);
    const approvedAIIds = (state.queue || [])
      .filter((q) => q.review_status === "APPROVED")
      .map((q) => q.test_id);
    const tests = [...new Set([...baseTests, ...generatedIds, ...approvedAIIds])];

    let rows = tests.map((id, i) => {
      const isAI = id.includes("-AI-");
      const isUI = id.includes("-UI-");
      const isDT = id.includes("-DT-");
      const isBVA = id.includes("-BVA-");
      const D = isUI ? 0.90 : isAI ? 0.85 : isDT ? 0.80 : isBVA ? 0.75 : 0.60;
      const C = isAI ? 0.80 : isUI ? 0.85 : +((i * 37) % 10 / 10).toFixed(2);
      const F = isAI ? 0.90 : isUI ? 0.95 : (i % 3 === 0 ? 0.8 : 0.5);
      const U = isUI ? 1.00 : isAI ? 0.50 : 0.20;
      const risk = +(0.35 * D + 0.25 * C + 0.25 * F + 0.15 * U).toFixed(3);

      const queueItem = (state.queue || []).find((q) => q.test_id === id);
      let status = "passed";
      let error = null;
      if (queueItem && queueItem.code) {
        if (queueItem.code.includes("999") || queueItem.code.includes("assert False")) {
          status = "failed";
          error = queueItem.code.includes("9999")
            ? "AssertionError: assert pricing_engine.validate_quantity(50) == 9999"
            : "AssertionError: assert pricing_engine.validate_quantity(50) == 999";
        }
      }
      return { test_id: id, D, C, F, U, risk, status, error, duration_ms: 4 + (i * 7) % 40 };
    });
    if (strategy === "risk") rows.sort((a, b) => b.risk - a.risk);
    else if (strategy === "greedy") rows.sort((a, b) => b.U - a.U);
    else if (strategy === "random") rows.sort((a, b) => ((a.duration_ms * 31) % 17) - ((b.duration_ms * 31) % 17));
    else rows.sort((a, b) => a.test_id.localeCompare(b.test_id));
    rows = rows.map((r, i) => ({ rank: i + 1, ...r }));
    const passed = rows.filter((r) => r.status === "passed").length;
    const failed = rows.filter((r) => r.status !== "passed").length;
    return { run_id: (state.lastRun?.run_id || 0) + 1, strategy, total: rows.length, passed, failed, order: rows };
  },
};

// ------------------------------------------------------------------ tabs
function showView(name) {
  const headings = { dashboard: ["Dashboard", "An overview of your testing workbench."], generate: ["Specs & Generation", "Import a specification and generate test cases."], review: ["Human Review", "Review, edit, approve or reject AI-generated test cases before execution."], execute: ["Prioritized Run", "Prioritize your suite by risk and execute approved tests."], reports: ["Reports", "Analyze coverage, prioritization and IEEE 829 test results."] };
  const heading = document.getElementById("workspace-title");
  if (heading) {
    heading.textContent = headings[name][0];
    document.getElementById("workspace-subtitle").textContent = headings[name][1];
    document.querySelectorAll(".workflow button").forEach(button => button.setAttribute("aria-current", String(button.dataset.destination === name)));
  }
  for (const tab of document.querySelectorAll(".tabs [role=tab]")) {
    tab.setAttribute("aria-selected", String(tab.dataset.view === name));
  }
  for (const view of document.querySelectorAll(".view")) {
    view.hidden = view.id !== `view-${name}`;
  }
  if (location.hash !== `#${name}`) history.replaceState(null, "", `#${name}`);

  // Cross-tab state synchronization
  if (name === "review") {
    loadQueue().catch(() => {});
  } else if (name === "dashboard") {
    call("GET", "/dashboard", null, DEMO.dashboard)
      .then((d) => renderDashboard(d))
      .catch(() => {});
  } else if (name === "reports") {
    call("GET", "/dashboard", null, DEMO.dashboard)
      .then((d) => {
        if (d && d.latest_run) state.lastRun = d.latest_run;
        renderReports();
      })
      .catch(() => renderReports());
  }
}

// ------------------------------------------------------------------ dashboard
function apfdCurve(positions, n, m) {
  const pts = [];
  for (let k = 0; k <= n; k++) pts.push({ x: k / n, y: positions.filter((p) => p <= k).length / m });
  return pts;
}

function coverageRows(cov) {
  const mods = [...new Set([...Object.keys(cov.before.modules || {}), ...Object.keys(cov.after.modules || {})])];
  const z = { line: 0, branch: 0 };
  return [...mods.map((m) => ({ module: m, before: cov.before.modules[m] || z, after: cov.after.modules[m] || z })),
          { module: "TOTAL", before: cov.before.total, after: cov.after.total }];
}

function fillTable(table, headers, rows) {
  table.replaceChildren(
    el("thead", {}, el("tr", {}, headers.map((h) => el("th", { class: h.num ? "num" : null }, h.label)))),
    el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c, i) => el("td", { class: headers[i].num ? "num" : null }, c))))),
  );
}

function renderDashboard(d) {
  state.results = d;
  const cov = d.coverage, p = d.prioritization, k = d.kpis || {};
  byId("kpi-total-tests").textContent = k.total_tests ?? "–";
  byId("kpi-line").textContent = fmtPct(cov?.after.total.line);
  byId("kpi-branch").textContent = fmtPct(cov?.after.total.branch);
  byId("kpi-line-delta").textContent = cov ? `+${(cov.after.total.line - cov.before.total.line).toFixed(1)} pts vs baseline` : "";
  byId("kpi-branch-delta").textContent = cov ? `+${(cov.after.total.branch - cov.before.total.branch).toFixed(1)} pts vs baseline` : "";
  byId("kpi-apfd").textContent = p?.apfd?.risk !== undefined ? p.apfd.risk.toFixed(3) : "–";
  byId("kpi-faults").textContent = k.faults_total ? `${k.faults_detected}/${k.faults_total}` : "–";
  updateReviewCount(k.pending_reviews);

  if (d.latest_run && !state.lastRun) {
    state.lastRun = d.latest_run;
    renderReports();
  }

  if (cov) {
    fillTable(byId("coverage-table"),
      [{ label: "Module" }, { label: "Line before", num: 1 }, { label: "Line after", num: 1 },
       { label: "Branch before", num: 1 }, { label: "Branch after", num: 1 }],
      coverageRows(cov).map((r) => [r.module, r.before.line.toFixed(1), r.after.line.toFixed(1),
                                     r.before.branch.toFixed(1), r.after.branch.toFixed(1)]));
  }
  if (p) {
    const names = orderedStrategies(Object.keys(p.apfd));
    fillTable(byId("apfd-table"), [{ label: "Strategy" }, { label: "APFD", num: 1 }, { label: "Faults detected", num: 1 }],
      names.map((s) => [s, p.apfd[s].toFixed(3), `${(p.first_fault_positions[s] || []).length}/${p.n_faults}`]));
  }
  drawCharts();
}

function orderedStrategies(names) {
  return [...STRATEGIES.filter((s) => names.includes(s)), ...names.filter((s) => !STRATEGIES.includes(s)).sort()];
}

const chartFont = { family: "system-ui, sans-serif", size: 12 };
function baseOptions() {
  return {
    responsive: true, maintainAspectRatio: false, animation: false,
    plugins: { legend: { position: "top", align: "start", labels: { boxWidth: 12, color: "#52514e", font: chartFont } },
               tooltip: { intersect: false } },
    scales: {
      x: { grid: { display: false }, ticks: { color: "#898781", font: chartFont }, border: { color: "#c3c2b7" } },
      y: { grid: { color: "#e1e0d9" }, ticks: { color: "#898781", font: chartFont }, border: { display: false } },
    },
  };
}

function drawCharts() {
  const d = state.results;
  if (!window.Chart || !d) return; // offline: the table views stay available
  Object.values(state.charts).forEach((c) => c.destroy());
  state.charts = {};
  if (d.coverage) {
    const rows = coverageRows(d.coverage);
    const m = state.metric;
    const opts = baseOptions();
    opts.scales.y.min = 0; opts.scales.y.max = 100;
    opts.plugins.tooltip.callbacks = { label: (c) => `${c.dataset.label}: ${c.parsed.y.toFixed(1)}%` };
    opts.plugins.title = { display: true, text: m === "line" ? "Line coverage (%)" : "Branch coverage (%)",
                           align: "start", color: "#0b0b0b", font: { ...chartFont, size: 13 } };
    state.charts.coverage = new Chart(document.getElementById("chart-coverage"), {
      type: "bar",
      data: { labels: rows.map((r) => r.module),
              datasets: [
                { label: d.coverage.before.label || "Before", data: rows.map((r) => r.before[m]), backgroundColor: BEFORE,
                  borderRadius: 4, borderSkipped: "bottom", maxBarThickness: 28 },
                { label: d.coverage.after.label || "After", data: rows.map((r) => r.after[m]), backgroundColor: SERIES[0],
                  borderRadius: 4, borderSkipped: "bottom", maxBarThickness: 28 },
              ] },
      options: opts,
    });
  }
  const p = d.prioritization;
  if (p) {
    const names = orderedStrategies(Object.keys(p.first_fault_positions));
    const opts = baseOptions();
    opts.interaction = { mode: "nearest", axis: "x", intersect: false };
    opts.scales.x = { ...opts.scales.x, type: "linear", min: 0, max: 1,
                      title: { display: true, text: "Fraction of suite executed", color: "#52514e" } };
    opts.scales.y = { ...opts.scales.y, min: 0, max: 1,
                      title: { display: true, text: "Fraction of faults detected", color: "#52514e" } };
    opts.plugins.tooltip.callbacks = {
      title: (items) => `${Math.round(items[0].parsed.x * p.n_tests)} of ${p.n_tests} tests run`,
      label: (c) => `${c.dataset.label}: ${Math.round(c.parsed.y * 100)}% of faults`,
    };
    const STYLE_MAP = {
      risk: { width: 3.5, dash: [] },
      greedy: { width: 2.8, dash: [6, 4] },
      random: { width: 2, dash: [] },
      original: { width: 2.2, dash: [2, 3] },
    };
    state.charts.apfd = new Chart(document.getElementById("chart-apfd"), {
      type: "line",
      data: { datasets: names.map((s, i) => {
        const style = STYLE_MAP[s] || { width: 2, dash: [] };
        return {
          label: `${s} (APFD ${p.apfd[s]?.toFixed(3) ?? "–"})`,
          data: apfdCurve(p.first_fault_positions[s], p.n_tests, p.n_faults),
          borderColor: SERIES[i] || BEFORE, backgroundColor: SERIES[i] || BEFORE,
          borderWidth: style.width,
          borderDash: style.dash,
          pointRadius: 0, pointHoverRadius: 4, stepped: "after",
        };
      }) },
      options: opts,
    });
  }
}

function addMetricToggle() {
  const wrap = el("div", { class: "row", role: "group", "aria-label": "Coverage metric" },
    ...["line", "branch"].map((m) => el("button", {
      "data-testid": `metric-${m}`, "aria-pressed": String(m === state.metric),
      onclick: (ev) => {
        state.metric = m;
        ev.currentTarget.parentElement.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === ev.currentTarget)));
        drawCharts();
      },
    }, m === "line" ? "Line" : "Branch")));
  document.getElementById("chart-coverage").parentElement.before(wrap);
}

// ------------------------------------------------------------------ generation
function renderGenerated(tests) {
  state.generated = tests;
  byId("generated-count").textContent = `(${tests.length})`;
  const counts = {};
  tests.forEach((t) => (counts[t.technique] = (counts[t.technique] || 0) + 1));
  byId("technique-chips").replaceChildren(...Object.entries(counts).map(([k, v]) => el("span", { class: "chip" }, `${k}: ${v}`)));
  byId("generated-table").querySelector("tbody").replaceChildren(...tests.map((t) =>
    el("tr", { "data-testid": `generated-row-${t.test_id}` },
      el("td", {}, el("code", {}, t.test_id)),
      el("td", {}, el("span", { class: "tech" }, t.technique)),
      el("td", {}, t.target_function),
      el("td", {}, el("code", {}, fmtJson(t.inputs))),
      el("td", {}, el("code", {}, fmtJson(t.expected))))));
}

async function uploadSpec() {
  const content = document.getElementById("spec-text").value.trim();
  if (!content) throw new Error("Paste or load a spec first.");
  const spec = await call("POST", "/specs", { name: "workbench-spec.yaml", format: "yaml", content }, DEMO.specs);
  state.specId = spec.id;
  return spec;
}

async function refreshDashboard() {
  try {
    const d = await call("GET", "/dashboard", null, DEMO.dashboard);
    renderDashboard(d);
  } catch { /* offline fallback */ }
}

async function generateCombinatorial() {
  const spec = await uploadSpec();
  const res = await call("POST", "/generate/combinatorial", { spec_id: spec.id }, DEMO.combinatorial);
  renderGenerated(res.tests || []);
  toast(`Generated ${res.tests?.length ?? 0} test cases (EP / BVA / DT).`);
  await refreshDashboard();
}

async function generateAI() {
  const spec = await uploadSpec();
  const res = await call("POST", "/generate/ai", { spec_id: spec.id }, DEMO.ai);
  toast(`${res.queued ?? "New"} AI test is waiting for human review.`);
  await loadQueue();
  await refreshDashboard();
  showView("review");
}

// ------------------------------------------------------------------ HITL review
function updateReviewCount(n) {
  const pending = n !== undefined ? n : state.queue.filter((q) => q.review_status === "PENDING_REVIEW").length;
  byId("review-count").textContent = pending;
  if (state.results && state.results.kpis) {
    state.results.kpis.pending_reviews = pending;
  }
}

async function loadQueue() {
  state.queue = await call("GET", "/review/queue", null, DEMO.queue);
  renderQueue();
}

function renderQueue() {
  const list = byId("review-queue");
  const query = document.getElementById("review-search").value.toLowerCase();
  const filter = document.getElementById("review-filter").value;
  const visible = state.queue.filter(item => (!filter || item.review_status === filter) &&
    `${item.test_id} ${item.target_module} ${item.target_function}`.toLowerCase().includes(query));
  document.getElementById("queue-total").textContent = `(${state.queue.length})`;
  if (!state.queue.length) {
    list.replaceChildren(el("li", { class: "empty" }, "Nothing to review."));
    document.getElementById("review-code").disabled = true;
    for (const b of ["btn-approve", "btn-save-approve", "btn-reject"]) byId(b).disabled = true;
  } else {
    list.replaceChildren(...visible.map((item) => el("li", {},
      el("button", { "data-testid": `queue-item-${item.test_id}`, "aria-current": String(state.selected?.id === item.id),
                     onclick: () => selectItem(item.id) },
        el("strong", {}, item.test_id),
        el("span", { class: "muted" }, `${item.target_module}.${item.target_function}`),
        el("span", { class: `status ${item.review_status}` }, item.review_status)))));
    if (!visible.length) list.replaceChildren(el("li", { class: "empty" }, "No matching test cases."));
  }
  updateReviewCount();
}

function selectItem(id) {
  const item = state.queue.find((q) => q.id === id);
  if (!item) return;
  state.selected = item;
  const pending = item.review_status === "PENDING_REVIEW";
  byId("review-title").textContent = `${item.test_id} · ${item.target_module}.${item.target_function}`;
  const status = byId("review-status");
  status.textContent = item.review_status;
  status.className = `status ${item.review_status}`;
  const code = document.getElementById("review-code");
  code.value = item.code || "";
  code.dataset.original = item.original_code ?? item.code ?? "";
  document.getElementById("review-original").textContent = code.dataset.original;
  code.disabled = !pending;
  for (const b of ["btn-approve", "btn-save-approve", "btn-reject"]) byId(b).disabled = !pending;

  const reEditBtn = byId("btn-re-edit");
  if (reEditBtn) reEditBtn.style.display = pending ? "none" : "inline-flex";
  const reEditHint = byId("re-edit-hint");
  if (reEditHint) reEditHint.style.display = pending ? "none" : "block";

  renderDiff();
  renderQueue();
}

function enableReEdit() {
  const code = document.getElementById("review-code");
  code.disabled = false;
  code.focus();
  byId("btn-save-approve").disabled = false;
  const reEditBtn = byId("btn-re-edit");
  if (reEditBtn) reEditBtn.style.display = "none";
  const reEditHint = byId("re-edit-hint");
  if (reEditHint) reEditHint.style.display = "none";
  toast("Đã mở khóa! Bạn có thể chỉnh sửa code và bấm 'Save edit & approve'.");
}

function lineDiff(a, b) {
  const x = a.split("\n"), y = b.split("\n");
  const n = x.length, m = y.length;
  const L = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
    L[i][j] = x[i] === y[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = [];
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (x[i] === y[j]) { out.push([" ", x[i]]); i++; j++; }
    else if (L[i + 1][j] >= L[i][j + 1]) out.push(["-", x[i++]]);
    else out.push(["+", y[j++]]);
  }
  while (i < n) out.push(["-", x[i++]]);
  while (j < m) out.push(["+", y[j++]]);
  return out;
}

function renderDiff() {
  const code = document.getElementById("review-code");
  const diff = lineDiff(code.dataset.original || "", code.value);
  const changed = diff.some(([op]) => op !== " ");
  byId("review-diff").replaceChildren(...(changed
    ? diff.map(([op, text]) => el("div", { class: op === "+" ? "add" : op === "-" ? "del" : null }, `${op} ${text}`))
    : [el("span", { class: "muted" }, "No changes.")]));

  if (state.selected && changed && !code.disabled) {
    byId("btn-save-approve").disabled = false;
  }
}

async function review(action) {
  const item = state.selected;
  if (!item) return;
  const reviewer = document.getElementById("reviewer").value.trim();
  if (!reviewer) throw new Error("Enter the reviewer name.");
  const body = { reviewer };
  const currentCode = document.getElementById("review-code").value;
  if (action === "edit" || (action === "approve" && currentCode)) {
    body.code = currentCode;
  }
  if (action === "reject") {
    body.reason = document.getElementById("reject-reason").value.trim();
    if (!body.reason) throw new Error("Give a reason for the rejection.");
  }
  const updated = await call("POST", `/review/${item.id}/${action}`, body, () => DEMO.review(item, action, body));
  Object.assign(item, updated);
  selectItem(item.id);
  updateReviewCount();
  await refreshDashboard();
  toast(`${item.test_id}: ${item.review_status}`);
}

// ------------------------------------------------------------------ execution
async function execute() {
  const strategy = document.getElementById("strategy").value;
  byId("btn-execute").disabled = true;
  try {
    const run = await call("POST", "/execute", { strategy }, () => DEMO.execute(strategy));
    state.lastRun = run;
    byId("run-summary").textContent = `Run #${run.run_id} · ${run.strategy}: ${run.passed}/${run.total} passed, ${run.failed} failed`;
    const metricTips = {
      D: { title: "Defects D", text: "Mật độ lỗi lịch sử của module (α = 0.4)" },
      C: { title: "Churn C", text: "Tần suất sửa đổi mã nguồn (β = 0.3)" },
      F: { title: "Recent F", text: "Tần suất thất bại gần đây của test (γ = 0.2)" },
      U: { title: "Uncov. U", text: "Độ phủ bổ sung chưa bao quát (δ = 0.1)" },
    };
    byId("run-table").querySelector("tbody").replaceChildren(...(run.order || []).map((r) =>
      el("tr", { "data-testid": `run-row-${r.rank}` },
        el("td", { "data-tooltip": `Hạng thực thi: #${r.rank} / ${run.total}`, "data-tooltip-title": "Thứ tự ưu tiên" }, r.rank),
        el("td", {}, el("code", { "data-tooltip": `Mã ca kiểm thử: ${r.test_id}`, "data-tooltip-title": "Test ID" }, r.test_id)),
        el("td", { class: "num", "data-tooltip": `Điểm rủi ro tổng hợp: ${r.risk?.toFixed(3)}`, "data-tooltip-title": "Chỉ số R(t)", "data-tooltip-formula": "R(t) = α·D + β·C + γ·F + δ·U" }, r.risk?.toFixed(3) ?? "–"),
        ...["D", "C", "F", "U"].map((k) => el("td", { class: "num", "data-tooltip": `${metricTips[k].text}: ${r[k] ?? 0}`, "data-tooltip-title": metricTips[k].title }, r[k] ?? "–")),
        el("td", {}, el("span", {
          class: `status ${r.status}`,
          "data-tooltip": r.error ? `Lỗi: ${r.error}` : `Trạng thái: ${r.status.toUpperCase()}`,
          "data-tooltip-title": r.error ? "Execution Failed" : "Status",
          onclick: r.error ? () => alert(`Chi tiết lỗi thực thi (${r.test_id}):\n\n${r.error}`) : null,
          style: r.error ? "cursor: pointer; text-decoration: underline dotted;" : null,
        }, r.status)),
        el("td", { class: "num", "data-tooltip": `Thời gian thực thi: ${r.duration_ms} ms`, "data-tooltip-title": "Duration" }, r.duration_ms ?? "–"))));
    renderReports();
    await refreshDashboard();
    toast(`Run #${run.run_id} finished (${run.strategy}).`);
  } finally {
    byId("btn-execute").disabled = false;
  }
}

function renderReports() {
  const run = state.lastRun;
  byId("report-run").textContent = run ? `Latest run: #${run.run_id} (${run.strategy})` : "No run yet.";
  for (const [id, ext] of [["btn-report-html", "html"], ["btn-report-md", "md"]]) {
    const a = byId(id);
    a.setAttribute("aria-disabled", String(!run));
    if (run && !state.demo) {
      a.href = `/api/report/${run.run_id}.${ext}?t=${Date.now()}`;
      a.target = "_blank";
    } else {
      a.removeAttribute("href");
    }
  }
}

// ------------------------------------------------------------------ wiring
function guard(fn) {
  return async (ev) => {
    try { await fn(ev); } catch (err) { toast(`Error: ${err.message}`); }
  };
}

function initWorkbenchLayout() {
  const header = el("header", { class: "workspace-header" },
    el("div", {}, el("h1", { id: "workspace-title" }, "Dashboard"),
      el("p", { id: "workspace-subtitle" }, "An overview of your testing workbench.")),
    el("a", { class: "workspace-help", href: "/docs", target: "_blank", rel: "noopener" }, "Help & API docs ↗"));
  const workflow = el("nav", { class: "workflow", "aria-label": "Testing workflow" });
  [["Import", "Load specification", "generate"], ["Generate", "Create test cases", "generate"],
    ["Review", "Human validation", "review"], ["Run", "Execute prioritized tests", "execute"],
    ["Report", "Analyze & export results", "reports"]].forEach(([title, description, destination], index) => {
    workflow.append(el("button", { type: "button", "data-destination": destination, onclick: () => showView(destination) },
      el("span", { class: "step-number" }, index + 1), el("span", {}, el("strong", {}, title), el("small", {}, description))));
  });
  const main = document.querySelector("main");
  main.before(header);
  main.prepend(workflow);
}

async function init() {
  initWorkbenchLayout();
  document.getElementById("review-search").addEventListener("input", renderQueue);
  document.getElementById("review-filter").addEventListener("change", renderQueue);
  document.querySelectorAll(".tabs [role=tab]").forEach((t) => t.addEventListener("click", () => showView(t.dataset.view)));
  const VIEWS = ["dashboard", "generate", "review", "execute", "reports"];
  const fromHash = () => showView(VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "dashboard");
  window.addEventListener("hashchange", fromHash);
  fromHash();

  document.getElementById("spec-text").value = DEMO_SPEC;
  byId("spec-file").addEventListener("change", guard(async (ev) => {
    const file = ev.target.files[0];
    if (file) document.getElementById("spec-text").value = await file.text();
  }));
  byId("btn-generate-combinatorial").addEventListener("click", guard(generateCombinatorial));
  byId("btn-generate-ai").addEventListener("click", guard(generateAI));
  byId("btn-approve").addEventListener("click", guard(() => review("approve")));
  byId("btn-save-approve").addEventListener("click", guard(() => review("edit")));
  byId("btn-reject").addEventListener("click", guard(() => review("reject")));
  byId("btn-re-edit")?.addEventListener("click", enableReEdit);
  byId("re-edit-hint")?.addEventListener("click", enableReEdit);
  document.getElementById("review-code").addEventListener("input", renderDiff);
  byId("btn-execute").addEventListener("click", guard(execute));
  for (const id of ["btn-report-html", "btn-report-md"]) {
    byId(id).addEventListener("click", (ev) => {
      if (state.demo) { ev.preventDefault(); toast("Report export needs the backend (Phase 7A)."); }
    });
  }
  addMetricToggle();
  initTooltips();

  await guard(async () => renderDashboard(await call("GET", "/dashboard", null, DEMO.dashboard)))();
  await guard(loadQueue)();
  renderReports();
  window.addEventListener("load", drawCharts); // Chart.js is loaded with defer
  document.body.dataset.ready = "true";
}

function initTooltips() {
  const tip = document.createElement("div");
  tip.id = "ato-tooltip";
  tip.setAttribute("role", "tooltip");
  tip.setAttribute("aria-hidden", "true");
  document.body.appendChild(tip);

  let currentTarget = null;

  function showTip(el) {
    if (!el) return;
    const text = el.getAttribute("data-tooltip");
    if (!text) return;

    currentTarget = el;
    const title = el.getAttribute("data-tooltip-title");
    const formula = el.getAttribute("data-tooltip-formula");

    let html = "";
    if (title) html += `<div class="tt-title">${title}</div>`;
    html += `<div class="tt-body">${text}</div>`;
    if (formula) html += `<div class="tt-formula">${formula}</div>`;
    tip.innerHTML = html;

    tip.classList.add("visible");
    tip.setAttribute("aria-hidden", "false");

    const rect = el.getBoundingClientRect();
    const tipWidth = tip.offsetWidth;
    const tipHeight = tip.offsetHeight;

    let left = rect.left + (rect.width / 2) - (tipWidth / 2);
    let top = rect.top - tipHeight - 8;

    if (left < 10) left = 10;
    if (left + tipWidth > window.innerWidth - 10) {
      left = window.innerWidth - tipWidth - 10;
    }
    if (top < 10) {
      top = rect.bottom + 8;
    }

    tip.style.left = `${left}px`;
    tip.style.top = `${top}px`;
  }

  function hideTip(e) {
    if (!currentTarget) return;
    if (e && e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest("[data-tooltip]") === currentTarget) {
      return;
    }
    currentTarget = null;
    tip.classList.remove("visible");
    tip.setAttribute("aria-hidden", "true");
  }

  document.addEventListener("mouseover", (e) => {
    const el = e.target.closest && e.target.closest("[data-tooltip]");
    if (el) showTip(el);
  });

  document.addEventListener("mouseout", (e) => {
    hideTip(e);
  });

  document.addEventListener("focusin", (e) => {
    const el = e.target.closest && e.target.closest("[data-tooltip]");
    if (el) showTip(el);
  });

  document.addEventListener("focusout", () => {
    hideTip();
  });

  window.addEventListener("scroll", () => {
    hideTip();
  }, { passive: true });
}

document.addEventListener("DOMContentLoaded", init);
