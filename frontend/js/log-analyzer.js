
(() => {
  "use strict";

  // ==========================================
  // RECALLOPS AI - LOG ANALYZER
  // Advanced Log Intelligence v2.2
  // ==========================================

  const MAX_BYTES = 2 * 1024 * 1024;
  const $ = id => document.getElementById(id);

  let activeLevel = "all";
  let activeService = "all";
  let searchTerm = "";
  let expandedContextNumber = null;
  let entries = [];
  let selectedFile = null;

  // ==========================================
  // 1. SAFE UTILITIES
  // ==========================================

  function setText(id, value) {
    const element = $(id);
    if (element) element.textContent = value;
  }

  function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    })[char]);
  }

  function notify(message) {
    const region = $("toastRegion");

    if (!region) {
      console.log("[RecallOps]", message);
      return;
    }

    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;

    region.appendChild(toast);

    window.setTimeout(() => toast.remove(), 3600);
  }

  // ==========================================
  // 2. LOG SEVERITY DETECTION
  // ==========================================

  function detectLevel(value) {
    const match = String(value || "").match(
      /\b(CRITICAL|FATAL|ERROR|ERR|WARNING|WARN|INFO|DEBUG|TRACE)\b/i
    );

    if (!match) return "other";

    const level = match[1].toLowerCase();

    if (["critical", "fatal", "error", "err"].includes(level)) {
      return "error";
    }

    if (["warning", "warn"].includes(level)) {
      return "warn";
    }

    if (level === "info") {
      return "info";
    }

    return "other";
  }

  // ==========================================
  // 3. TIMESTAMP NORMALIZATION
  // ==========================================

  function normalizeTimestamp(value) {
    if (value === undefined || value === null || value === "") {
      return "Not provided";
    }

    if (typeof value === "number") {
      const date = new Date(value);

      return Number.isNaN(date.getTime())
        ? String(value)
        : date.toISOString();
    }

    return String(value).trim();
  }

  // ==========================================
  // 4. JSON LOG PARSER
  // ==========================================

  function parseJsonEntry(line, index) {
    try {
      const data = JSON.parse(line);

      if (
        !data ||
        typeof data !== "object" ||
        Array.isArray(data)
      ) {
        return null;
      }

      const levelValue =
        data.level ??
        data.severity ??
        data.log_level ??
        data.status ??
        "";

      const messageValue =
        data.message ??
        data.msg ??
        data.event ??
        data.description ??
        line;

      const serviceValue =
        data.service ??
        data.service_name ??
        data.logger ??
        data.source ??
        data.component ??
        "Unknown service";

      return {
        number: index + 1,

        timestamp: normalizeTimestamp(
          data.timestamp ??
          data.time ??
          data["@timestamp"] ??
          data.datetime
        ),

        level: detectLevel(levelValue || messageValue),

        service: String(serviceValue),

        message: typeof messageValue === "string"
          ? messageValue
          : JSON.stringify(messageValue),

        format: "json"
      };

    } catch {
      return null;
    }
  }

  // ==========================================
  // 5. TEXT LOG PARSER
  // ==========================================

  function parseTextEntry(line, index) {
    let remaining = line.trim();
    let timestamp = "Not provided";

    // Extract timestamp
    const timestampMatch = remaining.match(
      /^\[?(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\]?\s*/
    );

    if (timestampMatch) {
      timestamp = timestampMatch[1];
      remaining = remaining.slice(timestampMatch[0].length);
    }

    // Extract bracket timestamp
    if (timestamp === "Not provided") {
      const bracketTimestamp = remaining.match(
        /^\[([^\]]+)\]\s*/
      );

      if (bracketTimestamp) {
        timestamp = bracketTimestamp[1];
        remaining = remaining.slice(bracketTimestamp[0].length);
      }
    }

    // Extract severity
    let level = detectLevel(remaining);

    const levelMatch = remaining.match(
      /^(?:\[[^\]]+\]\s*)?(CRITICAL|FATAL|ERROR|ERR|WARNING|WARN|INFO|DEBUG|TRACE)\b\s*/i
    );

    if (levelMatch) {
      level = detectLevel(levelMatch[1]);
      remaining = remaining.slice(levelMatch[0].length);
    }

    // Extract service name
    let service = "Unknown service";

    const bracketService = remaining.match(
      /^\[([^\]]+)\]\s*/
    );

    if (bracketService) {
      service = bracketService[1];
      remaining = remaining.slice(bracketService[0].length);

    } else {
      const colonService = remaining.match(
        /^([A-Za-z][\w.-]{1,50}):\s+/
      );

      if (colonService) {
        service = colonService[1];
        remaining = remaining.slice(colonService[0].length);

      } else {
        const tokenService = remaining.match(
          /^([a-z][a-z0-9_-]{2,35})\s+(?=[a-z])/i
        );

        if (
          tokenService &&
          /[-_]/.test(tokenService[1])
        ) {
          service = tokenService[1];
          remaining = remaining.slice(tokenService[0].length);
        }
      }
    }

    return {
      number: index + 1,
      timestamp,
      level,
      service,
      message: remaining || line.trim(),
      format: "text"
    };
  }

  // ==========================================
  // 6. MAIN LOG PARSER
  // ==========================================

  function parseLogEntry(line, index) {
    return (
      parseJsonEntry(line, index) ||
      parseTextEntry(line, index)
    );
  }

  function parseEntries() {
    const input = $("logInput");

    if (!input) return;

    const lines = input.value
      .split(/\r?\n/)
      .filter(line => line.trim());

    entries = lines.map((line, index) =>
      parseLogEntry(line, index)
    );

    expandedContextNumber = null;

    updateServiceFilter();
    renderPreview();
  }

  // ==========================================
  // 7. SERVICE FILTER
  // ==========================================

  function updateServiceFilter() {
    const select = $("serviceFilter");

    if (!select) return;

    const previousValue = activeService;

    const services = [
      ...new Set(
        entries
          .map(entry => entry.service)
          .filter(service =>
            service &&
            service !== "Unknown service"
          )
      )
    ].sort();

    select.innerHTML =
      '<option value="all">All services</option>';

    services.forEach(service => {
      const option = document.createElement("option");

      option.value = service;
      option.textContent = service;

      select.appendChild(option);
    });

    if (
      previousValue !== "all" &&
      services.includes(previousValue)
    ) {
      select.value = previousValue;
    } else {
      activeService = "all";
      select.value = "all";
    }
  }

  // ==========================================
  // 8. ADVANCED FILTERING
  // ==========================================

  function getFilteredEntries() {
    return entries.filter(entry => {

      const matchesLevel =
        activeLevel === "all" ||
        entry.level === activeLevel;

      const matchesService =
        activeService === "all" ||
        entry.service === activeService;

      const searchableText = [
        entry.timestamp,
        entry.service,
        entry.message,
        entry.level
      ].join(" ").toLowerCase();

      const matchesSearch =
        !searchTerm ||
        searchableText.includes(searchTerm);

      return (
        matchesLevel &&
        matchesService &&
        matchesSearch
      );
    });
  }

  // ==========================================
  // 9. LOG STREAM RENDERING
  // ==========================================

  function renderPreview() {
    const stream = $("logStream");

    if (!stream) {
      console.error(
        "RecallOps: logStream element not found in HTML."
      );
      return;
    }

    const counts = {
      all: entries.length,

      error: entries.filter(
        entry => entry.level === "error"
      ).length,

      warn: entries.filter(
        entry => entry.level === "warn"
      ).length,

      info: entries.filter(
        entry => entry.level === "info"
      ).length
    };

    // Severity counters
    setText("countAll", counts.all);
    setText("countError", counts.error);
    setText("countWarn", counts.warn);
    setText("countInfo", counts.info);

    // Overview statistics
    setText("totalLines", entries.length);
    setText("summaryErrors", counts.error);
    setText("summaryWarnings", counts.warn);
    setText("summaryInfo", counts.info);

    setText(
      "lineCount",
      `${entries.length} ${entries.length === 1 ? "line" : "lines"}`
    );

    // Readiness indicator
    const score = entries.length
      ? Math.min(100, Math.round(entries.length / 20 * 100))
      : 0;

    setText("readinessValue", `${score}%`);

    const ring = $("readinessRing");

    if (ring) {
      ring.style.setProperty(
        "--progress",
        `${score * 3.6}deg`
      );
    }

    setText(
      "readinessNote",
      entries.length
        ? "Content loaded. Review the parsed stream before submitting."
        : "Add log content to prepare an analysis."
    );

    // Active severity tab
    document.querySelectorAll(".filter-tab").forEach(button => {
      button.classList.toggle(
        "active",
        button.dataset.level === activeLevel
      );
    });

    // Get matching entries
    let visible = getFilteredEntries();

    let contextMode = false;

    // ========================================
    // ERROR CONTEXT VIEW
    // ========================================

    if (expandedContextNumber !== null) {
      const index = entries.findIndex(
        entry => entry.number === expandedContextNumber
      );

      if (index !== -1) {
        visible = entries.slice(
          Math.max(0, index - 2),
          Math.min(entries.length, index + 3)
        );

        contextMode = true;

        const contextStatus = $("contextStatus");

        if (contextStatus) {
          contextStatus.hidden = false;
        }

        setText(
          "contextStatusText",
          `Showing context around log entry #${expandedContextNumber}`
        );

      } else {
        expandedContextNumber = null;
      }
    }

    if (!contextMode) {
      const contextStatus = $("contextStatus");

      if (contextStatus) {
        contextStatus.hidden = true;
      }
    }

    setText(
      "streamCount",
      `${visible.length} ${visible.length === 1 ? "entry" : "entries"}`
    );

    // ========================================
    // EMPTY STATE
    // ========================================

    if (!visible.length) {
      stream.innerHTML = `
        <div class="stream-empty">
          <span>âŒ</span>
          <b>No matching entries</b>
          <p>Try changing your search or filters.</p>
        </div>
      `;

      return;
    }

    // ========================================
    // RENDER LOG ENTRIES
    // ========================================

    stream.innerHTML = visible
      .slice(0, 250)
      .map(entry => `
        <div class="log-entry ${
          entry.level === "error" ? "error-highlight" : ""
        }">

          <span class="log-line-number">
            ${entry.number}
          </span>

          <span class="log-level ${entry.level}">
            ${entry.level === "other"
              ? "LOG"
              : entry.level.toUpperCase()}
          </span>

          <span class="log-timestamp">
            ${escapeHTML(entry.timestamp)}
          </span>

          <span class="log-message">
            <span class="log-service">
              ${escapeHTML(entry.service)}
            </span>
            ${escapeHTML(entry.message)}
          </span>

          ${
            entry.level === "error"
              ? `
                <button
                  class="context-button"
                  type="button"
                  data-context="${entry.number}">
                  Context
                </button>
              `
              : ""
          }

        </div>
      `)
      .join("");

    if (visible.length > 250) {
      stream.insertAdjacentHTML(
        "beforeend",
        '<div class="stream-limit">Showing first 250 entries.</div>'
      );
    }
  }

  // ==========================================
  // 10. CSV EXPORT
  // ==========================================

  function exportFilteredLogs() {
    const filtered = getFilteredEntries();

    if (!filtered.length) {
      notify("No log entries available to export.");
      return;
    }

    const headers = [
      "Line",
      "Timestamp",
      "Severity",
      "Service",
      "Message"
    ];

    const rows = filtered.map(entry => [
      entry.number,
      entry.timestamp,
      entry.level,
      entry.service,
      entry.message
    ]);

    const csv = [headers, ...rows]
      .map(row =>
        row.map(value => {
          let safe = String(value ?? "");

          // Prevent spreadsheet formula execution
          if (/^[\s]*[=+\-@]/.test(safe)) {
            safe = "'" + safe;
          }

          return `"${safe.replace(/"/g, '""')}"`;
        }).join(",")
      )
      .join("\r\n");

    const blob = new Blob(
      ["\uFEFF" + csv],
      { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "recallops-filtered-logs.csv";

    document.body.appendChild(link);
    link.click();
    link.remove();

    URL.revokeObjectURL(url);

    notify(`${filtered.length} log entries exported.`);
  }

  // ==========================================
  // 11. FILE UPLOAD
  // ==========================================

  function loadFile(file) {
    if (!file) return;

    const allowed =
      /\.(log|txt|json|csv)$/i.test(file.name);

    if (!allowed) {
      notify("Choose a .log, .txt, .json or .csv file.");
      return;
    }

    if (file.size > MAX_BYTES) {
      notify("File exceeds the 2 MB upload limit.");
      return;
    }

    selectedFile = file;

    const reader = new FileReader();

    reader.onload = () => {
      const input = $("logInput");

      if (!input) return;

      input.value = String(reader.result || "");

      setText("fileName", file.name);

      setText(
        "fileDetails",
        `${(file.size / 1024).toFixed(1)} KB Â· Loaded locally`
      );

      const fileMeta = $("fileMeta");

      if (fileMeta) {
        fileMeta.hidden = false;
      }

      parseEntries();

      notify("Log file loaded successfully.");
    };

    reader.onerror = () => {
      notify("The selected file could not be read.");
    };

    reader.readAsText(file);
  }

  // ==========================================
  // 12. SAMPLE LOGS
  // ==========================================

  function loadSampleLogs() {
    const input = $("logInput");

    if (!input) return;

    input.value = [
      "2026-12-17T10:00:01Z INFO [api-gateway] Application started",
      "2026-12-17T10:00:05Z WARN [database-service] Connection pool at 85%",
      "2026-12-17T10:00:10Z ERROR [payment-service] Payment transaction failed",
      "2026-12-17T10:00:15Z ERROR [authentication-service] Token validation failed",
      "2026-12-17T10:00:20Z INFO [api-gateway] Recovery initiated",
      "2026-12-17T10:00:25Z CRITICAL [database-service] Database unavailable",
      "2026-12-17T10:00:30Z INFO [api-gateway] Health check completed"
    ].join("\n");

    const fileMeta = $("fileMeta");

    if (fileMeta) {
      fileMeta.hidden = true;
    }

    const fileInput = $("logFile");

    if (fileInput) {
      fileInput.value = "";
    }

    selectedFile = null;

    parseEntries();

    notify("Sample log data loaded.");
  }

  // ==========================================
  // 13. BACKEND ANALYSIS RESULTS
  // ==========================================

  function renderAnalysis(response) {
    const target = $("analysisFields");
    if (!target) return;

    const result = response?.analysis || response?.prediction || response || {};
    const prediction = response?.prediction || {};
    const analysis = response?.analysis || {};

    const fields = [
      ["Incident", result.incident_title || result.title || response?.incident_title],
      ["Category", result.category || prediction.category],
      ["Severity", result.severity || prediction.severity],
      ["Summary", result.summary || analysis.summary],
      ["Probable root cause", result.probable_root_cause || result.root_cause || analysis.probable_root_cause || analysis.root_cause],
      ["Recommended action", result.recommended_action || result.recommendation || analysis.recommended_action || analysis.recommendation],
      ["Confidence", prediction.confidence ?? result.confidence],
      ["Prediction", prediction.prediction || prediction.label]
    ].filter(([, value]) =>
      value !== undefined && value !== null && String(value).trim()
    );

    target.innerHTML = "";

    if (!fields.length) {
      const card = document.createElement("pre");
      card.className = "analysis-field";
      card.textContent = JSON.stringify(response, null, 2);
      target.appendChild(card);
    } else {
      fields.forEach(([label, value]) => {
        const card = document.createElement("article");
        card.className = "analysis-field";

        const heading = document.createElement("small");
        heading.textContent = label;

        const content = document.createElement("p");
        content.textContent = typeof value === "string"
          ? value
          : JSON.stringify(value, null, 2);

        card.append(heading, content);
        target.appendChild(card);
      });
    }

    const placeholder = $("analysisPlaceholder");
    if (placeholder) placeholder.hidden = true;
    target.hidden = false;
  }

  // ==========================================
  // 14. FLASK API INTEGRATION
  // ==========================================


  async function loadIncidentOptions() {
    const select = $("logIncidentSelect");
    if (!select) return;

    const previousValue = select.value;
    select.innerHTML = '<option value="">Loading incidents...</option>';

    try {
      const data = await window.RecallOpsAPI.get("/api/incidents/");
      const incidents = Array.isArray(data.incidents) ? data.incidents : [];

      select.innerHTML = '<option value="">Choose an incident...</option>';

      incidents.forEach(incident => {
        const option = document.createElement("option");
        option.value = incident.id;
        option.textContent =
          `${incident.title || "Untitled incident"} (${incident.severity || "medium"})`;
        select.appendChild(option);
      });

      if (!incidents.length) {
        select.innerHTML = '<option value="">No incidents available</option>';
      } else if (
        previousValue &&
        incidents.some(item => String(item.id) === previousValue)
      ) {
        select.value = previousValue;
      }
    } catch (error) {
      select.innerHTML = '<option value="">Unable to load incidents</option>';
      console.error("Incident loading failed:", error);
      setText("analysisHint", `Incident list unavailable: ${error.message}`);
    }
  }
  async function runAnalysis() {
    const input = $("logInput");
    const logs = input?.value.trim();
    const incidentId = $("logIncidentSelect")?.value;
    const button = $("runAnalysis");
    const hint = $("analysisHint");

    if (!logs) {
      notify("Add or upload log content before analysis.");
      input?.focus();
      return;
    }

    if (!incidentId) {
      notify("Choose an incident before running analysis.");
      $("logIncidentSelect")?.focus();
      return;
    }

    if (!window.RecallOpsAPI) {
      notify("API configuration unavailable. Check js/config.js.");
      return;
    }

    if (button) {
      button.disabled = true;
      button.classList.add("is-loading");
      button.innerHTML =
        '<span class="loading-spinner"></span> Analyzing logs...';
    }

    if (hint) {
      hint.textContent = "Submitting log evidence to the selected incident...";
    }

    try {
      const payload = await window.RecallOpsAPI.post(
        `/api/incidents/${encodeURIComponent(incidentId)}/analyze`,
        {
          error_log: logs,
          use_memory: $("useMemory")?.checked ?? false,
          metrics: null,
          metrics_history: null
        }
      );

      renderAnalysis(payload);

      setText(
        "analysisHint",
        "Analysis returned by the backend. Review findings before taking action."
      );

      notify("Analysis completed successfully.");
    } catch (error) {
      setText("analysisHint", `Analysis unavailable: ${error.message}`);
      notify(`Analysis failed: ${error.message}`);
      console.error("Analysis request failed:", error);
    } finally {
      if (button) {
        button.disabled = false;
        button.classList.remove("is-loading");
        button.innerHTML =
          '<span>✳</span> Analyze logs <span class="button-arrow">→</span>';
      }
    }
  }

  // ==========================================
  // 15. INITIALIZE EVENT LISTENERS
  // ==========================================

  function initialize() {

    // Load incidents from the backend
    loadIncidentOptions();

    // Log text input
    $("logInput")?.addEventListener("input", parseEntries);

    // File upload
    $("logFile")?.addEventListener("change", event => {
      loadFile(event.target.files?.[0]);
    });

    // Remove uploaded file
    $("removeFile")?.addEventListener("click", () => {
      selectedFile = null;

      const fileInput = $("logFile");

      if (fileInput) {
        fileInput.value = "";
      }

      const fileMeta = $("fileMeta");

      if (fileMeta) {
        fileMeta.hidden = true;
      }

      notify("File selection removed. Existing text was kept.");
    });

    // Load sample
    $("loadSample")?.addEventListener(
      "click",
      loadSampleLogs
    );

    // Severity filters
    document.querySelectorAll(".filter-tab").forEach(button => {
      button.addEventListener("click", () => {
        activeLevel = button.dataset.level || "all";
        expandedContextNumber = null;

        renderPreview();
      });
    });

    // Live keyword search
    $("logSearch")?.addEventListener("input", event => {
      searchTerm = event.target.value.trim().toLowerCase();

      expandedContextNumber = null;

      renderPreview();
    });

    // Service filter
    $("serviceFilter")?.addEventListener("change", event => {
      activeService = event.target.value;

      expandedContextNumber = null;

      renderPreview();
    });

    // Export CSV
    $("exportLogs")?.addEventListener(
      "click",
      exportFilteredLogs
    );

    // Error context
    $("logStream")?.addEventListener("click", event => {
      const button = event.target.closest("[data-context]");

      if (!button) return;

      expandedContextNumber = Number(button.dataset.context);

      renderPreview();
    });

    // Clear context
    $("clearContext")?.addEventListener("click", () => {
      expandedContextNumber = null;

      renderPreview();
    });

    // Drag and drop
    const dropzone = $("dropzone");

    if (dropzone) {
      ["dragenter", "dragover"].forEach(type => {
        dropzone.addEventListener(type, event => {
          event.preventDefault();
          dropzone.classList.add("drag-active");
        });
      });

      ["dragleave", "drop"].forEach(type => {
        dropzone.addEventListener(type, event => {
          event.preventDefault();
          dropzone.classList.remove("drag-active");
        });
      });

      dropzone.addEventListener("drop", event => {
        loadFile(event.dataTransfer.files?.[0]);
      });
    }

    // Flask analysis
    $("runAnalysis")?.addEventListener(
      "click",
      runAnalysis
    );

    // ========================================
    // API HEALTH CHECK
    // ========================================

    const apiStatus = $("apiStatus");

    if (apiStatus) {
      const apiBase = (
        window.RECALLOPS_CONFIG?.API_BASE_URL || ""
      ).replace(/\/$/, "");

      if (!apiBase) {
        apiStatus.textContent = "Offline";

      } else {
        apiStatus.textContent = "Checkingâ€¦";

        window.RecallOpsAPI.get("/api/health")
          .then(() => {
            apiStatus.textContent = "Online";
          })
          .catch(() => {
            apiStatus.textContent = "Offline";
          });
      }
    }

    // Initial rendering
    parseEntries();

    console.log(
      "RecallOps AI Log Analyzer initialized successfully."
    );
  }

  // ==========================================
  // 16. START APPLICATION
  // ==========================================

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded",
      initialize,
      { once: true }
    );
  } else {
    initialize();
  }

})();

