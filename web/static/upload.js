/* "Upload Your Data" Mode — Isolated Frontend Controller (Vanilla JS + Chart.js) */

(() => {
  "use strict";

  const PALETTE = {
    navy: "#0A2540",
    deepBlue: "#0F4C81",
    steelBlue: "#1E6FA8",
    teal: "#0D9488",
    cyan: "#06B6D4",
    grid: "#EEF2F6",
    sequence: ["#0A2540", "#0F4C81", "#0D9488", "#2563EB", "#06B6D4", "#64748B", "#D97706", "#DC2626"],
  };

  const ROLE_LABELS = {
    date: "Date Column",
    amount: "Sales / Revenue Amount",
    quantity: "Quantity",
    profit: "Profit",
    cost: "Cost",
    order_id: "Order ID",
    customer_id: "Customer ID",
    product: "Product Name / ID",
  };

  const uState = {
    activePage: "setup",
    hasData: false,
    filename: "",
    columns: [],
    dtypes: {},
    mapping: {},
    filterOptions: { has_date: false, years: [], months: [], categories: {} },
    selected: { year: [], month: [], categories: {} },
    charts: {},
    lastDashboard: null,
  };

  const fmtCurrency = (v) =>
    new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(Number(v || 0));

  const fmtInt = (v) =>
    new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(Number(v || 0));

  const fmtCompact = (v, isCurrency) => {
    const n = Number(v || 0);
    const prefix = isCurrency ? "$" : "";
    if (Math.abs(n) >= 1_000_000) return `${prefix}${(n / 1_000_000).toFixed(1)}M`;
    if (Math.abs(n) >= 1_000) return `${prefix}${(n / 1_000).toFixed(0)}K`;
    return `${prefix}${n.toFixed(0)}`;
  };

  const fmtVal = (v, isCurrency) => (isCurrency ? fmtCurrency(v) : fmtInt(v));

  function showUploadError(msg) {
    const el = document.getElementById("uploadErrorBanner");
    el.textContent = msg;
    el.hidden = false;
  }

  function clearUploadError() {
    const el = document.getElementById("uploadErrorBanner");
    el.hidden = true;
    el.textContent = "";
  }

  function destroyUChart(id) {
    if (uState.charts[id]) {
      uState.charts[id].destroy();
      delete uState.charts[id];
    }
  }

  function createUChart(canvasId, config) {
    destroyUChart(canvasId);
    const el = document.getElementById(canvasId);
    if (!el) return null;
    uState.charts[canvasId] = new Chart(el, config);
    return uState.charts[canvasId];
  }

  function clearAllUCharts() {
    Object.keys(uState.charts).forEach(destroyUChart);
  }

  // --- Mode Switch (Client Dataset | Upload Your Data) ---
  function setMode(mode) {
    const clientShell = document.getElementById("clientShell");
    const uploadShell = document.getElementById("uploadShell");
    const btnClient = document.getElementById("modeClientBtn");
    const btnUpload = document.getElementById("modeUploadBtn");
    const hint = document.getElementById("modeHint");

    if (mode === "upload") {
      clientShell.hidden = true;
      uploadShell.hidden = false;
      btnClient.classList.remove("active");
      btnUpload.classList.add("active");
      hint.textContent = uState.hasData
        ? `Custom Dataset: ${uState.filename}`
        : "Upload any CSV or Excel sales file";
    } else {
      uploadShell.hidden = true;
      clientShell.hidden = false;
      btnUpload.classList.remove("active");
      btnClient.classList.add("active");
      hint.textContent = "Default: 2022–2025 Client Sales Transactions";
    }
  }

  function setUploadPage(page) {
    uState.activePage = page;
    document.querySelectorAll(".upload-nav-item").forEach((b) => {
      b.classList.toggle("active", b.dataset.upage === page);
    });
    document.querySelectorAll(".upage").forEach((sec) => {
      sec.classList.toggle("active", sec.id === `upage-${page}`);
    });
    if (uState.hasData && page !== "setup") {
      refreshUploadDashboard();
    }
  }

  function enableUploadPages(enabled) {
    document.querySelectorAll(".upload-nav-item").forEach((btn) => {
      if (btn.dataset.upage !== "setup") btn.disabled = !enabled;
    });
    document.getElementById("uploadDownloadCsvBtn").disabled = !enabled;
    document.getElementById("uploadDownloadMdBtn").disabled = !enabled;
    document.getElementById("uploadFilterBar").hidden = !enabled;
  }

  // --- File Upload Handling ---
  async function handleFileUpload(file, sheetName = null) {
    clearUploadError();
    const statusEl = document.getElementById("uploadProgressText");
    statusEl.textContent = "Uploading, cleaning, and detecting column roles...";

    const formData = new FormData();
    if (file) formData.append("file", file);
    if (sheetName) formData.append("sheet", sheetName);

    try {
      const res = await fetch("/api/upload", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || "Failed to process uploaded file.");
      }

      uState.hasData = true;
      uState.filename = data.filename;
      uState.columns = data.columns;
      uState.dtypes = data.dtypes;
      uState.mapping = data.mapping;
      uState.filterOptions = data.filters;
      resetFilterSelections();

      statusEl.textContent = `Loaded '${data.filename}' (${fmtInt(data.cleaning_summary.rows_after)} cleaned rows, ${data.cleaning_summary.cols_after} columns).`;
      document.getElementById("modeHint").textContent = `Custom Dataset: ${data.filename}`;
      document.getElementById("uploadRecordBadge").textContent = `${data.filename}`;

      // Excel sheet selector
      const sheetCard = document.getElementById("excelSheetCard");
      const sheets = (data.load_meta && data.load_meta.sheets) || [];
      if (sheets.length > 1) {
        const sel = document.getElementById("excelSheetSelect");
        sel.innerHTML = sheets
          .map((s) => `<option value="${s}" ${s === data.load_meta.selected_sheet ? "selected" : ""}>${s}</option>`)
          .join("");
        sheetCard.hidden = false;
      } else {
        sheetCard.hidden = true;
      }

      renderPreviewTable(data.columns, data.dtypes, data.preview, data.cleaning_summary);
      renderMappingPanel(data.columns, data.dtypes, data.mapping);
      renderDynamicFilterBar();
      enableUploadPages(true);
    } catch (err) {
      statusEl.textContent = "";
      showUploadError(err.message);
    }
  }

  function renderPreviewTable(columns, dtypes, rows, summary) {
    document.getElementById("uploadPreviewCard").hidden = false;
    document.getElementById("uploadPreviewMeta").textContent =
      `${fmtInt(summary.rows_after)} rows × ${summary.cols_after} cols (duplicates removed: ${summary.duplicates_removed})`;

    const thead = document.querySelector("#uploadPreviewTable thead");
    const tbody = document.querySelector("#uploadPreviewTable tbody");

    thead.innerHTML = `<tr>${columns
      .map((c) => {
        const dt = dtypes[c] || "text";
        return `<th>${escapeHtml(c)}<span class="dtype-pill ${dt}">${dt}</span></th>`;
      })
      .join("")}</tr>`;

    tbody.innerHTML = rows
      .map(
        (r) =>
          `<tr>${columns
            .map((c) => `<td>${escapeHtml(r[c] === null || r[c] === undefined ? "" : String(r[c]))}</td>`)
            .join("")}</tr>`
      )
      .join("");
  }

  function renderMappingPanel(columns, dtypes, mapping) {
    document.getElementById("uploadMappingCard").hidden = false;
    const grid = document.getElementById("mappingDropdowns");
    grid.innerHTML = Object.entries(ROLE_LABELS)
      .map(([role, label]) => {
        const opts = ['<option value="">(None / Skip)</option>']
          .concat(
            columns.map(
              (c) =>
                `<option value="${escapeHtml(c)}" ${mapping[role] === c ? "selected" : ""}>${escapeHtml(c)} (${dtypes[c] || "text"})</option>`
            )
          )
          .join("");
        return `
          <div class="mapping-field">
            <label class="mapping-label">${label}</label>
            <select class="form-select mapping-select" data-role="${role}">${opts}</select>
          </div>`;
      })
      .join("");

    const catsWrap = document.getElementById("mappingCategories");
    const activeCats = new Set(mapping.categories || []);
    catsWrap.innerHTML = columns
      .map((c) => {
        const checked = activeCats.has(c) ? "checked" : "";
        return `<label class="cat-chip"><input type="checkbox" class="mapping-cat-cb" value="${escapeHtml(c)}" ${checked} /><span>${escapeHtml(c)}</span></label>`;
      })
      .join("");
  }

  async function applyMappingAndOpenDashboard() {
    clearUploadError();
    const newMapping = {};
    document.querySelectorAll(".mapping-select").forEach((sel) => {
      newMapping[sel.dataset.role] = sel.value || null;
    });
    newMapping.categories = [...document.querySelectorAll(".mapping-cat-cb:checked")].map((cb) => cb.value);

    try {
      const res = await fetch("/api/custom/mapping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mapping: newMapping }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to apply column mapping.");
      uState.mapping = data.mapping;
      uState.filterOptions = data.filters;
      resetFilterSelections();
      renderDynamicFilterBar();
      setUploadPage("overview");
    } catch (err) {
      showUploadError(err.message);
    }
  }

  // --- Dynamic Filters ---
  function resetFilterSelections() {
    const fo = uState.filterOptions;
    uState.selected = {
      year: [...(fo.years || [])],
      month: [...(fo.months || [])],
      categories: {},
    };
    Object.entries(fo.categories || {}).forEach(([col, vals]) => {
      uState.selected.categories[col] = [...vals];
    });
  }

  function renderDynamicFilterBar() {
    const group = document.getElementById("uploadFilterGroup");
    group.innerHTML = "";
    const fo = uState.filterOptions;

    if (fo.has_date) {
      group.appendChild(buildCustomSlicer("Year", "All Years", fo.years, uState.selected.year, (newVals) => {
        uState.selected.year = newVals;
        refreshUploadDashboard();
      }));
      group.appendChild(buildCustomSlicer("Month", "All Months", fo.months, uState.selected.month, (newVals) => {
        uState.selected.month = newVals;
        refreshUploadDashboard();
      }));
    }

    Object.entries(fo.categories || {}).forEach(([col, vals]) => {
      group.appendChild(
        buildCustomSlicer(col, `All ${col}`, vals, uState.selected.categories[col] || [], (newVals) => {
          uState.selected.categories[col] = newVals;
          refreshUploadDashboard();
        })
      );
    });
  }

  function buildCustomSlicer(label, allLabel, allVals, selectedVals, onChange) {
    const wrap = document.createElement("div");
    wrap.className = "slicer";

    const lbl = document.createElement("label");
    lbl.textContent = label;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "slicer-btn";

    const txt = document.createElement("span");
    txt.className = "slicer-text";
    const caret = document.createElement("span");
    caret.className = "slicer-caret";
    caret.textContent = "▾";
    btn.append(txt, caret);

    const dd = document.createElement("div");
    dd.className = "slicer-dropdown";

    const updateText = () => {
      if (selectedVals.length === 0) txt.textContent = "None selected";
      else if (selectedVals.length === allVals.length) txt.textContent = allLabel;
      else if (selectedVals.length === 1) txt.textContent = String(selectedVals[0]);
      else txt.textContent = `${selectedVals.length} selected`;
    };

    const actions = document.createElement("div");
    actions.className = "slicer-actions";
    const selAll = document.createElement("button");
    selAll.type = "button";
    selAll.className = "slicer-action-link";
    selAll.textContent = "Select All";
    selAll.addEventListener("click", (e) => {
      e.stopPropagation();
      selectedVals.length = 0;
      allVals.forEach((v) => selectedVals.push(v));
      dd.querySelectorAll('input[type="checkbox"]').forEach((c) => (c.checked = true));
      updateText();
      onChange([...selectedVals]);
    });
    const clr = document.createElement("button");
    clr.type = "button";
    clr.className = "slicer-action-link";
    clr.textContent = "Clear";
    clr.addEventListener("click", (e) => {
      e.stopPropagation();
      selectedVals.length = 0;
      dd.querySelectorAll('input[type="checkbox"]').forEach((c) => (c.checked = false));
      updateText();
      onChange([]);
    });
    actions.append(selAll, clr);
    dd.appendChild(actions);

    allVals.forEach((val) => {
      const opt = document.createElement("label");
      opt.className = "slicer-option";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = selectedVals.includes(val);
      cb.addEventListener("change", () => {
        if (cb.checked) {
          if (!selectedVals.includes(val)) selectedVals.push(val);
        } else {
          const idx = selectedVals.indexOf(val);
          if (idx !== -1) selectedVals.splice(idx, 1);
        }
        updateText();
        onChange([...selectedVals]);
      });
      const sp = document.createElement("span");
      sp.textContent = String(val);
      opt.append(cb, sp);
      dd.appendChild(opt);
    });

    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const wasOpen = wrap.classList.contains("open");
      document.querySelectorAll("#uploadFilterGroup .slicer.open").forEach((s) => s.classList.remove("open"));
      if (!wasOpen) wrap.classList.add("open");
    });

    updateText();
    wrap.append(lbl, btn, dd);
    return wrap;
  }

  function getActiveFiltersPayload() {
    const fo = uState.filterOptions;
    const payload = { categories: {} };
    if (fo.has_date) {
      payload.year = uState.selected.year.length === fo.years.length ? null : uState.selected.year;
      payload.month = uState.selected.month.length === fo.months.length ? null : uState.selected.month;
    }
    Object.entries(fo.categories || {}).forEach(([col, allVals]) => {
      const sel = uState.selected.categories[col] || [];
      payload.categories[col] = sel.length === allVals.length ? null : sel;
    });
    return payload;
  }

  function buildFilterQueryString() {
    const f = getActiveFiltersPayload();
    const params = new URLSearchParams();
    if (f.year !== undefined && f.year !== null) {
      params.set("year", f.year.length ? f.year.join(",") : "__NONE__");
    }
    if (f.month !== undefined && f.month !== null) {
      params.set("month", f.month.length ? f.month.join(",") : "__NONE__");
    }
    Object.entries(f.categories || {}).forEach(([col, vals]) => {
      if (vals !== null) {
        params.set(`cat:${col}`, vals.length ? vals.join(",") : "__NONE__");
      }
    });
    return params.toString();
  }

  // --- Refresh Dashboard ---
  async function refreshUploadDashboard() {
    if (!uState.hasData) return;
    clearUploadError();
    try {
      const body = JSON.stringify({ filters: getActiveFiltersPayload() });
      const res = await fetch("/api/custom/dashboard", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load dashboard.");
      uState.lastDashboard = data;

      document.getElementById("uploadRecordBadge").textContent =
        `${data.filename}: ${fmtInt(data.filtered_rows)} / ${fmtInt(data.total_rows)} rows`;

      const skippedEl = document.getElementById("uploadSkippedBanner");
      if (data.skipped_analyses && data.skipped_analyses.length > 0) {
        skippedEl.innerHTML = `<strong>Partial Analysis Notes:</strong> ${data.skipped_analyses.map(escapeHtml).join(" • ")}`;
        skippedEl.hidden = false;
      } else {
        skippedEl.hidden = true;
      }

      document.getElementById("uploadEmptyBanner").hidden = !data.empty;
      if (data.empty) {
        clearAllUCharts();
        return;
      }

      if (uState.activePage === "overview") renderUOverview(data);
      else if (uState.activePage === "trends") renderUTrends(data);
      else if (uState.activePage === "breakdowns") renderUBreakdowns(data);
      else if (uState.activePage === "quality") renderUQuality(data.cleaning_summary);
      else if (uState.activePage === "answers") await loadUAnswers();
    } catch (err) {
      showUploadError(err.message);
    }
  }

  function renderUOverview(data) {
    document.getElementById("uOverviewTitle").textContent = `Overview — ${data.filename}`;
    const k = data.kpis;
    const cards = [];
    if (k.total_sales !== null) cards.push({ label: "Total Sales", value: fmtCurrency(k.total_sales), sub: `${fmtInt(k.row_count)} rows` });
    cards.push({ label: "Total Orders", value: fmtInt(k.total_orders), sub: k.orders_source });
    if (k.total_customers !== null) cards.push({ label: "Total Customers", value: fmtInt(k.total_customers), sub: "Distinct buyers" });
    if (k.aov !== null) cards.push({ label: "Average Order Value", value: fmtCurrency(k.aov), sub: "Sales / Orders" });
    if (k.total_profit !== null) {
      cards.push({
        label: "Total Profit",
        value: fmtCurrency(k.total_profit),
        sub: k.profit_margin_pct !== null ? `Margin: ${k.profit_margin_pct.toFixed(2)}%` : "",
      });
    }

    document.getElementById("uKpiGrid").innerHTML = cards
      .map(
        (c) => `
        <div class="kpi-card">
          <div class="kpi-label">${escapeHtml(c.label)}</div>
          <div class="kpi-value">${escapeHtml(c.value)}</div>
          <div class="kpi-sub">${escapeHtml(c.sub)}</div>
        </div>`
      )
      .join("");

    // Overview trend chart
    const mo = data.trends.monthly;
    if (mo.length > 0) {
      createUChart("uChartOverviewTrend", {
        type: "line",
        data: {
          labels: mo.map((r) => r.label),
          datasets: [{
            label: data.metric_label,
            data: mo.map((r) => r.value),
            borderColor: PALETTE.deepBlue,
            backgroundColor: "rgba(15, 76, 129, 0.10)",
            fill: true,
            tension: 0.25,
            borderWidth: 2,
          }],
        },
        options: {
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: (ctx) => `${data.metric_label}: ${fmtVal(ctx.raw, data.is_currency)}` } },
          },
          scales: {
            x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } },
            y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: (v) => fmtCompact(v, data.is_currency) } },
          },
        },
      });
    } else {
      destroyUChart("uChartOverviewTrend");
    }

    // Overview primary category chart
    if (data.breakdowns.length > 0) {
      const bd = data.breakdowns[0];
      document.getElementById("uOverviewCatTitle").textContent = `${bd.metric_label} by ${bd.column}`;
      createUChart("uChartOverviewCat", {
        type: "bar",
        data: {
          labels: bd.items.map((r) => r.label),
          datasets: [{
            label: bd.metric_label,
            data: bd.items.map((r) => r.value),
            backgroundColor: PALETTE.teal,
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
                  const row = bd.items[ctx.dataIndex];
                  return `${fmtVal(row.value, data.is_currency)} (${row.share_pct.toFixed(2)}%)`;
                },
              },
            },
          },
          scales: {
            x: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: (v) => fmtCompact(v, data.is_currency) } },
            y: { grid: { display: false } },
          },
        },
      });
    } else {
      destroyUChart("uChartOverviewCat");
    }
  }

  function renderUTrends(data) {
    const mo = data.trends.monthly;
    const yr = data.trends.yearly;
    if (mo.length > 0) {
      createUChart("uChartMonthlyTrend", {
        type: "line",
        data: {
          labels: mo.map((r) => r.label),
          datasets: [{
            label: `Monthly ${data.metric_label}`,
            data: mo.map((r) => r.value),
            borderColor: PALETTE.deepBlue,
            backgroundColor: "rgba(15, 76, 129, 0.12)",
            fill: true,
            tension: 0.25,
          }],
        },
        options: {
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const r = mo[ctx.dataIndex];
                  const g = r.growth_pct !== null ? ` (${r.growth_pct >= 0 ? "+" : ""}${r.growth_pct.toFixed(2)}% MoM)` : "";
                  return `${fmtVal(r.value, data.is_currency)}${g}`;
                },
              },
            },
          },
          scales: {
            x: { grid: { display: false }, ticks: { maxTicksLimit: 18 } },
            y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: (v) => fmtCompact(v, data.is_currency) } },
          },
        },
      });
    } else {
      destroyUChart("uChartMonthlyTrend");
    }

    if (yr.length > 0) {
      createUChart("uChartYearlyTrend", {
        type: "bar",
        data: {
          labels: yr.map((r) => r.label),
          datasets: [{
            label: `Yearly ${data.metric_label}`,
            data: yr.map((r) => r.value),
            backgroundColor: PALETTE.teal,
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
                  const r = yr[ctx.dataIndex];
                  const g = r.growth_pct !== null ? ` (${r.growth_pct >= 0 ? "+" : ""}${r.growth_pct.toFixed(2)}% YoY)` : "";
                  return `${fmtVal(r.value, data.is_currency)}${g}`;
                },
              },
            },
          },
          scales: {
            x: { grid: { display: false } },
            y: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: (v) => fmtCompact(v, data.is_currency) } },
          },
        },
      });
    } else {
      destroyUChart("uChartYearlyTrend");
    }
  }

  function renderUBreakdowns(data) {
    // Top 10
    const topCard = document.getElementById("uTopItemsCard");
    if (data.top_items && data.top_items.items.length > 0) {
      topCard.hidden = false;
      document.getElementById("uTopItemsTitle").textContent = data.top_items.title;
      const items = data.top_items.items;
      createUChart("uChartTopItems", {
        type: "bar",
        data: {
          labels: items.map((r) => r.label),
          datasets: [{
            label: data.top_items.metric_label,
            data: items.map((r) => r.value),
            backgroundColor: PALETTE.steelBlue,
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
                  const r = items[ctx.dataIndex];
                  return `${fmtVal(r.value, data.is_currency)} (${r.share_pct.toFixed(2)}%)`;
                },
              },
            },
          },
          scales: {
            x: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: (v) => fmtCompact(v, data.is_currency) } },
            y: { grid: { display: false } },
          },
        },
      });
    } else {
      topCard.hidden = true;
      destroyUChart("uChartTopItems");
    }

    // Dynamic bar + doughnut pair per category column
    const container = document.getElementById("uBreakdownChartsContainer");
    container.innerHTML = "";
    data.breakdowns.forEach((bd, idx) => {
      const barId = `uChartCatBar_${idx}`;
      const pieId = `uChartCatPie_${idx}`;
      const row = document.createElement("div");
      row.className = "grid-2";
      row.innerHTML = `
        <div class="chart-card">
          <div class="chart-header"><h2>${escapeHtml(bd.metric_label)} by ${escapeHtml(bd.column)}</h2></div>
          <div class="chart-wrap"><canvas id="${barId}"></canvas></div>
        </div>
        <div class="chart-card">
          <div class="chart-header"><h2>${escapeHtml(bd.column)} Share %</h2></div>
          <div class="chart-wrap"><canvas id="${pieId}"></canvas></div>
        </div>`;
      container.appendChild(row);

      createUChart(barId, {
        type: "bar",
        data: {
          labels: bd.items.map((r) => r.label),
          datasets: [{
            label: bd.metric_label,
            data: bd.items.map((r) => r.value),
            backgroundColor: PALETTE.deepBlue,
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
                  const r = bd.items[ctx.dataIndex];
                  return `${fmtVal(r.value, data.is_currency)} (${r.share_pct.toFixed(2)}%)`;
                },
              },
            },
          },
          scales: {
            x: { beginAtZero: true, grid: { color: PALETTE.grid }, ticks: { callback: (v) => fmtCompact(v, data.is_currency) } },
            y: { grid: { display: false } },
          },
        },
      });

      createUChart(pieId, {
        type: "doughnut",
        data: {
          labels: bd.items.map((r) => r.label),
          datasets: [{
            data: bd.items.map((r) => r.value),
            backgroundColor: bd.items.map((_, i) => PALETTE.sequence[i % PALETTE.sequence.length]),
            borderWidth: 2,
            borderColor: "#FFFFFF",
          }],
        },
        options: {
          cutout: "54%",
          plugins: {
            legend: { position: "bottom" },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const r = bd.items[ctx.dataIndex];
                  return `${r.label}: ${fmtVal(r.value, data.is_currency)} (${r.share_pct.toFixed(2)}%)`;
                },
              },
            },
          },
        },
      });
    });
  }

  function renderUQuality(summary) {
    document.getElementById("uDqKpiGrid").innerHTML = [
      { label: "Rows Before Cleaning", value: fmtInt(summary.rows_before), sub: `${summary.cols_before} columns` },
      { label: "Rows After Cleaning", value: fmtInt(summary.rows_after), sub: `${summary.cols_after} columns` },
      { label: "Duplicates Removed", value: fmtInt(summary.duplicates_removed), sub: "Exact duplicate rows" },
      { label: "Empty Rows Dropped", value: fmtInt(summary.empty_rows_dropped), sub: `Empty cols dropped: ${summary.empty_cols_dropped}` },
    ]
      .map(
        (c) => `
        <div class="kpi-card">
          <div class="kpi-label">${escapeHtml(c.label)}</div>
          <div class="kpi-value">${escapeHtml(c.value)}</div>
          <div class="kpi-sub">${escapeHtml(c.sub)}</div>
        </div>`
      )
      .join("");

    const convs = [];
    convs.push(`<div class="dq-item"><strong>Converted to Date:</strong> ${summary.converted_dates.length ? summary.converted_dates.map(escapeHtml).join(", ") : "None"}</div>`);
    convs.push(`<div class="dq-item"><strong>Converted to Numeric:</strong> ${summary.converted_numeric.length ? summary.converted_numeric.map(escapeHtml).join(", ") : "None"}</div>`);
    const unifiedEntries = Object.entries(summary.unified_text_cols || {});
    convs.push(
      `<div class="dq-item"><strong>Text Casing Unified:</strong> ${
        unifiedEntries.length ? unifiedEntries.map(([c, n]) => `${escapeHtml(c)} (${n} values)`).join(", ") : "None needed"
      }</div>`
    );
    document.getElementById("uDqConversions").innerHTML = convs.join("");

    const allMissCols = [...new Set([...Object.keys(summary.missing_before || {}), ...Object.keys(summary.missing_after || {})])];
    const tbody = document.querySelector("#uDqMissingTable tbody");
    tbody.innerHTML = allMissCols.length
      ? allMissCols
          .map(
            (c) => `<tr><td>${escapeHtml(c)}</td><td class="num">${fmtInt(summary.missing_before[c] || 0)}</td><td class="num">${fmtInt(summary.missing_after[c] || 0)}</td></tr>`
          )
          .join("")
      : `<tr><td colspan="3">No missing values detected in this dataset.</td></tr>`;
  }

  async function loadUAnswers() {
    const res = await fetch("/api/custom/answers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filters: getActiveFiltersPayload() }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to generate answers.");

    document.getElementById("uSummaryParagraph").textContent = data.summary;
    document.getElementById("uAnswersList").innerHTML = data.answers
      .map(
        (qa) => `
        <div class="qa-item">
          <div class="qa-q">${escapeHtml(qa.question)}</div>
          <div class="qa-a">${escapeHtml(qa.answer)}</div>
        </div>`
      )
      .join("");
    document.getElementById("uInsightsList").innerHTML = data.insights
      .map((ins) => `<li>${escapeHtml(ins)}</li>`)
      .join("");
  }

  async function resetUploadedDataset() {
    await fetch("/api/custom/reset", { method: "POST" });
    uState.hasData = false;
    uState.filename = "";
    uState.columns = [];
    uState.mapping = {};
    clearAllUCharts();
    enableUploadPages(false);
    document.getElementById("uploadPreviewCard").hidden = true;
    document.getElementById("uploadMappingCard").hidden = true;
    document.getElementById("excelSheetCard").hidden = true;
    document.getElementById("uploadSkippedBanner").hidden = true;
    document.getElementById("uploadEmptyBanner").hidden = true;
    document.getElementById("uploadProgressText").textContent = "";
    document.getElementById("uploadRecordBadge").textContent = "No file uploaded";
    document.getElementById("uploadFileInput").value = "";
    document.getElementById("modeHint").textContent = "Upload any CSV or Excel sales file";
    setUploadPage("setup");
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // --- Wire Events ---
  function initUploadMode() {
    document.getElementById("modeClientBtn").addEventListener("click", () => setMode("client"));
    document.getElementById("modeUploadBtn").addEventListener("click", () => setMode("upload"));
    document.getElementById("backToClientBtn").addEventListener("click", () => setMode("client"));

    document.querySelectorAll(".upload-nav-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!btn.disabled) setUploadPage(btn.dataset.upage);
      });
    });

    const dropzone = document.getElementById("uploadDropzone");
    const fileInput = document.getElementById("uploadFileInput");

    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      const file = e.dataTransfer.files[0];
      if (file) handleFileUpload(file);
    });
    fileInput.addEventListener("change", () => {
      const file = fileInput.files[0];
      if (file) handleFileUpload(file);
    });

    document.getElementById("loadSheetBtn").addEventListener("click", () => {
      const sheet = document.getElementById("excelSheetSelect").value;
      handleFileUpload(null, sheet);
    });

    document.getElementById("generateDashboardBtn").addEventListener("click", applyMappingAndOpenDashboard);

    document.getElementById("uploadResetFiltersBtn").addEventListener("click", () => {
      resetFilterSelections();
      renderDynamicFilterBar();
      refreshUploadDashboard();
    });
    document.getElementById("uploadResetDataBtn").addEventListener("click", resetUploadedDataset);

    const downloadCsv = () => {
      window.location.href = "/api/custom/download?type=csv";
    };
    const downloadMd = () => {
      const qs = buildFilterQueryString();
      window.location.href = `/api/custom/download?type=md${qs ? "&" + qs : ""}`;
    };
    document.getElementById("uploadDownloadCsvBtn").addEventListener("click", downloadCsv);
    document.getElementById("uploadDownloadMdBtn").addEventListener("click", downloadMd);
    document.getElementById("uAnswersDownloadMd").addEventListener("click", downloadMd);

    document.addEventListener("click", (e) => {
      if (!e.target.closest("#uploadFilterGroup .slicer")) {
        document.querySelectorAll("#uploadFilterGroup .slicer.open").forEach((s) => s.classList.remove("open"));
      }
    });
  }

  document.addEventListener("DOMContentLoaded", initUploadMode);
})();
