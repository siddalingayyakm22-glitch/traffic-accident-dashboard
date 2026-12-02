/* Application router, navigation, and dataset lifecycle controller. */

const PAGE_META = {
  overview: { title: "Overview", question: "What is happening across the recorded traffic accident dataset?" },
  time: { title: "Time Analysis", question: "When are accidents occurring across years, months, days, and hours?" },
  location: { title: "Location Analysis", question: "Where are accidents and severe incidents concentrated?" },
  severity: { title: "Severity Analysis", question: "How serious are the recorded accidents across conditions?" },
  conditions: { title: "Environmental & Road Conditions", question: "Under what weather and road surface conditions do accidents occur?" },
  vehicles: { title: "Vehicle Analysis", question: "Which vehicle types and counts are involved in recorded incidents?" },
  demographics: { title: "Demographic Analysis", question: "What driver age, gender, and experience patterns exist?" },
  hotspots: { title: "Hotspots & Relationships", question: "Where are statistically dense concentrations and variable correlations?" },
  ml: { title: "Machine Learning", question: "Can available features predict accident severity?" },
  quality: { title: "Data Quality", question: "Can we trust the data? Completeness, types, and cleaning log." },
  dataset: { title: "Dataset & Upload", question: "Upload CSV/Excel files and inspect or search individual records." },
};

const App = {
  currentPage: "overview",
  isLoaded: false,

  async init() {
    this.bindNav();
    this.bindMobileMenu();
    this.bindFilterReset();

    FilterState.onChangeCallback = () => {
      if (this.currentPage !== "ml" && this.currentPage !== "quality") {
        this.renderCurrentPage();
      }
    };

    await this.refreshDatasetState();
    await this.navigate(this.isLoaded ? "overview" : "dataset");
  },

  bindNav() {
    document.querySelectorAll(".nav-item[data-page]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.navigate(btn.dataset.page);
        document.getElementById("sidebar")?.classList.remove("open");
      });
    });

    document.getElementById("quick-upload-btn")?.addEventListener("click", () => {
      this.navigate("dataset");
    });
  },

  bindMobileMenu() {
    const toggle = document.getElementById("menu-toggle");
    const sidebar = document.getElementById("sidebar");
    if (!toggle || !sidebar) return;
    toggle.addEventListener("click", () => {
      const isOpen = sidebar.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(isOpen));
    });
  },

  bindFilterReset() {
    document.getElementById("reset-filters-btn")?.addEventListener("click", () => {
      FilterState.reset();
    });
  },

  async refreshDatasetState() {
    try {
      const status = await ApiClient.get("/api/data/status");
      this.isLoaded = Boolean(status.loaded);
      const badge = document.getElementById("dataset-badge");
      if (badge) {
        badge.textContent = status.loaded
          ? `${status.filename} (${status.rows.toLocaleString()} rows)`
          : "No dataset loaded";
      }
      if (status.loaded) {
        const flt = await ApiClient.get("/api/data/filters");
        FilterState.setOptions(flt.options || {});
      } else {
        FilterState.setOptions({});
      }
    } catch {
      this.isLoaded = false;
    }
  },

  async navigate(page) {
    if (!PAGE_META[page]) page = "overview";
    this.currentPage = page;

    document.querySelectorAll(".nav-item[data-page]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.page === page);
    });

    const meta = PAGE_META[page];
    document.getElementById("page-title").textContent = meta.title;
    document.getElementById("page-question").textContent = meta.question;

    // Hide global filter bar on pages that inspect whole-dataset metadata or ML training
    const filterBar = document.getElementById("filter-bar");
    if (filterBar) {
      const hasOptions = Object.keys(FilterState.options || {}).length > 0;
      filterBar.hidden = !this.isLoaded || !hasOptions || page === "ml" || page === "quality";
    }

    await this.renderCurrentPage();
  },

  async renderCurrentPage() {
    const container = document.getElementById("page-container");
    if (!container) return;

    if (!this.isLoaded && this.currentPage !== "dataset") {
      Pages.renderNoDataset(container);
      return;
    }

    container.innerHTML = `<div class="loading-text">Loading analysis...</div>`;
    const params = FilterState.getActiveParams();

    try {
      if (this.currentPage === "dataset") {
        await Pages.dataset(container, params, this.isLoaded);
      } else if (Pages[this.currentPage]) {
        await Pages[this.currentPage](container, params);
      }
    } catch (err) {
      container.innerHTML = `<div class="notice error">${escapeHtml(err.message)}</div>`;
    }
  },
};

document.addEventListener("DOMContentLoaded", () => App.init());
