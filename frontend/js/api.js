/* Clean REST API client with consistent error handling. */

const ApiClient = {
  buildQuery(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== null && v !== undefined && String(v).trim() !== "") {
        qs.set(k, String(v));
      }
    });
    const str = qs.toString();
    return str ? `?${str}` : "";
  },

  async get(url, params = {}) {
    const fullUrl = url + this.buildQuery(params);
    const resp = await fetch(fullUrl);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.detail || `Request failed (${resp.status})`);
    }
    return data;
  },

  async postJson(url, body = {}) {
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.detail || `Request failed (${resp.status})`);
    }
    return data;
  },

  async uploadFile(url, file) {
    const formData = new FormData();
    formData.append("file", file);
    const resp = await fetch(url, {
      method: "POST",
      body: formData,
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.detail || `Upload failed (${resp.status})`);
    }
    return data;
  },
};
