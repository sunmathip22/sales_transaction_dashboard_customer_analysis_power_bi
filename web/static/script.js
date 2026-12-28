/* Sales Transaction Data Analytics Dashboard — Vanilla JS + Chart.js */

(() => {
  "use strict";

  const PALETTE = {
    navy: "#0A2540",
    deepBlue: "#0F4C81",
    steelBlue: "#1E6FA8",
    teal: "#0D9488",
    cyan: "#06B6D4",
    slate: "#64748B",
    amber: "#D97706",
    coral: "#DC2626",
    grid: "#EEF2F6",
    sequence: [
      "#0A2540",
      "#0F4C81",
      "#0D9488",
      "#2563EB",
      "#06B6D4",
      "#64748B",
      "#D97706",
    ],
  };

  const FILTER_META = {
    year: { apiKey: "years", labelAll: "All Years" },
    month: { apiKey: "months", labelAll: "All Months" },
    gender: { apiKey: "genders", labelAll: "All Genders" },
    segment: { apiKey: "segments", labelAll: "All Segments" },
    channel: { apiKey: "channels", labelAll: "All Channels" },
  };

  const state = {
    activePage: "overview",
    trendMode: "monthly",
    options: { year: [], month: [], gender: [], segment: [], channel: [] },
    selected: { year: [], month: [], gender: [], segment: [], channel: [] },
    charts: {},
  };

  // --- Formatting Helpers ---
  const fmtCurrency = (val) =>
    new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(Number(val || 0));

  const fmtInt = (val) =>
    new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(Number(val || 0));

  const fmtPct = (val) => `${Number(val || 0).toFixed(2)}%`;

  const fmtCompactCurrency = (val) => {
    const n = Number(val || 0);
    if (Math.abs(n) >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
    if (Math.abs(n) >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
    return `$${n.toFixed(0)}`;
  };

  // --- Chart.js Global Defaults ---
  if (window.Chart) {
    Chart.defaults.font.family = '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    Chart.defaults.color = "#334155";
    Chart.defaults.maintainAspectRatio = false;
  }

  function destroyChart(id) {
    if (state.charts[id]) {
      state.charts[id].destroy();
      delete state.charts[id];
    }
  }

  function createChart(canvasId, config) {
    destroyChart(canvasId);
    const el = document.getElementById(canvasId);
    if (!el) return null;
    state.charts[canvasId] = new Chart(el, config);
    return state.charts[canvasId];
  }

  function clearAllCharts() {
    Object.keys(state.charts).forEach(destroyChart);
  }

  // --- Query String Construction ---
  function buildQueryString() {
    const params = new URLSearchParams();
    for (const key of Object.keys(FILTER_META)) {
      const allOpts = state.options[key];
      const selOpts = state.selected[key];
      if (allOpts.length > 0 && selOpts.length === 0) {
        // Explicit empty selection -> return zero rows
        params.append(key, "__NONE__");
      } else if (selOpts.length > 0 && selOpts.length < allOpts.length) {
        params.set(key, selOpts.join(","));
      }
    }
    const qs = params.toString();
    return qs ? `?${qs}` : "";
  }

  async function apiGet(endpoint) {
    const qs = buildQueryString();
    const res = await fetch(`${endpoint}${qs}`);
    const payload = await res.json();
    if (!res.ok) {
      throw new Error(payload.error || `Request failed (${res.status}): ${endpoint}`);
    }
    return payload;
  }

  // --- Error & Empty State Banners ---
  function showError(msg) {
    const el = document.getElementById("errorBanner");
    el.textContent = msg;
    el.hidden = false;
  }

  function clearError() {
    const el = document.getElementById("errorBanner");
    el.hidden = true;
    el.textContent = "";
  }

  function setEmptyState(isEmpty) {
    document.getElementById("emptyStateBanner").hidden = !isEmpty;
    document.getElementById("downloadCsvBtn").disabled = isEmpty;
  }

  // --- Custom Multi-Select Slicers ---
  function updateSlicerLabel(key) {
    const container = document.querySelector(`.slicer[data-filter="${key}"]`);
    if (!container) return;
    const textEl = container.querySelector(".slicer-text");
    const sel = state.selected[key];
    const all = state.options[key];
    if (sel.length === 0) {
      textEl.textContent = "None selected";
    } else if (sel.length === all.length) {
      textEl.textContent = FILTER_META[key].labelAll;
    } else if (sel.length === 1) {
      textEl.textContent = String(sel[0]);
    } else {
      textEl.textContent = `${sel.length} selected`;
    }
  }

  function renderSlicer(key) {
    const container = document.querySelector(`.slicer[data-filter="${key}"]`);
    if (!container) return;
    const dropdown = container.querySelector(".slicer-dropdown");
    dropdown.innerHTML = "";

    const actions = document.createElement("div");
    actions.className = "slicer-actions";

    const selectAllBtn = document.createElement("button");
    selectAllBtn.type = "button";
    selectAllBtn.className = "slicer-action-link";
    selectAllBtn.textContent = "Select All";
    selectAllBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      state.selected[key] = [...state.options[key]];
      syncCheckboxes(key);
      updateSlicerLabel(key);
      refreshDashboard();
    });

    const clearBtn = document.createElement("button");
    clearBtn.type = "button";
    clearBtn.className = "slicer-action-link";
    clearBtn.textContent = "Clear";
    clearBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      state.selected[key] = [];
      syncCheckboxes(key);
      updateSlicerLabel(key);
      refreshDashboard();
    });

    actions.append(selectAllBtn, clearBtn);
    dropdown.appendChild(actions);

    state.options[key].forEach((val) => {
      const label = document.createElement("label");
      label.className = "slicer-option";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = String(val);
      cb.checked = state.selected[key].includes(val);
      cb.addEventListener("change", () => {
        if (cb.checked) {
          if (!state.selected[key].includes(val)) state.selected[key].push(val);
        } else {
          state.selected[key] = state.selected[key].filter((v) => v !== val);
        }
        updateSlicerLabel(key);
        refreshDashboard();
      });
      const span = document.createElement("span");
      span.textContent = String(val);
      label.append(cb, span);
      dropdown.appendChild(label);
    });

    updateSlicerLabel(key);
  }

  function syncCheckboxes(key) {
    const container = document.querySelector(`.slicer[data-filter="${key}"]`);
    if (!container) return;
    container.querySelectorAll('input[type="checkbox"]').forEach((cb) => {
      const matchVal = key === "year" ? Number(cb.value) : cb.value;
      cb.checked = state.selected[key].includes(matchVal);
    });
  }

  function initSlicerToggles() {
    document.querySelectorAll(".slicer").forEach((slicer) => {
      const btn = slicer.querySelector(".slicer-btn");
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const isOpen = slicer.classList.contains("open");
        document.querySelectorAll(".slicer.open").forEach((el) => {
          el.classList.remove("open");
          el.querySelector(".slicer-btn").setAttribute("aria-expanded", "false");
        });
        if (!isOpen) {
          slicer.classList.add("open");
          btn.setAttribute("aria-expanded", "true");
        }
      });
    });

    document.addEventListener("click", (e) => {
      if (!e.target.closest(".slicer")) {
        document.querySelectorAll(".slicer.open").forEach((el) => {
          el.classList.remove("open");
          el.querySelector(".slicer-btn").setAttribute("aria-expanded", "false");
        });
      }
    });
  }

  // --- Navigation ---
  function initNavigation() {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.page;
        if (target === state.activePage) return;
        state.activePage = target;
        document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
        document.getElementById(`page-${target}`).classList.add("active");
        refreshDashboard();
      });
    });

    document.querySelectorAll(".toggle-btn[data-trend]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.trendMode = btn.dataset.trend;
        document.querySelectorAll(".toggle-btn[data-trend]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        refreshDashboard();
      });
    });

    document.getElementById("resetFiltersBtn").addEventListener("click", () => {
      for (const key of Object.keys(FILTER_META)) {
        state.selected[key] = [...state.options[key]];
        syncCheckboxes(key);
        updateSlicerLabel(key);
      }
      refreshDashboard();
    });

    document.getElementById("downloadCsvBtn").addEventListener("click", () => {
      const qs = buildQueryString();
      window.location.href = `/api/download${qs}`;
    });
  }

  // --- Chart Builder Helpers ---
  function horizontalBarConfig(labels, values, labelTitle, color, extraTooltipFn) {
    return {
      type: "bar",
      data: {
        labels,
        datasets: [{
          label: labelTitle,
          data: values,
          backgroundColor: Array.isArray(color) ? color : labels.map(() => color),
          borderRadius: 5,
          barPercentage: 0.72,
        }],
      },
      options: {
        indexAxis: "y",
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const base = `${labelTitle}: ${fmtCurrency(ctx.raw)}`;
                return extraTooltipFn ? extraTooltipFn(ctx, base) : base;
              },
            },
          },
        },
        scales: {
          x: {
            beginAtZero: true,
            grid: { color: PALETTE.grid },
            ticks: { callback: (v) => fmtCompactCurrency(v) },
          },
          y: {
            grid: { display: false },
          },
        },
      },
    };
  }

  // --- Page Renderers ---
  async function loadOverview() {
    const [kpiRes, trendRes, chRes, segRes] = await Promise.all([
      apiGet("/api/kpis"),
      apiGet("/api/trend"),
      apiGet("/api/channel"),
      apiGet("/api/segment"),
    ]);

    updateRecordBadge(kpiRes.filtered_rows, kpiRes.total_rows);
    if (kpiRes.empty) {
      setEmptyState(true);
      clearAllCharts();
      return;
    }
    setEmptyState(false);

    const k = kpiRes.kpis;
    document.getElementById("kpiTotalSales").textContent = fmtCurrency(k.Total_Sales);
    document.getElementById("kpiProfitMargin").textContent = `Profit Margin: ${fmtPct(k.Profit_Margin_Pct)}`;
    document.getElementById("kpiTotalOrders").textContent = fmtInt(k.Total_Orders);
    document.getElementById("kpiTransactions").textContent = `${fmtInt(k.Total_Transactions)} line items`;
    document.getElementById("kpiTotalCustomers").textContent = fmtInt(k.Total_Customers);
    document.getElementById("kpiAov").textContent = fmtCurrency(k.Average_Order_Value);
    document.getElementById("kpiNetSales").textContent = `Net Sales: ${fmtCurrency(k.Net_Sales)}`;

    const topCh = kpiRes.top_channel;
    const topSeg = kpiRes.top_segment;
    document.getElementById("overviewTopChannel").textContent = topCh ? topCh.Sales_Channel : "—";
    document.getElementById("overviewTopChannelDetail").textContent = topCh
      ? `${fmtCurrency(topCh.Total_Sales)} (${fmtPct(topCh.Share_Pct)} share, ${fmtInt(topCh.Total_Orders)} orders)`
      : "—";

    document.getElementById("overviewTopSegment").textContent = topSeg ? topSeg.Customer_Segment : "—";
    document.getElementById("overviewTopSegmentDetail").textContent = topSeg
      ? `${fmtCurrency(topSeg.Total_Sales)} (${fmtPct(topSeg.Share_Pct)} share, ${fmtCurrency(topSeg.Total_Profit)} profit)`
      : "—";

    document.getElementById("overviewAnswersText").innerHTML =
      `<strong>Answers to Client Questions:</strong> ` +
      `<strong>Q1 Total Sales:</strong> ${fmtCurrency(k.Total_Sales)} &nbsp;|&nbsp; ` +
      `<strong>Q2 Total Orders:</strong> ${fmtInt(k.Total_Orders)} &nbsp;|&nbsp; ` +
      `<strong>Q3 Top Channel:</strong> ${topCh ? topCh.Sales_Channel : "—"} (${topCh ? fmtCurrency(topCh.Total_Sales) : "—"}) &nbsp;|&nbsp; ` +
      `<strong>Q4 Best Segment:</strong> ${topSeg ? topSeg.Customer_Segment : "—"} (${topSeg ? fmtCurrency(topSeg.Total_Sales) : "—"}).`;

    // Trend chart (Monthly vs Yearly)
    if (state.trendMode === "yearly") {
      const yr = trendRes.yearly;
      createChart("chartOverviewTrend", {
        type: "bar",
        data: {
          labels: yr.map((r) => String(r.Year)),
          datasets: [{
            label: "Total Sales",
            data: yr.map((r) => r.Total_Sales),
            backgroundColor: PALETTE.deepBlue,
            borderRadius: 6,
            maxBarThickness: 72,
          }],
        },
        options: {
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const row = yr[ctx.dataIndex];
                  const yoy = row.YoY_Growth_Pct !== null ? ` (${row.YoY_Growth_Pct >= 0 ? "+" : ""}${row.YoY_Growth_Pct.toFixed(2)}% YoY)` : "";
                  return `Sales: ${fmtCurrency(row.Total_Sales)}${yoy}`;
                },
                afterLabel: (ctx) => {
                  const row = yr[ctx.dataIndex];
                  return `Orders: ${fmtInt(row.Total_Orders)} | Profit: ${fmtCurrency(row.Total_Profit)}`;
                },
              },
            },
          },
          scales: {
            x: { grid: { display: false } },
            y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: fmtCompactCurrency } },
          },
        },
      });
    } else {
      const mo = trendRes.monthly;
      createChart("chartOverviewTrend", {
        type: "line",
        data: {
          labels: mo.map((r) => r.Year_Month),
          datasets: [{
            label: "Monthly Sales",
            data: mo.map((r) => r.Total_Sales),
            borderColor: PALETTE.deepBlue,
            backgroundColor: "rgba(15, 76, 129, 0.10)",
            fill: true,
            tension: 0.25,
            pointRadius: 3,
            pointHoverRadius: 5,
            borderWidth: 2.2,
          }],
        },
        options: {
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const row = mo[ctx.dataIndex];
                  const mom = row.MoM_Growth_Pct !== null ? ` (${row.MoM_Growth_Pct >= 0 ? "+" : ""}${row.MoM_Growth_Pct.toFixed(2)}% MoM)` : "";
                  return `Sales: ${fmtCurrency(row.Total_Sales)}${mom}`;
                },
                afterLabel: (ctx) => {
                  const row = mo[ctx.dataIndex];
                  return `Orders: ${fmtInt(row.Total_Orders)} | Profit: ${fmtCurrency(row.Total_Profit)}`;
                },
              },
            },
          },
          scales: {
            x: { grid: { display: false }, ticks: { maxRotation: 45, autoSkip: true, maxTicksLimit: 16 } },
            y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: fmtCompactCurrency } },
          },
        },
      });
    }

    // Channel bar
    const chRows = chRes.data;
    createChart(
      "chartOverviewChannel",
      horizontalBarConfig(
        chRows.map((r) => r.Sales_Channel),
        chRows.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.steelBlue,
        (ctx, base) => {
          const r = chRows[ctx.dataIndex];
          return `${base} (${fmtPct(r.Share_Pct)} | ${fmtInt(r.Total_Orders)} orders)`;
        }
      )
    );

    // Segment bar
    const segRows = segRes.data;
    createChart(
      "chartOverviewSegment",
      horizontalBarConfig(
        segRows.map((r) => r.Customer_Segment),
        segRows.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.teal,
        (ctx, base) => {
          const r = segRows[ctx.dataIndex];
          return `${base} (${fmtPct(r.Share_Pct)} | Margin ${fmtPct(r.Profit_Margin_Pct)})`;
        }
      )
    );
  }

  async function loadChannelPage() {
    const [kpiRes, chRes] = await Promise.all([apiGet("/api/kpis"), apiGet("/api/channel")]);
    updateRecordBadge(kpiRes.filtered_rows, kpiRes.total_rows);
    if (chRes.empty) {
      setEmptyState(true);
      clearAllCharts();
      return;
    }
    setEmptyState(false);

    const rows = chRes.data;
    const top = rows[0];
    document.getElementById("chTopName").textContent = top.Sales_Channel;
    document.getElementById("chTopRank").textContent = `Rank #1 of ${rows.length}`;
    document.getElementById("chTopSales").textContent = fmtCurrency(top.Total_Sales);
    document.getElementById("chTopShare").textContent = `${fmtPct(top.Share_Pct)} of selected sales`;
    document.getElementById("chTopOrders").textContent = fmtInt(top.Total_Orders);
    document.getElementById("chTopAov").textContent = `AOV: ${fmtCurrency(top.AOV)}`;
    document.getElementById("chTopProfit").textContent = fmtCurrency(top.Total_Profit);
    document.getElementById("chTopMargin").textContent = `Margin: ${fmtPct(top.Profit_Margin_Pct)}`;

    document.getElementById("channelAnswerBox").innerHTML =
      `<strong>Client Q3 Answer:</strong> <strong>${top.Sales_Channel}</strong> generates the most sales at ` +
      `<strong>${fmtCurrency(top.Total_Sales)}</strong> (<strong>${fmtPct(top.Share_Pct)}</strong> share, ` +
      `${fmtInt(top.Total_Orders)} orders, AOV ${fmtCurrency(top.AOV)}).`;

    createChart(
      "chartChannelComp",
      horizontalBarConfig(
        rows.map((r) => r.Sales_Channel),
        rows.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.sequence.slice(0, rows.length),
        (ctx, base) => {
          const r = rows[ctx.dataIndex];
          return `${base} (${fmtPct(r.Share_Pct)} | AOV ${fmtCurrency(r.AOV)})`;
        }
      )
    );

    // Channel by Year line chart
    const years = [...new Set(chRes.by_year.map((r) => r.Year))].sort((a, b) => a - b);
    const channels = rows.map((r) => r.Sales_Channel);
    const yearDatasets = channels.map((ch, idx) => ({
      label: ch,
      data: years.map((yr) => {
        const match = chRes.by_year.find((r) => r.Year === yr && r.Sales_Channel === ch);
        return match ? match.Total_Sales : 0;
      }),
      borderColor: PALETTE.sequence[idx % PALETTE.sequence.length],
      backgroundColor: PALETTE.sequence[idx % PALETTE.sequence.length],
      tension: 0.25,
      pointRadius: 4,
      borderWidth: 2.2,
    }));

    createChart("chartChannelYear", {
      type: "line",
      data: { labels: years.map(String), datasets: yearDatasets },
      options: {
        plugins: {
          legend: { position: "top" },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label}: ${fmtCurrency(ctx.raw)}`,
            },
          },
        },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: fmtCompactCurrency } },
        },
      },
    });

    // Channel x Segment stacked bar
    const segments = [...new Set(chRes.by_segment.map((r) => r.Customer_Segment))];
    const segDatasets = segments.map((seg, idx) => ({
      label: seg,
      data: channels.map((ch) => {
        const match = chRes.by_segment.find((r) => r.Sales_Channel === ch && r.Customer_Segment === seg);
        return match ? match.Total_Sales : 0;
      }),
      backgroundColor: PALETTE.sequence[idx % PALETTE.sequence.length],
    }));

    createChart("chartChannelSegment", {
      type: "bar",
      data: { labels: channels, datasets: segDatasets },
      options: {
        plugins: {
          legend: { position: "top" },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label}: ${fmtCurrency(ctx.raw)}`,
            },
          },
        },
        scales: {
          x: { stacked: true, grid: { display: false } },
          y: { stacked: true, beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: fmtCompactCurrency } },
        },
      },
    });
  }

  async function loadSegmentPage() {
    const [kpiRes, segRes, genRes] = await Promise.all([
      apiGet("/api/kpis"),
      apiGet("/api/segment"),
      apiGet("/api/gender"),
    ]);
    updateRecordBadge(kpiRes.filtered_rows, kpiRes.total_rows);
    if (segRes.empty) {
      setEmptyState(true);
      clearAllCharts();
      return;
    }
    setEmptyState(false);

    const rows = segRes.data;
    const top = rows[0];
    document.getElementById("segTopName").textContent = top.Customer_Segment;
    document.getElementById("segTopRank").textContent = `Rank #1 of ${rows.length}`;
    document.getElementById("segTopSales").textContent = fmtCurrency(top.Total_Sales);
    document.getElementById("segTopShare").textContent = `${fmtPct(top.Share_Pct)} share`;
    document.getElementById("segTopCustomers").textContent = fmtInt(top.Total_Customers);
    document.getElementById("segTopOrders").textContent = `${fmtInt(top.Total_Orders)} orders`;
    document.getElementById("segTopProfit").textContent = fmtCurrency(top.Total_Profit);
    document.getElementById("segTopMarginAov").textContent = `Margin: ${fmtPct(top.Profit_Margin_Pct)} | AOV: ${fmtCurrency(top.AOV)}`;

    document.getElementById("segmentAnswerBox").innerHTML =
      `<strong>Client Q4 Answer:</strong> <strong>${top.Customer_Segment}</strong> is the best-performing segment with ` +
      `<strong>${fmtCurrency(top.Total_Sales)}</strong> (<strong>${fmtPct(top.Share_Pct)}</strong> share), ` +
      `<strong>${fmtInt(top.Total_Orders)}</strong> orders, and <strong>${fmtCurrency(top.Total_Profit)}</strong> profit.`;

    createChart(
      "chartSegmentSales",
      horizontalBarConfig(
        rows.map((r) => r.Customer_Segment),
        rows.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.deepBlue,
        (ctx, base) => {
          const r = rows[ctx.dataIndex];
          return `${base} (${fmtPct(r.Share_Pct)} | Profit ${fmtCurrency(r.Total_Profit)})`;
        }
      )
    );

    const custSorted = [...rows].sort((a, b) => b.Total_Customers - a.Total_Customers);
    createChart("chartSegmentCustomers", {
      type: "bar",
      data: {
        labels: custSorted.map((r) => r.Customer_Segment),
        datasets: [{
          label: "Distinct Customers",
          data: custSorted.map((r) => r.Total_Customers),
          backgroundColor: PALETTE.teal,
          borderRadius: 5,
        }],
      },
      options: {
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => `Customers: ${fmtInt(ctx.raw)}`,
            },
          },
        },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: PALETTE.grid } },
        },
      },
    });

    // Gender donut
    const gRows = genRes.data;
    createChart("chartGenderSplit", {
      type: "doughnut",
      data: {
        labels: gRows.map((r) => r.Customer_Gender),
        datasets: [{
          data: gRows.map((r) => r.Total_Sales),
          backgroundColor: PALETTE.sequence.slice(0, gRows.length),
          borderWidth: 2,
          borderColor: "#FFFFFF",
        }],
      },
      options: {
        cutout: "58%",
        plugins: {
          legend: { position: "bottom" },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const r = gRows[ctx.dataIndex];
                return `${r.Customer_Gender}: ${fmtCurrency(r.Total_Sales)} (${fmtPct(r.Share_Pct)})`;
              },
            },
          },
        },
      },
    });

    // Age groups
    const ageRows = segRes.age_groups;
    createChart("chartAgeGroup", {
      type: "bar",
      data: {
        labels: ageRows.map((r) => r.Age_Group),
        datasets: [{
          label: "Total Sales",
          data: ageRows.map((r) => r.Total_Sales),
          backgroundColor: PALETTE.steelBlue,
          borderRadius: 5,
        }],
      },
      options: {
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const r = ageRows[ctx.dataIndex];
                return `Sales: ${fmtCurrency(r.Total_Sales)} | AOV: ${fmtCurrency(r.AOV)}`;
              },
            },
          },
        },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: fmtCompactCurrency } },
        },
      },
    });

    // AOV by segment
    const aovSorted = [...rows].sort((a, b) => b.AOV - a.AOV);
    createChart(
      "chartSegmentAov",
      horizontalBarConfig(
        aovSorted.map((r) => r.Customer_Segment),
        aovSorted.map((r) => r.AOV),
        "AOV",
        PALETTE.navy
      )
    );
  }

  async function loadProductRegionPage() {
    const [kpiRes, catRes, prodRes, regRes] = await Promise.all([
      apiGet("/api/kpis"),
      apiGet("/api/category"),
      apiGet("/api/products"),
      apiGet("/api/region"),
    ]);
    updateRecordBadge(kpiRes.filtered_rows, kpiRes.total_rows);
    if (catRes.empty) {
      setEmptyState(true);
      clearAllCharts();
      document.querySelector("#storeTable tbody").innerHTML = "";
      return;
    }
    setEmptyState(false);

    const cats = catRes.data;
    createChart(
      "chartCategorySales",
      horizontalBarConfig(
        cats.map((r) => r.Product_Category),
        cats.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.deepBlue,
        (ctx, base) => {
          const r = cats[ctx.dataIndex];
          return `${base} (Margin ${fmtPct(r.Profit_Margin_Pct)} | Profit ${fmtCurrency(r.Total_Profit)})`;
        }
      )
    );

    const prods = prodRes.data;
    createChart(
      "chartTopProducts",
      horizontalBarConfig(
        prods.map((r) => r.Product_Name),
        prods.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.steelBlue,
        (ctx, base) => {
          const r = prods[ctx.dataIndex];
          return `${base} (${r.Product_Category} | Units: ${fmtInt(r.Units_Sold)})`;
        }
      )
    );

    const countries = regRes.countries;
    createChart(
      "chartCountrySales",
      horizontalBarConfig(
        countries.map((r) => r.Country),
        countries.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.teal,
        (ctx, base) => {
          const r = countries[ctx.dataIndex];
          return `${base} (${fmtPct(r.Share_Pct)} | ${fmtInt(r.Total_Orders)} orders)`;
        }
      )
    );

    const regions = regRes.regions;
    createChart(
      "chartRegionSales",
      horizontalBarConfig(
        regions.map((r) => `${r.Region} (${r.Country})`),
        regions.map((r) => r.Total_Sales),
        "Sales",
        PALETTE.navy,
        (ctx, base) => {
          const r = regions[ctx.dataIndex];
          return `${base} (Margin ${fmtPct(r.Profit_Margin_Pct)})`;
        }
      )
    );

    // Store leaderboard table
    const tbody = document.querySelector("#storeTable tbody");
    tbody.innerHTML = regRes.stores
      .map(
        (s) => `
        <tr>
          <td>${s.Rank}</td>
          <td><strong>${s.Store_Name}</strong></td>
          <td>${s.Country}</td>
          <td>${s.Region}</td>
          <td>${s.City}</td>
          <td class="num">${fmtInt(s.Total_Orders)}</td>
          <td class="num">${fmtCurrency(s.Total_Sales)}</td>
          <td class="num">${fmtPct(s.Share_Pct)}</td>
          <td class="num">${fmtCurrency(s.Total_Profit)}</td>
          <td class="num">${fmtPct(s.Profit_Margin_Pct)}</td>
          <td class="num">${fmtPct(s.Return_Rate_Pct)}</td>
        </tr>`
      )
      .join("");
  }

  async function loadOperationsPage() {
    const [kpiRes, statusRes, retRes, delRes, payRes] = await Promise.all([
      apiGet("/api/kpis"),
      apiGet("/api/status"),
      apiGet("/api/returns"),
      apiGet("/api/delivery"),
      apiGet("/api/payment"),
    ]);
    updateRecordBadge(kpiRes.filtered_rows, kpiRes.total_rows);
    if (kpiRes.empty) {
      setEmptyState(true);
      clearAllCharts();
      return;
    }
    setEmptyState(false);

    const k = kpiRes.kpis;
    document.getElementById("opsNetSales").textContent = fmtCurrency(k.Net_Sales);
    document.getElementById("opsLostRevenue").textContent = fmtCurrency(statusRes.lost_revenue);
    document.getElementById("opsReturnRate").textContent = fmtPct(k.Return_Rate_Pct);
    document.getElementById("opsReturnedCount").textContent = `${fmtInt(k.Returned_Transactions)} returned items`;
    document.getElementById("opsAvgDelivery").textContent = `${Number(kpiRes.avg_delivery_days).toFixed(2)} d`;

    const stRows = statusRes.data;
    createChart(
      "chartOrderStatus",
      horizontalBarConfig(
        stRows.map((r) => r.Order_Status),
        stRows.map((r) => r.Total_Sales),
        "Sales",
        stRows.map((r) => (r.Is_Lost_Revenue ? PALETTE.coral : PALETTE.deepBlue)),
        (ctx, base) => {
          const r = stRows[ctx.dataIndex];
          return `${base} (${fmtPct(r.Sales_Share_Pct)} | ${fmtInt(r.Transactions)} txns)`;
        }
      )
    );

    const retRows = retRes.data;
    if (retRows.length > 0) {
      createChart("chartReturnReasons", {
        type: "bar",
        data: {
          labels: retRows.map((r) => r.Return_Reason),
          datasets: [{
            label: "Returned Transactions",
            data: retRows.map((r) => r.Returned_Transactions),
            backgroundColor: PALETTE.amber,
            borderRadius: 5,
          }],
        },
        options: {
          indexAxis: "y",
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const r = retRows[ctx.dataIndex];
                  return `${fmtInt(r.Returned_Transactions)} returns (${fmtPct(r.Share_of_Returns_Pct)} | ${fmtCurrency(r.Returned_Sales)})`;
                },
              },
            },
          },
          scales: {
            x: { beginAtZero: true, grid: { color: PALETTE.grid } },
            y: { grid: { display: false } },
          },
        },
      });
    } else {
      destroyChart("chartReturnReasons");
    }

    const delRows = delRes.data;
    createChart("chartDeliveryDays", {
      type: "bar",
      data: {
        labels: delRows.map((r) => r.Shipping_Method),
        datasets: [{
          label: "Avg Delivery Days",
          data: delRows.map((r) => r.Avg_Delivery_Days),
          backgroundColor: PALETTE.teal,
          borderRadius: 5,
        }],
      },
      options: {
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const r = delRows[ctx.dataIndex];
                return `Avg: ${Number(r.Avg_Delivery_Days).toFixed(2)} days (Median: ${r.Median_Delivery_Days} | Return Rate: ${fmtPct(r.Return_Rate_Pct)})`;
              },
            },
          },
        },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: (v) => `${v}d` } },
        },
      },
    });

    const payRows = payRes.data;
    createChart("chartPaymentMethod", {
      type: "doughnut",
      data: {
        labels: payRows.map((r) => r.Payment_Method),
        datasets: [{
          data: payRows.map((r) => r.Total_Sales),
          backgroundColor: PALETTE.sequence.slice(0, payRows.length),
          borderWidth: 2,
          borderColor: "#FFFFFF",
        }],
      },
      options: {
        cutout: "55%",
        plugins: {
          legend: { position: "bottom" },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const r = payRows[ctx.dataIndex];
                return `${r.Payment_Method}: ${fmtCurrency(r.Total_Sales)} (${fmtPct(r.Share_Pct)})`;
              },
            },
          },
        },
      },
    });
  }

  function updateRecordBadge(filtered, total) {
    document.getElementById("recordCountBadge").textContent =
      `Showing ${fmtInt(filtered)} of ${fmtInt(total)} transactions`;
  }

  async function refreshDashboard() {
    clearError();
    try {
      switch (state.activePage) {
        case "overview":
          await loadOverview();
          break;
        case "channel":
          await loadChannelPage();
          break;
        case "segment":
          await loadSegmentPage();
          break;
        case "product-region":
          await loadProductRegionPage();
          break;
        case "operations":
          await loadOperationsPage();
          break;
      }
    } catch (err) {
      console.error("Dashboard refresh error:", err);
      showError(err.message || "Failed to load dashboard data from the backend API.");
    }
  }

  // --- Boot ---
  async function init() {
    initSlicerToggles();
    initNavigation();
    try {
      const filters = await apiGet("/api/filters");
      for (const key of Object.keys(FILTER_META)) {
        const apiKey = FILTER_META[key].apiKey;
        state.options[key] = filters[apiKey] || [];
        state.selected[key] = [...state.options[key]];
        renderSlicer(key);
      }
      await refreshDashboard();
    } catch (err) {
      console.error("Initialization error:", err);
      showError(`Could not initialize dashboard filters: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
