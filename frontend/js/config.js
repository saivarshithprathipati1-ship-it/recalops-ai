(() => {
  "use strict";
  const read = (key, fallback) => { try { return localStorage.getItem(key) ?? fallback; } catch (_) { return fallback; } };
  const fallback = "http://127.0.0.1:5000";
  const raw = String(read("recallops_api_base_url", fallback)).trim().replace(/\/+$/, "");
  const base = /^https?:\/\/[^/]+(?::\d+)?(?:\/.*)?$/i.test(raw) ? raw : fallback;
  const timeout = Math.max(3000, Math.min(120000, Number(read("recallops_request_timeout", "30000")) || 30000));
  window.RECALLOPS_CONFIG = Object.freeze({ API_BASE_URL: base, REQUEST_TIMEOUT_MS: timeout });
  window.RecallOpsAPI = Object.freeze({
    async request(path, options = {}) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeout);
      const headers = { Accept: "application/json", ...(options.headers || {}) };
      if (options.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
      try {
        const response = await fetch(`${base}${path.startsWith("/") ? path : `/${path}`}`, {
          ...options, headers, signal: options.signal || controller.signal
        });
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(payload.error || payload.message || `HTTP ${response.status}`);
        return payload;
      } catch (error) {
        if (error.name === "AbortError") throw new Error("Request timed out. Check the Flask server.");
        if (error instanceof TypeError) throw new Error("Cannot reach the API. Check Flask, API URL and backend CORS configuration.");
        throw error;
      } finally { clearTimeout(timer); }
    },
    get(path) { return this.request(path); },
    post(path, body) { return this.request(path, { method: "POST", body: JSON.stringify(body) }); },
    put(path, body) { return this.request(path, { method: "PUT", body: JSON.stringify(body) }); },
    delete(path) { return this.request(path, { method: "DELETE" }); }
  });
})();
