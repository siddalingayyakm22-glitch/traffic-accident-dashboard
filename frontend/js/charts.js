/* Plotly.js and Leaflet chart helpers using the editorial research palette. */

const PALETTE = {
  copper: "#B85D3B",
  slate: "#4A5859",
  amber: "#C98A2C",
  teal: "#2F6F6D",
  burgundy: "#8C2D38",
  olive: "#6B7B4C",
  sand: "#A88B68",
  grid: "#ECE8E1",
  text: "#1F2421",
  muted: "#525B56",
};

const SERIES_COLORS = [
  PALETTE.copper,
  PALETTE.teal,
  PALETTE.slate,
  PALETTE.amber,
  PALETTE.olive,
  PALETTE.burgundy,
  PALETTE.sand,
];

function severityColor(bucket, idx = 0) {
  if (bucket === "fatal") return PALETTE.burgundy;
  if (bucket === "serious") return PALETTE.amber;
  if (bucket === "minor") return PALETTE.teal;
  return SERIES_COLORS[idx % SERIES_COLORS.length];
}

const BASE_LAYOUT = {
  paper_bgcolor: "#FFFFFF",
  plot_bgcolor: "#FFFFFF",
  font: { family: '"IBM Plex Sans", sans-serif', size: 12, color: PALETTE.text },
  margin: { l: 50, r: 20, t: 16, b: 44 },
  xaxis: { gridcolor: PALETTE.grid, zerolinecolor: PALETTE.grid },
  yaxis: { gridcolor: PALETTE.grid, zerolinecolor: PALETTE.grid },
  hoverlabel: { bgcolor: "#1F2421", font: { color: "#FFFFFF", size: 12 } },
};

const PLOTLY_CONFIG = {
  responsive: true,
  displaylogo: false,
  modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d"],
};

function showUnavailable(elId, message = "Insufficient data for this analysis.") {
  const el = document.getElementById(elId);
  if (!el) return;
  el.innerHTML = `<div class="notice">${escapeHtml(message)}</div>`;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

const Charts = {
  line(elId, x, y, options = {}) {
    const el = document.getElementById(elId);
    if (!el) return;
    const trace = {
      x,
      y,
      type: "scatter",
      mode: "lines+markers",
      line: { color: options.color || PALETTE.copper, width: 2.2 },
      marker: { size: 5, color: options.color || PALETTE.copper },
      fill: options.area ? "tozeroy" : "none",
      fillcolor: options.area ? "rgba(184, 93, 59, 0.10)" : undefined,
      name: options.name || "Accidents",
    };
    const layout = {
      ...BASE_LAYOUT,
      xaxis: { ...BASE_LAYOUT.xaxis, title: options.xTitle || "" },
      yaxis: { ...BASE_LAYOUT.yaxis, title: options.yTitle || "Accidents" },
    };
    Plotly.newPlot(el, [trace], layout, PLOTLY_CONFIG);
  },

  bar(elId, x, y, options = {}) {
    const el = document.getElementById(elId);
    if (!el) return;
    const horizontal = Boolean(options.horizontal);
    const trace = {
      x: horizontal ? y : x,
      y: horizontal ? x : y,
      type: "bar",
      orientation: horizontal ? "h" : "v",
      marker: { color: options.color || PALETTE.slate },
      name: options.name || "Accidents",
    };
    const layout = {
      ...BASE_LAYOUT,
      margin: horizontal
        ? { l: 140, r: 20, t: 16, b: 40 }
        : { l: 50, r: 20, t: 16, b: 56 },
      xaxis: { ...BASE_LAYOUT.xaxis, title: options.xTitle || "" },
      yaxis: { ...BASE_LAYOUT.yaxis, title: options.yTitle || "", automargin: true },
    };
    Plotly.newPlot(el, [trace], layout, PLOTLY_CONFIG);
  },

  stackedBar(elId, categories, series, options = {}) {
    const el = document.getElementById(elId);
    if (!el) return;
    const traces = series.map((s, idx) => ({
      x: categories,
      y: s.values,
      name: s.name,
      type: "bar",
      marker: { color: severityColor(s.bucket, idx) },
    }));
    const layout = {
      ...BASE_LAYOUT,
      barmode: "stack",
      margin: { l: 50, r: 20, t: 18, b: 64 },
      legend: { orientation: "h", y: -0.22 },
      xaxis: { ...BASE_LAYOUT.xaxis, automargin: true },
      yaxis: { ...BASE_LAYOUT.yaxis, title: options.yTitle || "Accidents" },
    };
    Plotly.newPlot(el, traces, layout, PLOTLY_CONFIG);
  },

  donut(elId, labels, values, buckets = []) {
    const el = document.getElementById(elId);
    if (!el) return;
    const colors = labels.map((_, idx) => severityColor(buckets[idx], idx));
    const trace = {
      labels,
      values,
      type: "pie",
      hole: 0.52,
      marker: { colors, line: { color: "#FFFFFF", width: 1.5 } },
      textinfo: "label+percent",
      hovertemplate: "%{label}: %{value:,} (%{percent})<extra></extra>",
    };
    const layout = {
      ...BASE_LAYOUT,
      margin: { l: 16, r: 16, t: 16, b: 16 },
      showlegend: true,
      legend: { orientation: "h", y: -0.1 },
    };
    Plotly.newPlot(el, [trace], layout, PLOTLY_CONFIG);
  },

  heatmap(elId, x, y, z, options = {}) {
    const el = document.getElementById(elId);
    if (!el) return;
    const colorscale = options.diverging
      ? [
          [0.0, "#2F6F6D"],
          [0.5, "#FAF8F5"],
          [1.0, "#8C2D38"],
        ]
      : [
          [0.0, "#FAF8F5"],
          [0.35, "#E8C5B0"],
          [0.7, "#B85D3B"],
          [1.0, "#8C2D38"],
        ];
    const trace = {
      x,
      y,
      z,
      type: "heatmap",
      colorscale,
      zmin: options.zmin,
      zmax: options.zmax,
      hoverongaps: false,
    };
    const layout = {
      ...BASE_LAYOUT,
      margin: { l: 110, r: 24, t: 16, b: 56 },
      xaxis: { ...BASE_LAYOUT.xaxis, automargin: true },
      yaxis: { ...BASE_LAYOUT.yaxis, automargin: true },
    };
    Plotly.newPlot(el, [trace], layout, PLOTLY_CONFIG);
  },

  histogram(elId, values, options = {}) {
    const el = document.getElementById(elId);
    if (!el) return;
    const trace = {
      x: values,
      type: "histogram",
      marker: { color: options.color || PALETTE.teal, line: { color: "#FFFFFF", width: 0.8 } },
    };
    const layout = {
      ...BASE_LAYOUT,
      xaxis: { ...BASE_LAYOUT.xaxis, title: options.xTitle || "Value" },
      yaxis: { ...BASE_LAYOUT.yaxis, title: "Count" },
    };
    Plotly.newPlot(el, [trace], layout, PLOTLY_CONFIG);
  },

  boxPlot(elId, groups, options = {}) {
    const el = document.getElementById(elId);
    if (!el) return;
    const traces = groups.map((g, idx) => ({
      y: g.values,
      name: g.label,
      type: "box",
      marker: { color: SERIES_COLORS[idx % SERIES_COLORS.length] },
      boxmean: true,
    }));
    const layout = {
      ...BASE_LAYOUT,
      showlegend: false,
      yaxis: { ...BASE_LAYOUT.yaxis, title: options.yTitle || "Value" },
    };
    Plotly.newPlot(el, traces, layout, PLOTLY_CONFIG);
  },

  scatter(elId, x, y, groups = null, options = {}) {
    const el = document.getElementById(elId);
    if (!el) return;
    let traces = [];
    if (groups && Array.isArray(groups)) {
      const byGroup = {};
      groups.forEach((g, idx) => {
        if (!byGroup[g]) byGroup[g] = { x: [], y: [] };
        byGroup[g].x.push(x[idx]);
        byGroup[g].y.push(y[idx]);
      });
      traces = Object.entries(byGroup).map(([name, pts], idx) => ({
        x: pts.x,
        y: pts.y,
        mode: "markers",
        type: "scatter",
        name,
        marker: { size: 6, opacity: 0.7, color: SERIES_COLORS[idx % SERIES_COLORS.length] },
      }));
    } else {
      traces = [
        {
          x,
          y,
          mode: "markers",
          type: "scatter",
          marker: { size: 6, opacity: 0.7, color: PALETTE.copper },
        },
      ];
    }
    const layout = {
      ...BASE_LAYOUT,
      xaxis: { ...BASE_LAYOUT.xaxis, title: options.xTitle || "" },
      yaxis: { ...BASE_LAYOUT.yaxis, title: options.yTitle || "" },
      legend: { orientation: "h", y: -0.2 },
    };
    Plotly.newPlot(el, traces, layout, PLOTLY_CONFIG);
  },

  leafletMap(elId, mapData) {
    const el = document.getElementById(elId);
    if (!el) return null;
    el.innerHTML = "";
    const map = L.map(el).setView([mapData.center_lat, mapData.center_lon], 11);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);

    const bounds = [];
    mapData.points.forEach((pt) => {
      const color = severityColor(pt.bucket);
      const marker = L.circleMarker([pt.lat, pt.lon], {
        radius: pt.bucket === "fatal" ? 6 : 4.5,
        color,
        fillColor: color,
        fillOpacity: 0.72,
        weight: 1,
      }).addTo(map);
      marker.bindPopup(
        `<strong>${escapeHtml(pt.location)}</strong><br/>Severity: ${escapeHtml(pt.severity)}`
      );
      bounds.push([pt.lat, pt.lon]);
    });

    if (bounds.length > 1) {
      map.fitBounds(bounds, { padding: [24, 24] });
    }
    return map;
  },
};
