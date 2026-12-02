/* Page renderers for all 11 analytical sections. */

function severityBadgeHtml(label, bucket) {
  const cls =
    bucket === "fatal"
      ? "badge-fatal"
      : bucket === "serious"
      ? "badge-serious"
      : bucket === "minor"
      ? "badge-minor"
      : "badge-neutral";
  return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
}

function panelHtml(title, subtitle, bodyId, tall = false) {
  return `
    <section class="panel">
      <div class="panel-header">
        <h2 class="panel-title">${escapeHtml(title)}</h2>
        ${subtitle ? `<p class="panel-subtitle">${escapeHtml(subtitle)}</p>` : ""}
      </div>
      <div id="${bodyId}" class="chart-box ${tall ? "tall" : ""}"></div>
    </section>
  `;
}

function renderInsightsBox(insights) {
  if (!insights || insights.length === 0) return "";
  const items = insights
    .map(
      (i) =>
        `<li><span class="insight-tag">${escapeHtml(i.section)}:</span>${escapeHtml(i.statement)}</li>`
    )
    .join("");
  return `
    <section class="insights-panel">
      <h2 class="panel-title">Key Analytical Findings</h2>
      <ul class="insights-list">${items}</ul>
    </section>
  `;
}

const Pages = {
  renderNoDataset(container) {
    container.innerHTML = `
      <div class="notice">
        <h2 class="panel-title" style="margin-bottom:6px;">No Traffic Accident Dataset Loaded</h2>
        <p style="margin:0 0 12px;">
          Upload a CSV or Excel (<code>.xlsx</code>, <code>.xls</code>) traffic accident dataset to begin analysis,
          or place a dataset file inside <code>data/raw/</code> and refresh.
        </p>
        <p style="margin:0 0 14px; font-size:13px;">
          The system automatically detects standard columns such as date/time, severity, location, latitude/longitude,
          weather, road condition, vehicle type, driver age/gender, speed, and visibility without inventing missing fields.
        </p>
        <button type="button" class="btn-primary" id="empty-upload-btn">Go to Dataset &amp; Upload</button>
      </div>
    `;
    const btn = document.getElementById("empty-upload-btn");
    if (btn) btn.addEventListener("click", () => App.navigate("dataset"));
  },

  async overview(container, params) {
    const data = await ApiClient.get("/api/analysis/overview", params);
    if (data.empty) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }

    const k = data.kpis;
    const fmt = (v) => (v !== null && v !== undefined ? Number(v).toLocaleString() : "N/A");
    const txt = (v) => (v !== null && v !== undefined ? escapeHtml(v) : "Not available");

    container.innerHTML = `
      <section class="kpi-grid" aria-label="Key Metrics">
        <div class="kpi-cell"><div class="kpi-label">Total Accidents</div><div class="kpi-value">${fmt(k.total_accidents)}</div></div>
        <div class="kpi-cell severity-fatal"><div class="kpi-label">Fatal Accidents</div><div class="kpi-value">${fmt(k.fatal_accidents)}</div></div>
        <div class="kpi-cell severity-serious"><div class="kpi-label">Serious Accidents</div><div class="kpi-value">${fmt(k.serious_accidents)}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Most Affected Location</div><div class="kpi-value text-metric">${txt(k.most_affected_location)}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Peak Accident Period</div><div class="kpi-value text-metric">${txt(k.most_common_time)}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Common Weather</div><div class="kpi-value text-metric">${txt(k.most_common_weather)}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Common Road Condition</div><div class="kpi-value text-metric">${txt(k.most_common_road)}</div></div>
      </section>

      ${renderInsightsBox(data.insights)}

      <div class="grid-2">
        ${panelHtml("Accident Trend Over Time", "How incident volume changes across recorded periods", "ov-trend")}
        ${panelHtml("Accident Severity Distribution", "Proportion of recorded severity categories", "ov-severity")}
      </div>
      <div class="grid-2">
        ${panelHtml("Top Affected Locations", "Locations with highest recorded accident counts", "ov-locations")}
        ${panelHtml("Accidents by Time of Day", "Hourly or period distribution of incidents", "ov-time")}
      </div>
    `;

    const c = data.charts;
    if (c.trend.available) Charts.line("ov-trend", c.trend.x, c.trend.y, { area: true });
    else showUnavailable("ov-trend", c.trend.message);

    if (c.severity.available) {
      Charts.donut(
        "ov-severity",
        c.severity.items.map((i) => i.label),
        c.severity.items.map((i) => i.count),
        c.severity.items.map((i) => i.bucket)
      );
    } else showUnavailable("ov-severity", c.severity.message);

    if (c.locations.available) Charts.bar("ov-locations", c.locations.labels, c.locations.counts, { horizontal: true, color: PALETTE.teal });
    else showUnavailable("ov-locations", c.locations.message);

    if (c.time_of_day.available) Charts.bar("ov-time", c.time_of_day.x, c.time_of_day.y, { color: PALETTE.copper });
    else showUnavailable("ov-time", c.time_of_day.message);
  },

  async time(container, params) {
    const data = await ApiClient.get("/api/analysis/time", params);
    if (data.empty || !data.available) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }
    container.innerHTML = `
      <div class="grid-1">
        ${panelHtml("Day of Week × Hour of Day Heatmap", "When are accidents most frequently occurring?", "tm-heatmap", true)}
      </div>
      <div class="grid-2">
        ${panelHtml("Accidents by Year", "Annual incident trajectory", "tm-year")}
        ${panelHtml("Monthly Accident Pattern", "Seasonal distribution across calendar months", "tm-month")}
      </div>
      <div class="grid-2">
        ${panelHtml("Accidents by Day of Week", "Weekly distribution", "tm-day")}
        ${panelHtml("Accidents by Hour of Day", "24-hour incident profile", "tm-hour")}
      </div>
      <div class="grid-2">
        ${panelHtml("Time Period Breakdown", "Morning vs Afternoon vs Evening vs Night", "tm-period")}
        ${panelHtml("Weekday vs Weekend", "Share of incidents by workweek vs weekend", "tm-weekend")}
      </div>
    `;

    if (data.heatmap.available) Charts.heatmap("tm-heatmap", data.heatmap.hours, data.heatmap.days, data.heatmap.z);
    else showUnavailable("tm-heatmap", data.heatmap.message);

    if (data.by_year.available) Charts.line("tm-year", data.by_year.x, data.by_year.y);
    else showUnavailable("tm-year", data.by_year.message);

    if (data.by_month.available) Charts.line("tm-month", data.by_month.x, data.by_month.y, { area: true, color: PALETTE.teal });
    else showUnavailable("tm-month", data.by_month.message);

    if (data.by_day.available) Charts.bar("tm-day", data.by_day.x, data.by_day.y, { color: PALETTE.slate });
    else showUnavailable("tm-day", data.by_day.message);

    if (data.by_hour.available) Charts.bar("tm-hour", data.by_hour.x, data.by_hour.y, { color: PALETTE.copper });
    else showUnavailable("tm-hour", data.by_hour.message);

    if (data.by_period.available) Charts.bar("tm-period", data.by_period.x, data.by_period.y, { color: PALETTE.amber });
    else showUnavailable("tm-period", data.by_period.message);

    if (data.weekday_weekend.available) Charts.donut("tm-weekend", data.weekday_weekend.labels, data.weekday_weekend.counts, ["minor", "serious"]);
    else showUnavailable("tm-weekend", data.weekday_weekend.message);
  },

  async location(container, params) {
    const data = await ApiClient.get("/api/analysis/location", params);
    if (data.empty || !data.available) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }

    const conc = data.concentration;
    const concHtml = conc.available
      ? `<div class="kpi-grid">
          <div class="kpi-cell"><div class="kpi-label">Unique Locations</div><div class="kpi-value">${conc.unique_locations.toLocaleString()}</div></div>
          <div class="kpi-cell"><div class="kpi-label">Top Location</div><div class="kpi-value text-metric">${escapeHtml(conc.top_location)} (${conc.top_location_count.toLocaleString()})</div></div>
          <div class="kpi-cell"><div class="kpi-label">Top 5 Share</div><div class="kpi-value">${conc.top5_share_pct}%</div></div>
        </div>`
      : "";

    container.innerHTML = `
      ${concHtml}
      <div class="grid-1">
        <section class="panel">
          <div class="panel-header">
            <h2 class="panel-title">Interactive Accident Map</h2>
            <p class="panel-subtitle">${
              data.map.available
                ? `Showing ${data.map.displayed_points.toLocaleString()} of ${data.map.total_points.toLocaleString()} geocoded records`
                : data.map.message
            }</p>
          </div>
          <div id="loc-map" class="${data.map.available ? "map-box" : ""}"></div>
        </section>
      </div>
      <div class="grid-2">
        ${panelHtml("Top Accident Locations", "Highest total incident counts", "loc-top", true)}
        ${panelHtml("Top High-Severity Locations", "Locations ranked by fatal & serious accident counts", "loc-severe", true)}
      </div>
    `;

    if (data.map.available) Charts.leafletMap("loc-map", data.map);
    else showUnavailable("loc-map", data.map.message);

    if (data.top_locations.available) Charts.bar("loc-top", data.top_locations.labels, data.top_locations.counts, { horizontal: true, color: PALETTE.slate });
    else showUnavailable("loc-top", data.top_locations.message);

    if (data.high_severity_locations.available) {
      Charts.bar(
        "loc-severe",
        data.high_severity_locations.locations,
        data.high_severity_locations.severe_counts,
        { horizontal: true, color: PALETTE.burgundy, xTitle: "Fatal + Serious Accidents" }
      );
    } else showUnavailable("loc-severe", data.high_severity_locations.message);
  },

  async severity(container, params) {
    const data = await ApiClient.get("/api/analysis/severity", params);
    if (data.empty || !data.available) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }
    container.innerHTML = `
      <div class="grid-2">
        ${panelHtml("Severity Distribution", "Counts and shares across severity levels", "sev-dist")}
        ${panelHtml("Severity by Year", "Annual severity composition", "sev-year")}
      </div>
      <div class="grid-2">
        ${panelHtml("Severity by Location", "Top 10 locations stacked by severity", "sev-loc")}
        ${panelHtml("Severity by Weather Condition", "How weather relates to severity outcomes", "sev-weather")}
      </div>
      <div class="grid-1">
        ${panelHtml("Severity by Road Condition", "Road surface condition vs accident severity", "sev-road")}
      </div>
    `;

    Charts.bar(
      "sev-dist",
      data.distribution.map((d) => d.label),
      data.distribution.map((d) => d.count),
      { color: PALETTE.burgundy }
    );
    if (data.by_year.available) Charts.stackedBar("sev-year", data.by_year.categories, data.by_year.series);
    else showUnavailable("sev-year", data.by_year.message);

    if (data.by_location.available) Charts.stackedBar("sev-loc", data.by_location.categories, data.by_location.series);
    else showUnavailable("sev-loc", data.by_location.message);

    if (data.by_weather.available) Charts.stackedBar("sev-weather", data.by_weather.categories, data.by_weather.series);
    else showUnavailable("sev-weather", data.by_weather.message);

    if (data.by_road.available) Charts.stackedBar("sev-road", data.by_road.categories, data.by_road.series);
    else showUnavailable("sev-road", data.by_road.message);
  },

  async conditions(container, params) {
    const data = await ApiClient.get("/api/analysis/conditions", params);
    if (data.empty || !data.available) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }
    container.innerHTML = `
      <div class="grid-2">
        ${panelHtml("Accidents by Weather Condition", "Frequency across recorded weather states", "cond-w-cnt")}
        ${panelHtml("Weather vs Severity", "Severity composition by weather condition", "cond-w-sev")}
      </div>
      <div class="grid-2">
        ${panelHtml("Accidents by Road Condition", "Frequency across road surface states", "cond-r-cnt")}
        ${panelHtml("Road Condition vs Severity", "Severity composition by road surface", "cond-r-sev")}
      </div>
      <div class="grid-2">
        ${panelHtml("Weather × Time Period", "When weather-related accidents occur", "cond-w-time")}
        ${panelHtml("Road Condition × Weather", "Co-occurrence of surface and weather conditions", "cond-r-w")}
      </div>
      <div class="grid-2">
        ${panelHtml("Road Condition × Time Period", "Surface condition patterns across time of day", "cond-r-time")}
        ${data.visibility_box.available ? panelHtml("Visibility by Severity", "Distribution of numeric visibility across severity levels", "cond-vis") : ""}
      </div>
    `;

    const w = data.weather;
    if (w.counts.available) Charts.bar("cond-w-cnt", w.counts.labels, w.counts.counts, { color: PALETTE.teal });
    else showUnavailable("cond-w-cnt", w.counts.message);

    if (w.vs_severity.available) Charts.stackedBar("cond-w-sev", w.vs_severity.categories, w.vs_severity.series);
    else showUnavailable("cond-w-sev", w.vs_severity.message);

    if (w.vs_time.available) Charts.heatmap("cond-w-time", w.vs_time.x, w.vs_time.y, w.vs_time.z);
    else showUnavailable("cond-w-time", w.vs_time.message);

    const r = data.road;
    if (r.counts.available) Charts.bar("cond-r-cnt", r.counts.labels, r.counts.counts, { color: PALETTE.slate });
    else showUnavailable("cond-r-cnt", r.counts.message);

    if (r.vs_severity.available) Charts.stackedBar("cond-r-sev", r.vs_severity.categories, r.vs_severity.series);
    else showUnavailable("cond-r-sev", r.vs_severity.message);

    if (r.vs_weather.available) Charts.heatmap("cond-r-w", r.vs_weather.x, r.vs_weather.y, r.vs_weather.z);
    else showUnavailable("cond-r-w", r.vs_weather.message);

    if (r.vs_time.available) Charts.heatmap("cond-r-time", r.vs_time.x, r.vs_time.y, r.vs_time.z);
    else showUnavailable("cond-r-time", r.vs_time.message);

    if (data.visibility_box.available) {
      Charts.boxPlot("cond-vis", data.visibility_box.groups, { yTitle: data.visibility_box.metric });
    }
  },

  async vehicles(container, params) {
    const data = await ApiClient.get("/api/analysis/vehicles", params);
    if (data.empty || !data.available) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }
    container.innerHTML = `
      <div class="grid-2">
        ${panelHtml("Vehicle Type Ranking", "Horizontal ranking by accident involvement", "veh-rank")}
        ${panelHtml("Vehicle Type vs Severity", "Severity outcomes by vehicle category", "veh-sev")}
      </div>
      <div class="grid-2">
        ${panelHtml("Number of Vehicles Involved", "Distribution of multi-vehicle vs single-vehicle incidents", "veh-cnt")}
        ${panelHtml("Vehicle Type × Location", "Top vehicle types across top locations", "veh-loc")}
      </div>
    `;

    if (data.ranking.available) Charts.bar("veh-rank", data.ranking.labels, data.ranking.counts, { horizontal: true, color: PALETTE.copper });
    else showUnavailable("veh-rank", data.ranking.message);

    if (data.vs_severity.available) Charts.stackedBar("veh-sev", data.vs_severity.categories, data.vs_severity.series);
    else showUnavailable("veh-sev", data.vs_severity.message);

    if (data.vehicles_involved.available) Charts.bar("veh-cnt", data.vehicles_involved.x, data.vehicles_involved.y, { color: PALETTE.teal });
    else showUnavailable("veh-cnt", data.vehicles_involved.message);

    if (data.vs_location.available) Charts.heatmap("veh-loc", data.vs_location.x, data.vs_location.y, data.vs_location.z);
    else showUnavailable("veh-loc", data.vs_location.message);
  },

  async demographics(container, params) {
    const data = await ApiClient.get("/api/analysis/demographics", params);
    if (data.empty || !data.available) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }
    container.innerHTML = `
      <div class="grid-2">
        ${panelHtml("Driver Age Distribution", data.age_distribution.available ? `Mean: ${data.age_distribution.mean} yrs | Median: ${data.age_distribution.median} yrs` : "", "dem-age")}
        ${panelHtml("Driver Age vs Severity", "Age spread across severity classifications", "dem-age-sev")}
      </div>
      <div class="grid-2">
        ${panelHtml("Driver Gender vs Severity", "Grouped/stacked breakdown by gender", "dem-gender")}
        ${panelHtml("Driver Experience vs Severity", "Years of experience across severity levels", "dem-exp")}
      </div>
    `;

    if (data.age_distribution.available) Charts.histogram("dem-age", data.age_distribution.values, { xTitle: "Driver Age" });
    else showUnavailable("dem-age", data.age_distribution.message);

    if (data.age_vs_severity.available) Charts.boxPlot("dem-age-sev", data.age_vs_severity.groups, { yTitle: "Driver Age" });
    else showUnavailable("dem-age-sev", data.age_vs_severity.message);

    if (data.gender_vs_severity.available) Charts.stackedBar("dem-gender", data.gender_vs_severity.categories, data.gender_vs_severity.series);
    else showUnavailable("dem-gender", data.gender_vs_severity.message);

    if (data.experience_vs_severity.available) Charts.boxPlot("dem-exp", data.experience_vs_severity.groups, { yTitle: "Years of Experience" });
    else showUnavailable("dem-exp", data.experience_vs_severity.message);
  },

  async hotspots(container, params) {
    const data = await ApiClient.get("/api/analysis/hotspots", params);
    if (data.empty || !data.available) {
      container.innerHTML = `<div class="notice">${escapeHtml(data.message)}</div>`;
      return;
    }

    const rowsHtml = (data.hotspots || [])
      .map(
        (h, idx) => `
        <tr>
          <td class="mono">${idx + 1}</td>
          <td><strong>${escapeHtml(h.label)}</strong></td>
          <td class="mono">${h.accident_count.toLocaleString()}</td>
          <td class="mono">${h.severe_rate_pct !== null && h.severe_rate_pct !== undefined ? `${h.severe_rate_pct}%` : "N/A"}</td>
          <td class="mono">${
            h.z_score !== undefined
              ? `z = ${h.z_score}`
              : `${h.center_lat}, ${h.center_lon}`
          }</td>
        </tr>`
      )
      .join("");

    container.innerHTML = `
      <div class="insights-panel">
        <h2 class="panel-title">${escapeHtml(data.method)}</h2>
        <p style="margin:6px 0 0; font-size:13px; color:var(--text-secondary);">${escapeHtml(data.explanation)}</p>
      </div>
      <div class="grid-2">
        ${panelHtml("Top Hotspot Concentrations", "Ranked by incident volume in cluster/area", "hs-bar")}
        <section class="panel">
          <div class="panel-header">
            <h2 class="panel-title">Identified Hotspot Summary</h2>
            <p class="panel-subtitle">Includes severe-accident rate (fatal + serious) for context</p>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Area / Cluster</th>
                  <th>Accidents</th>
                  <th>Severe Rate</th>
                  <th>${data.hotspots[0]?.z_score !== undefined ? "Z-Score" : "Centroid (Lat, Lon)"}</th>
                </tr>
              </thead>
              <tbody>${rowsHtml || '<tr><td colspan="5">No statistically significant hotspots detected.</td></tr>'}</tbody>
            </table>
          </div>
        </section>
      </div>
      <div class="grid-1">
        ${panelHtml("Numeric Variable Correlation Matrix", "Pearson correlation (r) across numerical dataset fields", "corr-matrix")}
      </div>
      <div id="corr-scatters" class="grid-2"></div>
    `;

    if (data.hotspots && data.hotspots.length > 0) {
      const top = [...data.hotspots].reverse();
      Charts.bar(
        "hs-bar",
        top.map((h) => h.label),
        top.map((h) => h.accident_count),
        { horizontal: true, color: PALETTE.burgundy }
      );
    } else {
      showUnavailable("hs-bar", "No hotspots exceeded the threshold under current filters.");
    }

    // Also load correlation & relationship analysis
    const corr = await ApiClient.get("/api/analysis/correlations", params);
    if (corr.available) {
      Charts.heatmap("corr-matrix", corr.columns, corr.columns, corr.matrix, {
        diverging: true,
        zmin: -1,
        zmax: 1,
      });
      const scatterWrap = document.getElementById("corr-scatters");
      if (scatterWrap && corr.scatter_plots && corr.scatter_plots.length > 0) {
        scatterWrap.innerHTML = corr.scatter_plots
          .map((sp, i) =>
            panelHtml(
              `${sp.x_col} vs ${sp.y_col}`,
              `Pearson r = ${sp.pearson_r}`,
              `corr-sc-${i}`
            )
          )
          .join("");
        corr.scatter_plots.forEach((sp, i) => {
          Charts.scatter(`corr-sc-${i}`, sp.x, sp.y, sp.severity, {
            xTitle: sp.x_col,
            yTitle: sp.y_col,
          });
        });
      }
    } else {
      showUnavailable("corr-matrix", corr.message);
    }
  },

  async ml(container) {
    const status = await ApiClient.get("/api/ml/status");
    if (!status.eligibility.eligible) {
      container.innerHTML = `<div class="notice">${escapeHtml(status.eligibility.reason)}</div>`;
      return;
    }

    const elig = status.eligibility;
    container.innerHTML = `
      <section class="panel" style="margin-bottom:16px;">
        <div class="toolbar-row" style="margin-bottom:0;">
          <div>
            <h2 class="panel-title">Accident Severity Prediction</h2>
            <p class="panel-subtitle">
              Target: <strong>${escapeHtml(elig.target_column)}</strong> (${elig.classes.length} classes,
              ${elig.sample_count.toLocaleString()} usable records,
              ${elig.categorical_features.length + elig.numeric_features.length} features)
            </p>
          </div>
          <button type="button" class="btn-primary" id="train-ml-btn">
            ${status.trained ? "Re-train Models" : "Train Classification Models"}
          </button>
        </div>
      </section>
      <div id="ml-results-area"></div>
    `;

    const renderResults = (res) => {
      const area = document.getElementById("ml-results-area");
      if (!area) return;
      if (!res) {
        area.innerHTML = `<div class="notice">Click <strong>Train Classification Models</strong> to evaluate Logistic Regression, Decision Tree, and Random Forest on an 80/20 stratified split.</div>`;
        return;
      }
      if (!res.available) {
        area.innerHTML = `<div class="notice">${escapeHtml(res.message)}</div>`;
        return;
      }

      const bestModelObj = res.models.find((m) => m.model === res.best_model) || res.models[0];
      const modelRows = res.models
        .map(
          (m) => `
          <tr>
            <td><strong>${escapeHtml(m.model)}</strong> ${m.model === res.best_model ? '<span class="badge badge-minor">Best F1</span>' : ""}</td>
            <td class="mono">${m.accuracy}%</td>
            <td class="mono">${m.precision}%</td>
            <td class="mono">${m.recall}%</td>
            <td class="mono">${m.f1_score}%</td>
          </tr>`
        )
        .join("");

      const formInputsHtml = res.feature_inputs
        .map((f) => {
          if (f.type === "categorical") {
            const opts = f.options.map((o) => `<option value="${escapeHtml(o)}">${escapeHtml(o)}</option>`).join("");
            return `
              <div class="form-group">
                <label for="ml-in-${escapeHtml(f.name)}">${escapeHtml(f.label)}</label>
                <select class="input-control" id="ml-in-${escapeHtml(f.name)}" data-feat="${escapeHtml(f.name)}">${opts}</select>
              </div>`;
          }
          return `
            <div class="form-group">
              <label for="ml-in-${escapeHtml(f.name)}">${escapeHtml(f.label)}</label>
              <input class="input-control" type="number" step="any" id="ml-in-${escapeHtml(f.name)}" data-feat="${escapeHtml(f.name)}" value="${f.default}" />
            </div>`;
        })
        .join("");

      area.innerHTML = `
        <section class="panel" style="margin-bottom:16px;">
          <div class="panel-header">
            <h2 class="panel-title">Model Evaluation Comparison</h2>
            <p class="panel-subtitle">Train set: ${res.train_rows.toLocaleString()} rows | Test set: ${res.test_rows.toLocaleString()} rows</p>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Model</th><th>Accuracy</th><th>Precision (Weighted)</th><th>Recall (Weighted)</th><th>F1-Score (Weighted)</th></tr></thead>
              <tbody>${modelRows}</tbody>
            </table>
          </div>
        </section>

        <div class="grid-2">
          ${panelHtml(`Confusion Matrix (${bestModelObj.model})`, "Actual (rows) vs Predicted (columns)", "ml-cm")}
          ${
            bestModelObj.feature_importance && bestModelObj.feature_importance.length > 0
              ? panelHtml(`Top Feature Importances (${bestModelObj.model})`, "Relative contribution to severity splits", "ml-fi")
              : `<section class="panel"><h2 class="panel-title">Feature Importance</h2><p class="panel-subtitle">Not available for linear models.</p></section>`
          }
        </div>

        <section class="panel">
          <div class="panel-header">
            <h2 class="panel-title">Interactive Severity Prediction (${escapeHtml(res.best_model)})</h2>
            <p class="panel-subtitle">Test hypothetical conditions against the trained model</p>
          </div>
          <form id="ml-predict-form">
            <div class="form-grid">${formInputsHtml}</div>
            <button type="submit" class="btn-primary">Predict Severity</button>
          </form>
          <div id="ml-predict-output" style="margin-top:14px;"></div>
        </section>
      `;

      Charts.heatmap(
        "ml-cm",
        bestModelObj.confusion_matrix.labels,
        bestModelObj.confusion_matrix.labels,
        bestModelObj.confusion_matrix.matrix
      );

      if (bestModelObj.feature_importance && bestModelObj.feature_importance.length > 0) {
        const fi = [...bestModelObj.feature_importance].reverse();
        Charts.bar(
          "ml-fi",
          fi.map((f) => f.feature),
          fi.map((f) => f.importance),
          { horizontal: true, color: PALETTE.teal, xTitle: "Importance" }
        );
      }

      const form = document.getElementById("ml-predict-form");
      if (form) {
        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          const out = document.getElementById("ml-predict-output");
          const features = {};
          form.querySelectorAll("[data-feat]").forEach((el) => {
            features[el.dataset.feat] = el.value;
          });
          try {
            const pred = await ApiClient.postJson("/api/ml/predict", { features });
            const probs = pred.probabilities
              .map((p) => `${escapeHtml(p.label)}: <strong>${p.probability_pct}%</strong>`)
              .join(" &nbsp;|&nbsp; ");
            out.innerHTML = `
              <div class="notice success">
                <div><strong>Predicted Severity:</strong> ${escapeHtml(pred.predicted_severity)}</div>
                <div style="margin-top:4px; font-size:12.5px;">Class Probabilities: ${probs}</div>
              </div>`;
          } catch (err) {
            out.innerHTML = `<div class="notice error">${escapeHtml(err.message)}</div>`;
          }
        });
      }
    };

    renderResults(status.results);

    const trainBtn = document.getElementById("train-ml-btn");
    if (trainBtn) {
      trainBtn.addEventListener("click", async () => {
        trainBtn.disabled = true;
        trainBtn.textContent = "Training...";
        try {
          const res = await ApiClient.postJson("/api/ml/train", {});
          renderResults(res);
          trainBtn.textContent = "Re-train Models";
        } catch (err) {
          document.getElementById("ml-results-area").innerHTML = `<div class="notice error">${escapeHtml(err.message)}</div>`;
          trainBtn.textContent = "Train Classification Models";
        } finally {
          trainBtn.disabled = false;
        }
      });
    }
  },

  async quality(container) {
    const q = await ApiClient.get("/api/data/quality");
    const colRows = q.column_details
      .map(
        (c) => `
        <tr>
          <td><strong>${escapeHtml(c.column)}</strong></td>
          <td class="mono">${escapeHtml(c.dtype)}</td>
          <td>${escapeHtml(c.kind)}</td>
          <td class="mono">${c.missing_count.toLocaleString()} (${c.missing_pct}%)</td>
          <td class="mono">${c.unique_count.toLocaleString()}</td>
          <td style="max-width:240px; overflow:hidden; text-overflow:ellipsis;">${escapeHtml((c.sample_values || []).join(", "))}</td>
        </tr>`
      )
      .join("");

    const logItems = (q.cleaning_log || []).map((l) => `<li>${escapeHtml(l)}</li>`).join("");

    container.innerHTML = `
      <section class="kpi-grid">
        <div class="kpi-cell"><div class="kpi-label">Raw Rows</div><div class="kpi-value">${q.raw_rows.toLocaleString()}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Cleaned Rows</div><div class="kpi-value">${q.cleaned_rows.toLocaleString()}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Columns</div><div class="kpi-value">${q.columns_count}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Missing Cells</div><div class="kpi-value">${q.total_missing_cells.toLocaleString()}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Duplicate Rows</div><div class="kpi-value">${q.duplicate_rows.toLocaleString()}</div></div>
        <div class="kpi-cell"><div class="kpi-label">Quality Score</div><div class="kpi-value">${q.quality_score}%</div></div>
      </section>

      <div class="insights-panel">
        <h2 class="panel-title">Transparent Quality Formula &amp; Cleaning Log</h2>
        <p style="margin:4px 0 8px; font-size:12.5px; color:var(--text-secondary);">
          Score = ${escapeHtml(q.score_formula)} &nbsp;|&nbsp; Completeness: ${q.completeness_pct}% &nbsp;|&nbsp; Uniqueness: ${q.uniqueness_pct}%
        </p>
        <ul class="insights-list">${logItems}</ul>
      </div>

      <section class="panel">
        <div class="panel-header">
          <h2 class="panel-title">Column Schema &amp; Missingness Profile</h2>
          <p class="panel-subtitle">Numeric columns: ${q.numeric_columns.length} | Categorical/Text columns: ${q.categorical_columns.length}</p>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Column</th><th>Type</th><th>Category</th><th>Missing</th><th>Unique</th><th>Sample Values</th></tr></thead>
            <tbody>${colRows}</tbody>
          </table>
        </div>
      </section>
    `;
  },

  async dataset(container, params, isLoaded) {
    container.innerHTML = `
      <section class="panel" style="margin-bottom:16px;">
        <div class="panel-header">
          <h2 class="panel-title">Upload Traffic Accident Dataset</h2>
          <p class="panel-subtitle">Supports CSV (.csv) and Excel (.xlsx, .xls) up to 100 MB. Original files are preserved in <code>data/raw/</code>.</p>
        </div>
        <div class="upload-box">
          <input type="file" id="dataset-file-input" accept=".csv,.xlsx,.xls" />
          <button type="button" class="btn-primary" id="upload-submit-btn">Upload &amp; Analyze</button>
        </div>
        <div id="upload-feedback" style="margin-top:12px;"></div>
      </section>

      <section class="panel" id="data-table-panel" ${isLoaded ? "" : "hidden"}>
        <div class="toolbar-row">
          <div>
            <h2 class="panel-title">Dataset Records Explorer</h2>
            <p class="panel-subtitle">Search, sort, and inspect cleaned records (respects global filters)</p>
          </div>
          <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
            <input type="search" id="table-search" class="input-control" style="width:220px;" placeholder="Search records..." />
            <select id="table-page-size" class="input-control" style="width:95px;">
              <option value="25">25 rows</option>
              <option value="50">50 rows</option>
              <option value="100">100 rows</option>
            </select>
          </div>
        </div>
        <div id="table-container" class="table-wrap"></div>
        <div id="table-pagination" class="pagination-row"></div>
      </section>
    `;

    const uploadBtn = document.getElementById("upload-submit-btn");
    const fileInput = document.getElementById("dataset-file-input");
    const feedback = document.getElementById("upload-feedback");

    if (uploadBtn && fileInput) {
      uploadBtn.addEventListener("click", async () => {
        const file = fileInput.files[0];
        if (!file) {
          feedback.innerHTML = `<div class="notice error">Please select a CSV or Excel file first.</div>`;
          return;
        }
        uploadBtn.disabled = true;
        uploadBtn.textContent = "Processing...";
        feedback.innerHTML = `<div class="loading-text">Validating, cleaning, and indexing dataset...</div>`;
        try {
          const res = await ApiClient.uploadFile("/api/data/upload", file);
          feedback.innerHTML = `
            <div class="notice success">
              Loaded <strong>${escapeHtml(res.status.filename)}</strong> (${res.status.rows.toLocaleString()} cleaned rows, ${res.status.columns} columns).
              Quality Score: <strong>${res.quality.quality_score}%</strong>.
            </div>`;
          await App.refreshDatasetState();
          document.getElementById("data-table-panel").hidden = false;
          loadTable();
        } catch (err) {
          feedback.innerHTML = `<div class="notice error">${escapeHtml(err.message)}</div>`;
        } finally {
          uploadBtn.disabled = false;
          uploadBtn.textContent = "Upload & Analyze";
        }
      });
    }

    let tableState = { page: 1, page_size: 25, search: "", sort_by: "", sort_dir: "asc" };

    async function loadTable() {
      const tblWrap = document.getElementById("table-container");
      const pagWrap = document.getElementById("table-pagination");
      if (!tblWrap) return;
      try {
        const res = await ApiClient.get("/api/data/table", {
          ...FilterState.getActiveParams(),
          ...tableState,
        });
        if (!res.rows || res.rows.length === 0) {
          tblWrap.innerHTML = `<div style="padding:16px;">No matching records found.</div>`;
          pagWrap.innerHTML = "";
          return;
        }
        const headers = res.columns
          .map((c) => {
            const arrow = tableState.sort_by === c ? (tableState.sort_dir === "asc" ? " ▲" : " ▼") : "";
            return `<th data-col="${escapeHtml(c)}">${escapeHtml(c)}${arrow}</th>`;
          })
          .join("");

        const body = res.rows
          .map(
            (r) =>
              `<tr>${res.columns.map((c) => `<td>${escapeHtml(r[c] ?? "")}</td>`).join("")}</tr>`
          )
          .join("");

        tblWrap.innerHTML = `<table class="data-table"><thead><tr>${headers}</tr></thead><tbody>${body}</tbody></table>`;

        tblWrap.querySelectorAll("th[data-col]").forEach((th) => {
          th.addEventListener("click", () => {
            const col = th.dataset.col;
            if (tableState.sort_by === col) {
              tableState.sort_dir = tableState.sort_dir === "asc" ? "desc" : "asc";
            } else {
              tableState.sort_by = col;
              tableState.sort_dir = "asc";
            }
            tableState.page = 1;
            loadTable();
          });
        });

        pagWrap.innerHTML = `
          <span class="mono" style="font-size:12px; color:var(--text-secondary);">
            Page ${res.page} of ${res.total_pages} (${res.total_rows.toLocaleString()} records)
          </span>
          <div style="display:flex; gap:8px;">
            <button type="button" class="btn-secondary btn-sm" id="tbl-prev" ${res.page <= 1 ? "disabled" : ""}>Previous</button>
            <button type="button" class="btn-secondary btn-sm" id="tbl-next" ${res.page >= res.total_pages ? "disabled" : ""}>Next</button>
          </div>
        `;
        document.getElementById("tbl-prev")?.addEventListener("click", () => {
          tableState.page = Math.max(1, tableState.page - 1);
          loadTable();
        });
        document.getElementById("tbl-next")?.addEventListener("click", () => {
          tableState.page = Math.min(res.total_pages, tableState.page + 1);
          loadTable();
        });
      } catch (err) {
        tblWrap.innerHTML = `<div class="notice error">${escapeHtml(err.message)}</div>`;
      }
    }

    const searchInput = document.getElementById("table-search");
    const sizeSelect = document.getElementById("table-page-size");
    let searchTimer = null;
    searchInput?.addEventListener("input", (e) => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        tableState.search = e.target.value;
        tableState.page = 1;
        loadTable();
      }, 250);
    });
    sizeSelect?.addEventListener("change", (e) => {
      tableState.page_size = Number(e.target.value);
      tableState.page = 1;
      loadTable();
    });

    if (isLoaded) loadTable();
  },
};
