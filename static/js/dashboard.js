/**
 * dashboard.js
 * Loads and renders all dashboard data:
 *   - KPI stats cards
 *   - Risk distribution doughnut chart
 *   - AI confidence scores bar chart
 *   - Verifications table with pagination
 * Auto-refreshes every 30 seconds.
 */

"use strict";

// ── Chart instances ────────────────────────────────────────────────────────────
let riskChart       = null;
let confidenceChart = null;
let currentPage     = 1;

// ── Color palette (must match CSS vars) ───────────────────────────────────────
const COLORS = {
  Low:      "hsl(145, 80%, 50%)",
  Medium:   "hsl(38,  90%, 55%)",
  High:     "hsl(28,  90%, 55%)",
  Critical: "hsl(355, 85%, 58%)",
  primary:  "hsl(220, 90%, 60%)",
  cyan:     "hsl(190, 90%, 55%)",
  bg:       "hsl(222, 26%, 14%)",
};

const STATUS_CLASSES = {
  Verified: "status-verified",
  Pending:  "status-pending",
  Flagged:  "status-flagged",
  Rejected: "status-rejected",
};

// ── Chart.js global defaults ───────────────────────────────────────────────────
Chart.defaults.color            = "hsl(220, 10%, 58%)";
Chart.defaults.font.family      = "'Inter', sans-serif";
Chart.defaults.borderColor      = "hsl(222, 20%, 22%)";
Chart.defaults.plugins.legend.display = false;

// ── Init Risk Doughnut ─────────────────────────────────────────────────────────
function initRiskChart() {
  const ctx = document.getElementById("riskChart").getContext("2d");
  riskChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: ["Low", "Medium", "High", "Critical"],
      datasets: [{
        data: [0, 0, 0, 0],
        backgroundColor: [
          "hsla(145, 80%, 50%, 0.85)",
          "hsla(38,  90%, 55%, 0.85)",
          "hsla(28,  90%, 55%, 0.85)",
          "hsla(355, 85%, 58%, 0.85)",
        ],
        borderColor: [
          "hsl(145, 80%, 50%)",
          "hsl(38,  90%, 55%)",
          "hsl(28,  90%, 55%)",
          "hsl(355, 85%, 58%)",
        ],
        borderWidth: 2,
        hoverOffset: 8,
      }],
    },
    options: {
      cutout: "72%",
      animation: { animateRotate: true, duration: 900 },
      plugins: {
        tooltip: {
          callbacks: {
            label: (ctx) => `  ${ctx.label}: ${ctx.parsed}`,
          },
          backgroundColor: "hsl(222, 28%, 10%)",
          borderColor: "hsl(222, 20%, 22%)",
          borderWidth: 1,
          padding: 10,
        },
      },
    },
  });
}

// ── Init Confidence Bar Chart ──────────────────────────────────────────────────
function initConfidenceChart() {
  const ctx = document.getElementById("confidenceChart").getContext("2d");
  confidenceChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels: [],
      datasets: [{
        label: "Confidence Score",
        data: [],
        backgroundColor: (ctx) => {
          const v = ctx.raw;
          if (v >= 80) return "hsla(145, 80%, 50%, 0.75)";
          if (v >= 60) return "hsla(220, 90%, 60%, 0.75)";
          if (v >= 40) return "hsla(38,  90%, 55%, 0.75)";
          return "hsla(355, 85%, 58%, 0.75)";
        },
        borderRadius: 6,
        borderSkipped: false,
        maxBarThickness: 40,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 700 },
      scales: {
        y: {
          min: 0, max: 100,
          grid: { color: "hsla(222, 20%, 22%, 0.6)" },
          ticks: { stepSize: 25, callback: (v) => `${v}%` },
        },
        x: {
          grid: { display: false },
          ticks: { maxRotation: 35, minRotation: 0, font: { size: 10 } },
        },
      },
      plugins: {
        tooltip: {
          callbacks: { label: (c) => ` Confidence: ${c.parsed.y}%` },
          backgroundColor: "hsl(222, 28%, 10%)",
          borderColor: "hsl(222, 20%, 22%)",
          borderWidth: 1,
          padding: 10,
        },
      },
    },
  });
}

// ── Fetch + update stats ───────────────────────────────────────────────────────
async function loadStats() {
  try {
    const res  = await fetch("/api/stats");
    const data = await res.json();

    // KPI cards
    animateNumber("kpi-total-val",    data.total_users);
    animateNumber("kpi-verified-val", data.verified);
    animateNumber("kpi-flagged-val",  (data.flagged || 0) + (data.pending || 0));
    animateNumber("kpi-chain-val",    data.chain_height);

    // Metrics strip
    document.getElementById("metric-avg").textContent     = `${data.avg_confidence}%`;
    document.getElementById("metric-height").textContent  = data.chain_height;
    document.getElementById("metric-valid").textContent   = data.chain_valid ? "✓ Valid" : "✗ Alert";
    document.getElementById("metric-rejected").textContent = data.rejected;

    // Risk doughnut
    const rd = data.risk_distribution;
    riskChart.data.datasets[0].data = [rd.Low, rd.Medium, rd.High, rd.Critical];
    riskChart.update();

    // Donut center
    document.getElementById("donut-total").textContent = data.total_users;

    // Legend
    buildRiskLegend(rd);

  } catch (err) {
    console.warn("Failed to load stats:", err);
  }
}

function buildRiskLegend(rd) {
  const container = document.getElementById("risk-legend");
  const items = [
    { label: "Low",      count: rd.Low,      color: COLORS.Low },
    { label: "Medium",   count: rd.Medium,   color: COLORS.Medium },
    { label: "High",     count: rd.High,     color: COLORS.High },
    { label: "Critical", count: rd.Critical, color: COLORS.Critical },
  ];
  container.innerHTML = items.map((it) => `
    <div class="legend-item">
      <span class="legend-dot" style="background:${it.color}"></span>
      <span class="legend-name">${it.label}</span>
      <span class="legend-count">${it.count}</span>
    </div>
  `).join("");
}

// ── Fetch + render verifications table ────────────────────────────────────────
async function loadVerifications(page = 1) {
  currentPage = page;
  try {
    const res  = await fetch(`/api/verifications?page=${page}&limit=8`);
    const data = await res.json();

    renderTable(data.records);
    renderPagination(data.page, data.total_pages);
    document.getElementById("table-info").textContent =
      `Showing ${data.records.length} of ${data.total_records} records`;

    // Feed confidence chart with latest 10
    updateConfidenceChart(data.records.slice(0, 10));

  } catch (err) {
    document.getElementById("verification-tbody").innerHTML =
      `<tr><td colspan="8" class="table-loading">Failed to load data.</td></tr>`;
  }
}

function renderTable(records) {
  const tbody = document.getElementById("verification-tbody");
  if (!records.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="table-loading">No records found.</td></tr>`;
    return;
  }

  tbody.innerHTML = records.map((r, i) => `
    <tr>
      <td style="color:var(--clr-text-faint);font-size:0.75rem">#${r.id}</td>
      <td><strong>${escHtml(r.user_name)}</strong></td>
      <td class="mono" style="color:var(--clr-cyan)">${escHtml(r.id_number)}</td>
      <td>
        <div class="confidence-bar">
          <div class="conf-track">
            <div class="conf-fill" style="width:${r.confidence_score}%;background:${confColor(r.confidence_score)}"></div>
          </div>
          <span style="font-size:0.78rem;font-weight:600">${r.confidence_score}%</span>
        </div>
      </td>
      <td class="risk-${r.risk_level}">${r.risk_level}</td>
      <td><span class="badge ${STATUS_CLASSES[r.status] || ""}">${r.status}</span></td>
      <td class="mono" style="color:var(--clr-text-muted);font-size:0.76rem">#${r.blockchain_index ?? "—"}</td>
      <td style="color:var(--clr-text-faint);font-size:0.76rem">${fmtDate(r.timestamp)}</td>
    </tr>
  `).join("");
}

function renderPagination(page, totalPages) {
  const pg = document.getElementById("pagination");
  if (totalPages <= 1) { pg.innerHTML = ""; return; }

  let html = "";
  for (let i = 1; i <= totalPages; i++) {
    html += `<button class="page-btn ${i === page ? "active" : ""}"
               onclick="loadVerifications(${i})">${i}</button>`;
  }
  pg.innerHTML = html;
}

function updateConfidenceChart(records) {
  const labels = records.map((r) => r.user_name.split(" ")[0]);
  const data   = records.map((r) => r.confidence_score);
  confidenceChart.data.labels          = labels;
  confidenceChart.data.datasets[0].data = data;
  confidenceChart.update();
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function animateNumber(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  const start = parseInt(el.textContent) || 0;
  const diff  = target - start;
  const steps = 25;
  let  s      = 0;
  const timer = setInterval(() => {
    s++;
    el.textContent = Math.round(start + (diff * s) / steps);
    if (s >= steps) { clearInterval(timer); el.textContent = target; }
  }, 20);
}

function confColor(score) {
  if (score >= 80) return "hsl(145, 80%, 50%)";
  if (score >= 60) return "hsl(220, 90%, 60%)";
  if (score >= 40) return "hsl(38,  90%, 55%)";
  return "hsl(355, 85%, 58%)";
}

function fmtDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString() + " " + d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function escHtml(s) {
  return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}

// ── Bootstrap ─────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  initRiskChart();
  initConfidenceChart();
  loadStats();
  loadVerifications(1);

  // Auto-refresh every 30s
  setInterval(() => {
    loadStats();
    loadVerifications(currentPage);
  }, 30_000);
});
