
(() => {
  "use strict";

  /* ==========================================
     RECALLOPS AI - COMMAND CENTER
     Frontend dashboard controller
  ========================================== */

  const API_BASE = (
    window.RECALLOPS_CONFIG?.API_BASE_URL || ""
  ).replace(/\/$/, "");

  const DEMO_INCIDENTS = [
    {
      id: "INC-1048",
      title: "PostgreSQL connection pool exhausted",
      service: "Database",
      severity: "critical",
      status: "Investigating",
      updated: "2 min ago"
    },
    {
      id: "INC-1047",
      title: "Elevated API response latency",
      service: "API Gateway",
      severity: "high",
      status: "Investigating",
      updated: "14 min ago"
    },
    {
      id: "INC-1046",
      title: "Worker memory threshold exceeded",
      service: "Job Worker",
      severity: "medium",
      status: "Resolved",
      updated: "38 min ago"
    },
    {
      id: "INC-1045",
      title: "Authentication token validation errors",
      service: "Auth Service",
      severity: "high",
      status: "Resolved",
      updated: "1 hr ago"
    },
    {
      id: "INC-1044",
      title: "Storage capacity approaching limit",
      service: "Object Storage",
      severity: "low",
      status: "Resolved",
      updated: "2 hrs ago"
    }
  ];


const DEMO_STATS = {
  total_incidents: 5,
  open_incidents: 2,
  resolved_incidents: 3,
  memory_count: 42
};


  const ACTIVITY_DATA = {
    7: {
      labels: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
      incidents: [5, 8, 6, 11, 7, 4, 6],
      resolved: [3, 5, 5, 7, 6, 4, 5]
    },
    14: {
      labels: [
        "Day 1", "Day 2", "Day 3", "Day 4",
        "Day 5", "Day 6", "Day 7", "Day 8",
        "Day 9", "Day 10", "Day 11", "Day 12",
        "Day 13", "Day 14"
      ],
      incidents: [4, 7, 5, 9, 6, 8, 5, 11, 7, 6, 9, 4, 8, 6],
      resolved: [3, 4, 4, 7, 5, 6, 4, 8, 6, 5, 7, 4, 6, 5]
    }
  };

  const state = {
    incidents: [],
    source: "demo",
    activityChart: null,
    severityChart: null
  };

  const $ = id => document.getElementById(id);

  const escapeHTML = value =>
    String(value ?? "").replace(/[&<>"']/g, char => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    })[char]);

  /* ==========================================
     NOTIFICATIONS
  ========================================== */

  function toast(message, type = "") {
    const region = $("toastRegion");
    if (!region) return;

    const node = document.createElement("div");
    node.className = `toast ${type}`;
    node.textContent = message;

    region.appendChild(node);

    window.setTimeout(() => node.remove(), 3600);
  }

  /* ==========================================
     API CONNECTION
  ========================================== */

  async function apiGet(path) {
    if (!API_BASE) {
      throw new Error("API base URL is not configured.");
    }

    const controller = new AbortController();

    const timer = window.setTimeout(
      () => controller.abort(),
      window.RECALLOPS_CONFIG?.REQUEST_TIMEOUT_MS || 30000
    );

    try {
      const response = await fetch(`${API_BASE}${path}`, {
        method: "GET",
        headers: {
          Accept: "application/json"
        },
        signal: controller.signal
      });

      if (!response.ok) {
        throw new Error(`API returned ${response.status}`);
      }

      return await response.json();

    } finally {
      window.clearTimeout(timer);
    }
  }

  /* ==========================================
     INCIDENT NORMALIZATION
  ========================================== */

  function normalizeIncident(item, index) {
    return {
      id:
        item.id ||
        item.incident_id ||
        `INC-${String(index + 1).padStart(4, "0")}`,

      title:
        item.title ||
        item.incident_title ||
        item.name ||
        "Untitled incident",

      service:
        item.service ||
        item.service_name ||
        item.category ||
        "Unclassified",

      severity: String(
        item.severity || "medium"
      ).toLowerCase(),

      status:
        item.status ||
        (item.resolved ? "Resolved" : "Open"),

      updated:
        item.updated_at ||
        item.created_at ||
        item.timestamp ||
        "—"
    };
  }

  /* ==========================================
     METRIC CARDS
  ========================================== */

  function renderMetrics(stats = {}) {
    const rows = state.incidents;

    const count = severity =>
      rows.filter(row => row.severity === severity).length;

    const open =
      stats.open_incidents ??
      stats.open ??
      rows.filter(
        row => !/resolved|closed/i.test(row.status)
      ).length;

    const resolved =
      stats.resolved_incidents ??
      stats.resolved ??
      rows.length - open;

    const total =
      stats.total_incidents ??
      stats.total ??
      rows.length;

    $("totalIncidents").textContent = total;
    $("openIncidents").textContent = open;
    $("resolvedIncidents").textContent = resolved;

    $("memoryCount").textContent =
      stats.memory_count ??
      stats.memories ??
      "—";

    $("navOpenCount").textContent = open;
    $("severityTotal").textContent = total;

    return {
      critical: stats.critical ?? count("critical"),
      high: stats.high ?? count("high"),
      medium: stats.medium ?? count("medium"),
      low: stats.low ?? count("low")
    };
  }

  /* ==========================================
     DATE FORMATTING
  ========================================== */

  function formatTime(value) {
    if (!value || value === "—") return "—";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return String(value);
    }

    const age = Date.now() - date.getTime();

    if (age >= 0 && age < 86400000) {
      const minutes = Math.max(
        1,
        Math.floor(age / 60000)
      );

      return minutes < 60
        ? `${minutes}m ago`
        : `${Math.floor(minutes / 60)}h ago`;
    }

    return date.toLocaleDateString(undefined, {
      month: "short",
      day: "numeric"
    });
  }

  /* ==========================================
     INCIDENT TABLE
  ========================================== */

  function renderRows() {
    const search = $("incidentSearch").value
      .trim()
      .toLowerCase();

    const severity = $("severityFilter").value;

    const filtered = state.incidents.filter(item => {
      const haystack = `
        ${item.id}
        ${item.title}
        ${item.service}
        ${item.status}
      `.toLowerCase();

      return (
        haystack.includes(search) &&
        (severity === "all" || item.severity === severity)
      );
    });

    $("incidentRows").innerHTML = filtered.map(item => {
      const level = [
        "critical",
        "high",
        "medium",
        "low"
      ].includes(item.severity)
        ? item.severity
        : "medium";

      const statusClass =
        /resolved|closed/i.test(item.status)
          ? "status-resolved"
          : /investigat|progress/i.test(item.status)
            ? "status-investigating"
            : "";

      return `
        <tr>
          <td>
            <span class="incident-id">
              ${escapeHTML(item.id)}
            </span>
            <span class="incident-title">
              ${escapeHTML(item.title)}
            </span>
          </td>

          <td class="service-cell">
            ${escapeHTML(item.service)}
          </td>

          <td>
            <span class="priority-badge priority-${level}">
              ${escapeHTML(level)}
            </span>
          </td>

          <td>
            <span class="status-chip ${statusClass}">
              ${escapeHTML(item.status)}
            </span>
          </td>

          <td>
            ${escapeHTML(formatTime(item.updated))}
          </td>

          <td>
            <button
              class="row-action"
              type="button"
              data-incident-id="${escapeHTML(item.id)}"
              aria-label="View ${escapeHTML(item.id)}"
              title="Incident details"
            >
              ↗
            </button>
          </td>
        </tr>
      `;
    }).join("");

    $("emptyState").hidden = filtered.length > 0;

    $("tableSummary").textContent =
      `Showing ${filtered.length} of ${state.incidents.length} incidents`;
  }

  /* ==========================================
     SEVERITY DISTRIBUTION CHART
  ========================================== */

  function renderSeverity(counts) {
    const values = [
      counts.critical,
      counts.high,
      counts.medium,
      counts.low
    ];

    const labels = [
      "Critical",
      "High",
      "Medium",
      "Low"
    ];

    const colors = [
      "#f16e83",
      "#e8ae63",
      "#cbbd79",
      "#59b7d5"
    ];

    $("severityLegend").innerHTML = labels.map(
      (label, index) => `
        <div>
          <i style="background:${colors[index]}"></i>
          <span>${label}</span>
          <b>${values[index]}</b>
        </div>
      `
    ).join("");

    const canvas = $("severityChart");

    if (!canvas || !window.Chart) return;

    if (state.severityChart) {
      state.severityChart.destroy();
    }

    state.severityChart = new Chart(canvas, {
      type: "doughnut",

      data: {
        labels,
        datasets: [{
          data: values,
          backgroundColor: colors,
          borderWidth: 0,
          hoverOffset: 6
        }]
      },

      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "77%",

        plugins: {
          legend: {
            display: false
          },

          tooltip: {
            backgroundColor: "#17263b",
            borderColor: "#344967",
            borderWidth: 1,
            titleColor: "#eaf0fa",
            bodyColor: "#c0ccdc"
          }
        }
      }
    });
  }

  /* ==========================================
     INCIDENT ACTIVITY CHART
  ========================================== */

  function renderActivity(range = 7) {
    const canvas = $("activityChart");

    if (!canvas || !window.Chart) return;

    const dataset = ACTIVITY_DATA[range] || ACTIVITY_DATA[7];

    if (state.activityChart) {
      state.activityChart.destroy();
    }

    state.activityChart = new Chart(canvas, {
      type: "line",

      data: {
        labels: dataset.labels,

        datasets: [
          {
            label: "Incidents",
            data: dataset.incidents,
            borderColor: "#7aa5ff",
            backgroundColor: "rgba(122,165,255,.10)",
            fill: true,
            tension: .38,
            borderWidth: 2,
            pointRadius: 3,
            pointHoverRadius: 5
          },

          {
            label: "Resolved",
            data: dataset.resolved,
            borderColor: "#44c99a",
            backgroundColor: "transparent",
            tension: .38,
            borderWidth: 2,
            pointRadius: 3,
            pointHoverRadius: 5
          }
        ]
      },

      options: {
        responsive: true,
        maintainAspectRatio: false,

        interaction: {
          mode: "index",
          intersect: false
        },

        plugins: {
          legend: {
            display: false
          },

          tooltip: {
            backgroundColor: "#17263b",
            borderColor: "#344967",
            borderWidth: 1,
            titleColor: "#eaf0fa",
            bodyColor: "#c0ccdc"
          }
        },

        scales: {
          x: {
            grid: {
              display: false
            },

            border: {
              display: false
            },

            ticks: {
              color: "#778ba6",
              font: {
                family: "DM Mono",
                size: 9
              }
            }
          },

          y: {
            beginAtZero: true,

            grid: {
              color: "rgba(125,148,180,.12)"
            },

            border: {
              display: false
            },

            ticks: {
              color: "#778ba6",

              font: {
                family: "DM Mono",
                size: 9
              },

              precision: 0
            }
          }
        }
      }
    });
  }

  /* ==========================================
     CONNECTION STATUS
  ========================================== */

  function setConnection(connected) {
    $("apiState").textContent =
      connected ? "Connected" : "Offline";

    $("apiState").style.color =
      connected ? "var(--green)" : "var(--amber)";

    document
      .querySelector(".connection-row .pulse-dot")
      ?.classList.toggle("connected", connected);

    $("flaskStatus").textContent =
      connected ? "Online" : "Unavailable";

    $("flaskStatus").className =
      `service-state ${
        connected ? "state-online" : "state-offline"
      }`;

    $("systemStatus").textContent =
      connected ? "LIVE CONNECTION" : "PREVIEW MODE";

    $("systemMessage").textContent =
      connected
        ? "Connected to the Flask API. Dashboard data is being loaded from the backend."
        : "The Flask API is not reachable. No sample incidents are shown as live data.";

    $("dataOrigin").textContent =
      connected ? "LIVE API" : "OFFLINE";

    $("dataOrigin").style.color =
      connected ? "var(--green)" : "var(--amber)";
  }

  /* ==========================================
     DASHBOARD DATA LOADING
  ========================================== */

  async function loadDashboard() {
    const refreshButton = $("refreshBtn");

    refreshButton.disabled = true;

    try {
      const [health, incidentPayload] = await Promise.all([
        apiGet("/api/health"),
        apiGet("/api/incidents/")
      ]);

      const list = Array.isArray(incidentPayload)
        ? incidentPayload
        : incidentPayload.incidents || [];

      state.incidents = list.map(normalizeIncident);
      state.source = "api";

      const openCount = state.incidents.filter(row => !/resolved|closed/i.test(row.status)).length;
      const stats = {
        total_incidents: state.incidents.length,
        open_incidents: openCount,
        resolved_incidents: state.incidents.length - openCount
      };
      const counts = renderMetrics(stats);

      renderRows();
      renderSeverity(counts);
      setConnection(true);

      toast("Live dashboard data refreshed.", "success");

    } catch (error) {
      state.incidents = [];
      state.source = "offline";

      const counts = renderMetrics({ total_incidents: 0, open_incidents: 0, resolved_incidents: 0, memory_count: "—" });

      renderRows();
      renderSeverity(counts);
      setConnection(false);

      if (error.name !== "AbortError") {
        console.info(
          "RecallOps frontend is using preview data:",
          error.message
        );
      }

    } finally {
      refreshButton.disabled = false;
    }
  }

  /* ==========================================
     INCIDENT ROW ACTION
  ========================================== */

  function handleIncidentAction(event) {
    const button = event.target.closest("[data-incident-id]");

    if (!button) return;

    const incidentId = button.dataset.incidentId;

    const incident = state.incidents.find(
      item => item.id === incidentId
    );

    if (!incident) return;

    toast(
      `${incident.id}: ${incident.title}. Incident detail view is coming soon.`
    );
  }

  /* ==========================================
     MOBILE NAVIGATION
  ========================================== */

  function initializeNavigation() {
    const menuButton = $("menuToggle");
    const sidebar = $("sidebar");

    if (!menuButton || !sidebar) return;

    menuButton.addEventListener("click", () => {
      sidebar.classList.toggle("open");
    });
  }

  /* ==========================================
     INITIALIZATION
  ========================================== */

  function init() {
    $("todayLabel").textContent =
      new Date().toLocaleDateString(undefined, {
        weekday: "short",
        month: "short",
        day: "numeric",
        year: "numeric"
      });

    renderActivity(7);

    $("incidentSearch").addEventListener(
      "input",
      renderRows
    );

    $("severityFilter").addEventListener(
      "change",
      renderRows
    );

    $("refreshBtn").addEventListener(
      "click",
      loadDashboard
    );

    $("activityRange").addEventListener(
      "change",
      event => {
        renderActivity(Number(event.target.value));

        toast(
          `Showing ${event.target.value}-day activity preview.`
        );
      }
    );

    $("incidentRows").addEventListener(
      "click",
      handleIncidentAction
    );

    initializeNavigation();

    loadDashboard();
  }

  document.addEventListener(
    "DOMContentLoaded",
    init
  );

})();
