/* Global filter state management and dynamic filter bar rendering. */

const FilterState = {
  values: {
    year: "",
    location: "",
    severity: "",
    weather: "",
    road_condition: "",
    vehicle_type: "",
    day_of_week: "",
    time_period: "",
  },
  options: {},
  onChangeCallback: null,

  getActiveParams() {
    const active = {};
    Object.entries(this.values).forEach(([k, v]) => {
      if (v) active[k] = v;
    });
    return active;
  },

  reset() {
    Object.keys(this.values).forEach((k) => {
      this.values[k] = "";
    });
    this.render();
    this.updateExportLinks();
    if (this.onChangeCallback) this.onChangeCallback();
  },

  setOptions(options) {
    this.options = options || {};
    this.render();
  },

  updateExportLinks() {
    const qs = ApiClient.buildQuery(this.getActiveParams());
    const filteredBtn = document.getElementById("export-filtered-btn");
    const summaryBtn = document.getElementById("export-summary-btn");
    if (filteredBtn) filteredBtn.href = `/api/data/export/filtered${qs}`;
    if (summaryBtn) summaryBtn.href = `/api/data/export/summary${qs}`;
  },

  render() {
    const bar = document.getElementById("filter-bar");
    const container = document.getElementById("filter-controls");
    const statusEl = document.getElementById("filter-status");
    if (!bar || !container) return;

    const defs = [
      { key: "year", label: "Year", optKey: "years" },
      { key: "location", label: "Location", optKey: "locations" },
      { key: "severity", label: "Severity", optKey: "severities" },
      { key: "weather", label: "Weather", optKey: "weathers" },
      { key: "road_condition", label: "Road Condition", optKey: "road_conditions" },
      { key: "vehicle_type", label: "Vehicle Type", optKey: "vehicle_types" },
      { key: "day_of_week", label: "Day of Week", optKey: "days_of_week" },
      { key: "time_period", label: "Time Period", optKey: "time_periods" },
    ];

    const availableDefs = defs.filter(
      (d) => Array.isArray(this.options[d.optKey]) && this.options[d.optKey].length > 0
    );

    if (availableDefs.length === 0) {
      bar.hidden = true;
      return;
    }

    bar.hidden = false;
    container.innerHTML = "";

    availableDefs.forEach((def) => {
      const wrap = document.createElement("div");
      wrap.className = "filter-field";

      const label = document.createElement("label");
      label.setAttribute("for", `flt-${def.key}`);
      label.textContent = def.label;

      const select = document.createElement("select");
      select.id = `flt-${def.key}`;

      const allOpt = document.createElement("option");
      allOpt.value = "";
      allOpt.textContent = "All";
      select.appendChild(allOpt);

      this.options[def.optKey].forEach((val) => {
        const opt = document.createElement("option");
        opt.value = String(val);
        opt.textContent = String(val);
        if (this.values[def.key] === String(val)) opt.selected = true;
        select.appendChild(opt);
      });

      select.addEventListener("change", (e) => {
        this.values[def.key] = e.target.value;
        this.updateStatus();
        this.updateExportLinks();
        if (this.onChangeCallback) this.onChangeCallback();
      });

      wrap.appendChild(label);
      wrap.appendChild(select);
      container.appendChild(wrap);
    });

    this.updateStatus();
    this.updateExportLinks();
  },

  updateStatus() {
    const statusEl = document.getElementById("filter-status");
    if (!statusEl) return;
    const count = Object.values(this.values).filter(Boolean).length;
    statusEl.textContent = count > 0 ? `${count} active` : "Showing all records";
  },
};
