
(() => {
  "use strict";

  const $ = id => document.getElementById(id);

  const incidents = [
    {
      id: "INC-1048",
      title: "PostgreSQL connection pool exhausted",
      service: "Database",
      severity: "critical",
      status: "Investigating",
      updated: "2 min ago",
      description: "The application is experiencing database connection failures. The available connection pool may have reached its configured limit.",
      rootCause: "Probable database connection pool exhaustion caused by high concurrent connection demand or connections not being released.",
      recommendations: [
        "Review active database connections and connection pool utilization.",
        "Inspect application logs for connection leaks and long-running queries.",
        "Compare current connection usage against configured pool limits.",
        "Review capacity changes with the database administrator before applying them."
      ],
      timeline: [
        ["10:00 AM", "Connection errors detected", "error"],
        ["10:02 AM", "Incident classified as Critical", "warning"],
        ["10:04 AM", "Investigation started", "active"]
      ]
    },
    {
      id: "INC-1047",
      title: "Elevated API response latency",
      service: "API Gateway",
      severity: "high",
      status: "Investigating",
      updated: "14 min ago",
      description: "API response times are higher than expected, potentially affecting requests from connected services.",
      rootCause: "Probable upstream service delay, resource contention or an increase in request volume.",
      recommendations: [
        "Review API response-time metrics and latency percentiles.",
        "Inspect gateway and upstream service logs.",
        "Identify endpoints with the highest latency.",
        "Check recent deployment and traffic changes."
      ],
      timeline: [
        ["09:42 AM", "Elevated latency detected", "error"],
        ["09:46 AM", "API Gateway identified as affected service", "warning"],
        ["09:50 AM", "Investigation started", "active"]
      ]
    },
    {
      id: "INC-1046",
      title: "Worker memory threshold exceeded",
      service: "Job Worker",
      severity: "medium",
      status: "Resolved",
      updated: "38 min ago",
      description: "A background worker exceeded its expected memory utilization threshold.",
      rootCause: "Possible memory-intensive job execution or delayed memory cleanup.",
      recommendations: [
        "Review worker memory metrics.",
        "Inspect unusually large background jobs.",
        "Monitor memory utilization after resolution.",
        "Add alerts for repeated threshold breaches."
      ],
      timeline: [
        ["09:10 AM", "Memory threshold warning raised", "warning"],
        ["09:18 AM", "Worker resource usage inspected", "active"],
        ["09:25 AM", "Incident marked resolved", "success"]
      ]
    },
    {
      id: "INC-1045",
      title: "Authentication token validation errors",
      service: "Auth Service",
      severity: "high",
      status: "Resolved",
      updated: "1 hr ago",
      description: "Authentication requests encountered token validation failures.",
      rootCause: "Possible token expiry, signing configuration mismatch or clock synchronization issue.",
      recommendations: [
        "Review authentication service logs.",
        "Verify token expiry and signing configuration.",
        "Check system clock synchronization.",
        "Monitor authentication failure rates."
      ],
      timeline: [
        ["08:35 AM", "Token validation errors detected", "error"],
        ["08:42 AM", "Authentication configuration reviewed", "active"],
        ["08:55 AM", "Incident marked resolved", "success"]
      ]
    },
    {
      id: "INC-1044",
      title: "Storage capacity approaching limit",
      service: "Object Storage",
      severity: "low",
      status: "Resolved",
      updated: "2 hrs ago",
      description: "Storage utilization approached the configured monitoring threshold.",
      rootCause: "Increasing stored object volume may have contributed to capacity growth.",
      recommendations: [
        "Review storage utilization trends.",
        "Identify obsolete or duplicate objects.",
        "Verify retention policies.",
        "Plan additional capacity if growth continues."
      ],
      timeline: [
        ["07:30 AM", "Storage threshold warning raised", "warning"],
        ["07:45 AM", "Storage usage reviewed", "active"],
        ["08:00 AM", "Incident marked resolved", "success"]
      ]
    }
  ];

  const state = {
    selectedId: null
  };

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
    if (!region) return;

    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    region.appendChild(toast);

    setTimeout(() => toast.remove(), 3000);
  }

  function getFilteredIncidents() {
    const query = $("incidentSearchInput").value.trim().toLowerCase();
    const severity = $("incidentSeverityFilter").value;
    const status = $("incidentStatusFilter").value;

    return incidents.filter(item => {
      const searchable = [
        item.id,
        item.title,
        item.service,
        item.status,
        item.severity
      ].join(" ").toLowerCase();

      const matchesSearch = searchable.includes(query);
      const matchesSeverity =
        severity === "all" || item.severity === severity;

      const normalizedStatus = item.status.toLowerCase();
      const matchesStatus =
        status === "all" ||
        normalizedStatus === status ||
        (status === "open" && normalizedStatus === "investigating");

      return matchesSearch && matchesSeverity && matchesStatus;
    });
  }

  function renderMetrics() {
    const open = incidents.filter(
      item => item.status !== "Resolved"
    ).length;

    const critical = incidents.filter(
      item => item.severity === "critical" && item.status !== "Resolved"
    ).length;

    const resolved = incidents.filter(
      item => item.status === "Resolved"
    ).length;

    $("metricTotal").textContent = incidents.length;
    $("metricOpen").textContent = open;
    $("metricCritical").textContent = critical;
    $("metricResolved").textContent = resolved;
    $("incidentNavCount").textContent = open;
  }

  function renderTable() {
    const rows = getFilteredIncidents();

    $("incidentTableBody").innerHTML = rows.map(item => {
      const severity = escapeHTML(item.severity);
      const statusClass = item.status === "Resolved"
        ? "status-resolved"
        : "status-investigating";

      return `
        <tr>
          <td>
            <span class="incident-id">${escapeHTML(item.id)}</span>
            <span class="incident-title">${escapeHTML(item.title)}</span>
          </td>
          <td>${escapeHTML(item.service)}</td>
          <td>
            <span class="priority-badge priority-${severity}">
              ${severity.toUpperCase()}
            </span>
          </td>
          <td>
            <span class="status-chip ${statusClass}">
              ${escapeHTML(item.status)}
            </span>
          </td>
          <td>${escapeHTML(item.updated)}</td>
          <td>
            <button
              type="button"
              class="incident-view-button"
              data-view-incident="${escapeHTML(item.id)}"
            >View ↗</button>
          </td>
        </tr>
      `;
    }).join("");

    $("incidentResultCount").textContent =
      `${rows.length} incident${rows.length === 1 ? "" : "s"}`;

    $("incidentTableSummary").textContent =
      `Showing ${rows.length} of ${incidents.length} sample incidents`;

    $("incidentEmptyState").hidden = rows.length !== 0;
  }

  function renderDetail(id) {
    const item = incidents.find(incident => incident.id === id);
    if (!item) return;

    state.selectedId = id;

    $("detailTitle").textContent = item.title;
    $("detailSubtitle").textContent = `${item.id} · ${item.service}`;

    $("detailSeverity").textContent = item.severity.toUpperCase();
    $("detailSeverity").className =
      `priority-badge priority-${item.severity}`;

    $("detailDescription").textContent = item.description;
    $("detailId").textContent = item.id;
    $("detailService").textContent = item.service;
    $("detailStatus").textContent = item.status;
    $("detailUpdated").textContent = item.updated;
    $("detailRootCause").textContent = item.rootCause;

    $("detailRecommendations").innerHTML =
      item.recommendations.map(action =>
        `<li>${escapeHTML(action)}</li>`
      ).join("");

    $("incidentTimeline").innerHTML =
      item.timeline.map(entry => `
        <div class="timeline-entry">
          <span class="timeline-marker ${escapeHTML(entry[2])}"></span>
          <div>
            <small>${escapeHTML(entry[0])}</small>
            <b>${escapeHTML(entry[1])}</b>
          </div>
        </div>
      `).join("");

    $("incidentDetailPanel").hidden = false;

    $("incidentDetailPanel").scrollIntoView({
      behavior: "smooth",
      block: "start"
    });
  }

  function closeDetail() {
    $("incidentDetailPanel").hidden = true;
    state.selectedId = null;
  }

  function resetFilters() {
    $("incidentSearchInput").value = "";
    $("incidentSeverityFilter").value = "all";
    $("incidentStatusFilter").value = "all";
    renderTable();
  }

  function initialize() {
    $("incidentToday").textContent =
      new Date().toLocaleDateString(undefined, {
        weekday: "short",
        month: "short",
        day: "numeric",
        year: "numeric"
      });

    renderMetrics();
    renderTable();

    $("incidentSearchInput").addEventListener("input", renderTable);
    $("incidentSeverityFilter").addEventListener("change", renderTable);
    $("incidentStatusFilter").addEventListener("change", renderTable);

    $("resetIncidentFilters").addEventListener("click", resetFilters);
    $("clearIncidentFilters").addEventListener("click", resetFilters);
    $("closeIncidentDetail").addEventListener("click", closeDetail);

    $("incidentTableBody").addEventListener("click", event => {
      const button = event.target.closest("[data-view-incident]");
      if (button) renderDetail(button.dataset.viewIncident);
    });

    $("menuToggle")?.addEventListener("click", () => {
      $("sidebar")?.classList.toggle("open");
    });
  }

  document.addEventListener("DOMContentLoaded", initialize);
})();
