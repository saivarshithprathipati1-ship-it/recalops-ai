(() => {
  document.addEventListener("DOMContentLoaded", () => {
    const menu = document.getElementById("menuToggle");
    if (menu) menu.addEventListener("click", () => document.getElementById("sidebar").classList.toggle("open"));
    const apiInput = document.getElementById("apiBase");
    if (!apiInput) return;
    apiInput.value = window.RECALLOPS_CONFIG?.API_BASE_URL || "";
    document.getElementById("saveApi").addEventListener("click", () => {
      const value = apiInput.value.trim().replace(/\/$/, "");
      if (!/^https?:\/\//i.test(value)) {
        document.getElementById("apiFeedback").textContent = "Enter a valid http:// or https:// API origin.";
        return;
      }
      document.getElementById("apiFeedback").textContent = "For a persistent change, update API_BASE_URL in frontend/js/config.js to: " + value;
      const toast = document.createElement("div");
      toast.className = "toast success"; toast.textContent = "Copy this URL into js/config.js to persist the setting.";
      document.getElementById("toastRegion").appendChild(toast);
      setTimeout(() => toast.remove(), 3500);
    });
    document.getElementById("testApi").addEventListener("click", async () => {
      const output = document.getElementById("apiFeedback");
      output.textContent = "Checking /api/health…";
      try {
        const response = await fetch(apiInput.value.replace(/\/$/, "") + "/api/health");
        if (!response.ok) throw new Error("HTTP " + response.status);
        output.textContent = "Health endpoint responded successfully.";
      } catch (error) {
        output.textContent = "Connection failed: " + error.message + ". Start the Flask API and check its CORS configuration.";
      }
    });
  });
})();