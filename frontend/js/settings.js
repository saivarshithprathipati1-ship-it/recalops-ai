
(() => {
  "use strict";

  const KEYS = {
    api: "recallops_api_base_url",
    preferences: "recallops_settings_preferences",
    timeout: "recallops_request_timeout"
  };

  const DEFAULT_API = "http://127.0.0.1:5000";
  const $ = id => document.getElementById(id);

  function normalizeUrl(value) {
    return value.trim().replace(/\/+$/, "");
  }

  function validUrl(value) {
    try {
      const url = new URL(value);
      return ["http:", "https:"].includes(url.protocol);
    } catch {
      return false;
    }
  }

  function feedback(id, message, type = "info") {
    const element = $(id);
    element.textContent = message;
    element.className = `settings-feedback ${type}`;
  }

  function toast(message) {
    const region = $("toastRegion");
    const item = document.createElement("div");
    item.className = "toast";
    item.textContent = message;
    region.appendChild(item);
    window.setTimeout(() => item.remove(), 3000);
  }

  function getApiUrl() {
    return normalizeUrl(localStorage.getItem(KEYS.api) || DEFAULT_API);
  }

  function updateConnectionDisplay(status, type = "neutral") {
    $("connectionBadge").textContent = status;
    $("connectionBadge").className = `settings-status ${type}`;
    $("overviewApiStatus").textContent = status;
    $("sidebarApiStatus").textContent = status;
  }

  function loadSettings() {
    $("apiBase").value = getApiUrl();
    $("currentApiUrl").textContent = getApiUrl();

    const savedPreferences = JSON.parse(
      localStorage.getItem(KEYS.preferences) || "{}"
    );

    $("autoHealth").checked = savedPreferences.autoHealth !== false;
    $("showDemo").checked = savedPreferences.showDemo !== false;
    $("confirmReset").checked = savedPreferences.confirmReset !== false;

    $("requestTimeout").value =
      localStorage.getItem(KEYS.timeout) || "30000";

    updateConnectionDisplay("Not tested", "neutral");
  }

  function saveApi() {
    const url = normalizeUrl($("apiBase").value);

    if (!url || !validUrl(url)) {
      feedback("apiFeedback", "Enter a valid HTTP or HTTPS API URL.", "error");
      $("apiBase").focus();
      return;
    }

    localStorage.setItem(KEYS.api, url);
    $("apiBase").value = url;
    $("currentApiUrl").textContent = url;

    updateConnectionDisplay("Saved · Not tested", "neutral");
    feedback(
      "apiFeedback",
      "API URL saved in this browser. Test the connection to verify the backend.",
      "success"
    );
    toast("API connection settings saved.");
  }

  async function testApi() {
    const url = normalizeUrl($("apiBase").value);

    if (!url || !validUrl(url)) {
      feedback("apiFeedback", "Enter a valid HTTP or HTTPS API URL first.", "error");
      return;
    }

    const button = $("testApi");
    button.disabled = true;
    button.textContent = "Testing...";
    feedback("apiFeedback", "Connecting to the backend health endpoint...", "info");
    updateConnectionDisplay("Testing...", "neutral");

    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 10000);

    try {
      const response = await fetch(`${url}/api/health`, {
        method: "GET",
        headers: { Accept: "application/json" },
        signal: controller.signal
      });

      if (!response.ok) {
        throw new Error(`Backend returned HTTP ${response.status}`);
      }

      let result = {};
      try {
        result = await response.json();
      } catch {
        // A successful non-JSON health response is still a successful HTTP check.
      }

      const message =
        result.message ||
        result.status ||
        "Health endpoint responded successfully.";

      updateConnectionDisplay("Connected", "connected");
      $("currentApiUrl").textContent = url;
      $("lastChecked").textContent = `Last checked: ${new Date().toLocaleTimeString()}`;

      feedback(
        "apiFeedback",
        `Connection successful. ${message}`,
        "success"
      );

      localStorage.setItem(KEYS.api, url);
      toast("Backend health check successful.");
    } catch (error) {
      const message = error.name === "AbortError"
        ? "Connection timed out after 10 seconds."
        : error.message === "Failed to fetch"
          ? "Could not reach the backend. Check that Flask is running and CORS is configured."
          : error.message;

      updateConnectionDisplay("Offline", "offline");
      $("lastChecked").textContent = `Last checked: ${new Date().toLocaleTimeString()}`;
      feedback("apiFeedback", message, "error");
      toast("Backend connection test failed.");
    } finally {
      window.clearTimeout(timeout);
      button.disabled = false;
      button.textContent = "↻ Test connection";
    }
  }

  function resetApi() {
    const confirm = $("confirmReset").checked;

    if (confirm && !window.confirm("Reset the API URL to the default local address?")) {
      return;
    }

    localStorage.removeItem(KEYS.api);
    $("apiBase").value = DEFAULT_API;
    $("currentApiUrl").textContent = DEFAULT_API;

    updateConnectionDisplay("Not tested", "neutral");
    feedback("apiFeedback", "API URL restored to the default local address.", "success");
    toast("Default API URL restored.");
  }

  function savePreferences() {
    const preferences = {
      autoHealth: $("autoHealth").checked,
      showDemo: $("showDemo").checked,
      confirmReset: $("confirmReset").checked
    };

    localStorage.setItem(KEYS.preferences, JSON.stringify(preferences));

    feedback(
      "preferencesFeedback",
      "Your workspace preferences have been saved in this browser.",
      "success"
    );
    toast("Preferences saved.");
  }

  function saveTimeout() {
    const value = $("requestTimeout").value;

    localStorage.setItem(KEYS.timeout, value);

    feedback(
      "timeoutFeedback",
      `Request timeout saved: ${Number(value) / 1000} seconds. Existing API scripts must read this setting to apply it.`,
      "success"
    );
    toast("Request timeout saved.");
  }

  function clearSettings() {
    if (
      $("confirmReset").checked &&
      !window.confirm("Clear all saved RecallOps AI browser settings?")
    ) {
      return;
    }

    Object.values(KEYS).forEach(key => localStorage.removeItem(key));

    loadSettings();

    feedback(
      "clearFeedback",
      "Saved settings cleared. Default values have been restored.",
      "success"
    );

    feedback(
      "apiFeedback",
      "Default API URL restored. Test the connection to check backend availability.",
      "info"
    );

    toast("Browser settings cleared.");
  }

  function initialize() {
    loadSettings();

    $("saveApi").addEventListener("click", saveApi);
    $("testApi").addEventListener("click", testApi);
    $("resetApi").addEventListener("click", resetApi);
    $("savePreferences").addEventListener("click", savePreferences);
    $("saveTimeout").addEventListener("click", saveTimeout);
    $("clearSettings").addEventListener("click", clearSettings);

    $("apiBase").addEventListener("input", () => {
      updateConnectionDisplay("Unsaved changes", "neutral");
    });

    $("menuToggle")?.addEventListener("click", () => {
      $("sidebar")?.classList.toggle("open");
    });

    const preferences = JSON.parse(
      localStorage.getItem(KEYS.preferences) || "{}"
    );

    if (preferences.autoHealth !== false) {
      testApi();
    }
  }

  document.addEventListener("DOMContentLoaded", initialize);
})();
