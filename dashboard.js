// Draws all Chart.js charts from the logged-in user's data (/api/chart-data).
const rupee = (v) => "₹" + Number(v).toLocaleString("en-IN");
const compact = (v) => v >= 100000 ? "₹" + (v / 100000).toFixed(v % 100000 ? 1 : 0) + "L" : v >= 1000 ? "₹" + v / 1000 + "k" : "₹" + v;
const monthName = (ym) => { const [y, m] = ym.split("-"); return new Date(y, m - 1).toLocaleString("en", { month: "short", year: "2-digit" }); };
const GREEN = "#1f5c4a", GOLD = "#d9a441", RED = "#c2593b";
Chart.defaults.font.family = '"Plus Jakarta Sans","Segoe UI",sans-serif';
Chart.defaults.color = "#6b7b75";
const grid = { color: "#ece9de", drawBorder: false };
const tip = { backgroundColor: "#173f34", padding: 10, cornerRadius: 8,
  callbacks: { label: (c) => ` ${c.dataset.label || c.label}: ${rupee(c.parsed.y ?? c.parsed)}` } };

function empty(id, text) {
  document.getElementById(id).parentElement.innerHTML =
    `<div class="h-100 d-flex flex-column align-items-center justify-content-center text-muted"><i class="bi bi-graph-up fs-1"></i><small>${text}</small></div>`;
}
function areaGradient(ctx, color) {
  const g = ctx.createLinearGradient(0, 0, 0, 280);
  g.addColorStop(0, color + "55"); g.addColorStop(1, color + "00"); return g;
}
// plugin: writes the total in the middle of a doughnut
const centerText = { id: "centerText", afterDraw(chart, a, opts) {
  if (!opts.text) return;
  const { ctx, chartArea: { left, right, top, bottom } } = chart;
  const x = (left + right) / 2, y = (top + bottom) / 2;
  ctx.save(); ctx.textAlign = "center"; ctx.fillStyle = "#6b7b75"; ctx.font = "12px 'Plus Jakarta Sans'";
  ctx.fillText("Total spent", x, y - 12);
  ctx.fillStyle = "#173f34"; ctx.font = "800 20px 'Plus Jakarta Sans'"; ctx.fillText(opts.text, x, y + 12); ctx.restore(); } };

document.addEventListener("DOMContentLoaded", async () => {
  const ids = ["incomeExpenseChart", "categoryChart", "monthlyChart", "cashflowChart"].filter((i) => document.getElementById(i));
  if (!ids.length) return;
  let d;
  try { const r = await fetch("/api/chart-data"); if (!r.ok) throw 0; d = await r.json(); }
  catch (e) { ids.forEach((i) => empty(i, "Could not load chart data.")); return; }

  // Cash flow line chart (dashboard) with soft area fill
  if (document.getElementById("cashflowChart")) {
    if (!d.months.length) empty("cashflowChart", "Add transactions to see your cash flow.");
    else { const el = document.getElementById("cashflowChart"), ctx = el.getContext("2d");
      new Chart(el, { type: "line", data: { labels: d.months.map(monthName), datasets: [
        { label: "Income", data: d.monthly_income, borderColor: GREEN, backgroundColor: areaGradient(ctx, GREEN), fill: true, tension: .4, pointRadius: 4, pointBackgroundColor: "#fff", pointBorderWidth: 2 },
        { label: "Spending", data: d.monthly_expenses, borderColor: GOLD, backgroundColor: areaGradient(ctx, GOLD), fill: true, tension: .4, pointRadius: 4, pointBackgroundColor: "#fff", pointBorderWidth: 2 }] },
        options: { maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
          plugins: { tooltip: tip, legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 8 } } },
          scales: { y: { beginAtZero: true, grid, ticks: { callback: compact } }, x: { grid: { display: false } } } } }); } }

  // Income vs expense bar (analysis)
  if (document.getElementById("incomeExpenseChart")) {
    if (!d.total_income && !d.total_expenses) empty("incomeExpenseChart", "No data yet.");
    else new Chart(document.getElementById("incomeExpenseChart"), { type: "bar",
      data: { labels: ["Income", "Expenses"], datasets: [{ label: "Amount", data: [d.total_income, d.total_expenses], backgroundColor: [GREEN, RED], borderRadius: 12, maxBarThickness: 90 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: tip },
        scales: { y: { beginAtZero: true, grid, ticks: { callback: compact } }, x: { grid: { display: false } } } } }); }

  // Doughnut: spending by category with total in the centre
  if (document.getElementById("categoryChart")) {
    if (!d.categories.length) empty("categoryChart", "No expenses recorded yet.");
    else new Chart(document.getElementById("categoryChart"), { type: "doughnut", plugins: [centerText],
      data: { labels: d.categories.map((c) => c.name), datasets: [{ data: d.categories.map((c) => c.total), backgroundColor: d.categories.map((c) => c.color), borderWidth: 3, borderColor: "#fffefb", hoverOffset: 6 }] },
      options: { maintainAspectRatio: false, cutout: "68%",
        plugins: { centerText: { text: rupee(d.total_expenses) }, legend: { display: false },
          tooltip: { ...tip, callbacks: { label: (c) => ` ${c.label}: ${rupee(c.parsed)}` } } } } }); }

  // Monthly grouped bars (analysis)
  if (document.getElementById("monthlyChart")) {
    if (!d.months.length) empty("monthlyChart", "No monthly data yet.");
    else new Chart(document.getElementById("monthlyChart"), { type: "bar",
      data: { labels: d.months.map(monthName), datasets: [
        { label: "Income", data: d.monthly_income, backgroundColor: GREEN, borderRadius: 8 },
        { label: "Expenses", data: d.monthly_expenses, backgroundColor: GOLD, borderRadius: 8 }] },
      options: { maintainAspectRatio: false, plugins: { tooltip: tip, legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 8 } } },
        scales: { y: { beginAtZero: true, grid, ticks: { callback: compact } }, x: { grid: { display: false } } } } }); }
});
