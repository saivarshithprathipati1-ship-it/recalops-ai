
(() => {
  "use strict";

  const $ = id => document.getElementById(id);

  const investigations = {
    "INC-1048": {
      title: "PostgreSQL connection pool exhausted",
      severity: "CRITICAL",
      rootCause: "The database connection pool may be reaching its configured capacity because of concurrent requests, long-running queries or connections that are not being released promptly.",
      alternatives: [
        "A sudden increase in application request volume.",
        "Long-running database queries holding connections.",
        "A connection leak in one of the application services."
      ],
      evidence: [
        ["Application logs", "Database connection timeout messages are present in the sample incident.", "error"],
        ["Service telemetry", "Connection pool utilization should be checked against its configured maximum.", "warning"],
        ["Historical context", "A similar connection pressure pattern exists in the sample memory records.", "info"]
      ],
      diagnostics: [
        "Inspect active database connections and pool utilization.",
        "Identify long-running queries and blocked transactions.",
        "Review application logs for connection acquisition and release failures.",
        "Compare request volume with database connection capacity."
      ],
      actions: [
        ["Inspect connection usage", "Review pool statistics and identify services consuming the most connections.", "HIGH"],
        ["Investigate possible connection leaks", "Inspect connection lifecycle and ensure connections are released safely.", "HIGH"],
        ["Review query performance", "Identify slow queries and evaluate appropriate optimization.", "MEDIUM"]
      ],
      prevention: [
        "Configure alerts for database connection pool utilization.",
        "Monitor connection acquisition time and query duration.",
        "Add connection lifecycle checks to application testing.",
        "Review database capacity as request volume increases."
      ],
      history: [
        ["MEM-0204", "Database connection saturation", "Similar connection pressure pattern", "78%"],
        ["MEM-0187", "Slow query accumulation", "Potentially related database behavior", "64%"]
      ]
    },

    "INC-1047": {
      title: "Elevated API response latency",
      severity: "HIGH",
      rootCause: "The API gateway may be experiencing delays from upstream services, increased request volume or resource contention.",
      alternatives: [
        "A slow database query affecting API requests.",
        "Increased network latency between services.",
        "A recent application deployment affecting request processing."
      ],
      evidence: [
        ["API telemetry", "Response-time percentiles should be compared with the normal baseline.", "warning"],
        ["Gateway logs", "The incident description identifies elevated API latency.", "error"],
        ["Historical context", "Sample memory records include previous service latency patterns.", "info"]
      ],
      diagnostics: [
        "Inspect p50, p95 and p99 response-time metrics.",
        "Identify endpoints with the largest response-time increase.",
        "Compare gateway latency with upstream service latency.",
        "Review recent deployment and traffic changes."
      ],
      actions: [
        ["Identify slow endpoints", "Rank endpoints by latency and request volume.", "HIGH"],
        ["Inspect upstream dependencies", "Review the response time of connected services.", "HIGH"],
        ["Review recent changes", "Compare the current deployment with the last known healthy version.", "MEDIUM"]
      ],
      prevention: [
        "Establish endpoint-level latency alerts.",
        "Monitor upstream service performance.",
        "Run load tests before major releases.",
        "Maintain performance baselines."
      ],
      history: [
        ["MEM-0162", "API latency increase", "Similar service performance symptoms", "81%"],
        ["MEM-0128", "Upstream dependency delay", "Possible dependency relationship", "67%"]
      ]
    },

    "INC-1046": {
      title: "Worker memory threshold exceeded",
      severity: "MEDIUM",
      rootCause: "A background worker may be processing memory-intensive jobs or retaining objects longer than expected.",
      alternatives: [
        "A temporary increase in job payload size.",
        "Memory retained by a worker process.",
        "Insufficient memory allocation for the workload."
      ],
      evidence: [
        ["Worker telemetry", "The incident indicates that a memory threshold was exceeded.", "warning"],
        ["Application behavior", "Background job execution is a possible source of memory pressure.", "info"]
      ],
      diagnostics: [
        "Inspect worker memory utilization over time.",
        "Identify jobs with unusually large payloads.",
        "Review memory usage before and after job completion.",
        "Check whether worker restarts correlate with memory spikes."
      ],
      actions: [
        ["Identify memory-intensive jobs", "Compare job payload size and execution duration.", "HIGH"],
        ["Review worker lifecycle", "Check whether completed jobs release resources.", "MEDIUM"]
      ],
      prevention: [
        "Monitor worker memory trends.",
        "Set sensible job payload limits.",
        "Add resource monitoring to worker deployments."
      ],
      history: [
        ["MEM-0113", "Worker memory pressure", "Similar resource utilization pattern", "76%"]
      ]
    },

    "INC-1045": {
      title: "Authentication token validation errors",
      severity: "HIGH",
      rootCause: "Token expiry, signing configuration differences or clock synchronization issues may be contributing to validation failures.",
      alternatives: [
        "A mismatch in token signing keys.",
        "Expired or malformed authentication tokens.",
        "Clock drift between authentication services."
      ],
      evidence: [
        ["Authentication logs", "The incident description reports token validation failures.", "error"],
        ["Service configuration", "Token expiry and signing configuration need verification.", "warning"]
      ],
      diagnostics: [
        "Inspect token validation error messages.",
        "Verify token expiry and signing configuration.",
        "Check clock synchronization across services.",
        "Review recent authentication configuration changes."
      ],
      actions: [
        ["Verify signing configuration", "Compare signing configuration across participating services.", "HIGH"],
        ["Inspect token expiry behavior", "Review token lifetime and validation rules.", "MEDIUM"]
      ],
      prevention: [
        "Monitor authentication failure rates.",
        "Validate token configuration during deployments.",
        "Monitor time synchronization across services."
      ],
      history: [
        ["MEM-0092", "Authentication validation failures", "Related token validation pattern", "83%"]
      ]
    },

    "INC-1044": {
      title: "Storage capacity approaching limit",
      severity: "LOW",
      rootCause: "Storage utilization may be increasing because of growing object volume, retention settings or insufficient capacity planning.",
      alternatives: [
        "Unexpected growth in uploaded objects.",
        "Retention policies keeping obsolete objects.",
        "Duplicate or unnecessary stored files."
      ],
      evidence: [
        ["Storage monitoring", "The incident description identifies a capacity threshold warning.", "warning"],
        ["Capacity history", "Storage growth trends should be compared with the expected baseline.", "info"]
      ],
      diagnostics: [
        "Inspect current storage utilization.",
        "Identify storage growth by object category.",
        "Review retention and lifecycle policies.",
        "Estimate projected capacity requirements."
      ],
      actions: [
        ["Review storage growth", "Identify the categories contributing most to capacity usage.", "MEDIUM"],
        ["Inspect retention policies", "Check whether obsolete objects can be handled under approved policies.", "LOW"]
      ],
      prevention: [
        "Configure storage capacity alerts.",
        "Review retention policies periodically.",
        "Forecast storage demand using historical usage."
      ],
      history: [
        ["MEM-0061", "Storage growth warning", "Similar capacity trend", "79%"]
      ]
    }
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

  function showToast(message) {
    const region = $("toastRegion");
    const node = document.createElement("div");
    node.className = "toast";
    node.textContent = message;
    region.appendChild(node);
    setTimeout(() => node.remove(), 3000);
  }

  function renderInvestigation(id) {
    const item = investigations[id];
    if (!item) return;

    const depth = $("aiAnalysisDepth").value;
    const includeLogs = $("includeLogs").checked;
    const includeMetrics = $("includeMetrics").checked;
    const includeMemory = $("includeMemory").checked;

    if (!includeLogs && !includeMetrics && !includeMemory) {
      showToast("Select at least one evidence source.");
      return;
    }

    const evidenceSources = [
      includeLogs,
      includeMetrics,
      includeMemory
    ].filter(Boolean).length;

    $("aiResultTitle").textContent = item.title;
    $("aiResultSubtitle").textContent =
      `${id} · ${depth} investigation preview`;

    $("aiSeverity").textContent = item.severity;
    $("aiDepth").textContent = depth.toUpperCase();
    $("aiEvidenceCount").textContent = evidenceSources;

    $("aiRootCause").textContent = item.rootCause;

    $("aiAlternativeCauses").innerHTML =
      item.alternatives.map((cause, index) => `
        <div class="ai-hypothesis">
          <span>${index + 1}</span>
          <p>${escapeHTML(cause)}</p>
        </div>
      `).join("");

    const evidence = item.evidence.filter(entry => {
      if (entry[0] === "Application logs" || entry[0] === "Gateway logs" || entry[0] === "Authentication logs") {
        return includeLogs;
      }
      if (entry[0] === "Service telemetry" || entry[0] === "API telemetry" || entry[0] === "Worker telemetry" || entry[0] === "Storage monitoring") {
        return includeMetrics;
      }
      if (entry[0] === "Historical context" || entry[0] === "Capacity history") {
        return includeMemory;
      }
      return includeLogs || includeMetrics;
    });

    $("aiEvidenceList").innerHTML = evidence.length
      ? evidence.map(entry => `
        <div class="ai-evidence-item">
          <span class="ai-evidence-dot ${escapeHTML(entry[2])}"></span>
          <div>
            <b>${escapeHTML(entry[0])}</b>
            <p>${escapeHTML(entry[1])}</p>
          </div>
        </div>
      `).join("")
      : `<p class="ai-no-evidence">No matching sample evidence for the selected sources.</p>`;

    $("aiDiagnosticSteps").innerHTML =
      item.diagnostics.map(step =>
        `<li>${escapeHTML(step)}</li>`
      ).join("");

    $("aiRecommendedActions").innerHTML =
      item.actions.map(action => `
        <div class="ai-action-item">
          <div>
            <b>${escapeHTML(action[0])}</b>
            <p>${escapeHTML(action[1])}</p>
          </div>
          <span class="ai-action-priority">${escapeHTML(action[2])}</span>
        </div>
      `).join("");

    $("aiPreventiveMeasures").innerHTML =
      item.prevention.map(measure =>
        `<li>${escapeHTML(measure)}</li>`
      ).join("");

    $("aiHistoricalMatches").innerHTML = includeMemory
      ? item.history.map(match => `
        <div class="ai-memory-match">
          <div class="ai-memory-top">
            <b>${escapeHTML(match[0])}</b>
            <span>${escapeHTML(match[3])}</span>
          </div>
          <strong>${escapeHTML(match[1])}</strong>
          <p>${escapeHTML(match[2])}</p>
        </div>
      `).join("")
      : `<p class="ai-no-evidence">Historical memory was not selected.</p>`;

    $("aiReviewAcknowledged").checked = false;
    $("aiMarkReviewed").disabled = true;
    $("aiReviewMessage").textContent =
      "Review acknowledgement has not been recorded.";

    $("aiResults").hidden = false;
    $("aiEmptyState").hidden = true;
  }

  function runInvestigation() {
    const button = $("startInvestigation");
    const status = $("aiRunStatus");

    button.disabled = true;
    status.hidden = false;
    $("aiResults").hidden = true;
    $("aiEmptyState").hidden = true;

    const incidentId = $("aiIncidentSelect").value;

    // Short local preview delay; no network or AI model is called.
    window.setTimeout(() => {
      renderInvestigation(incidentId);
      status.hidden = true;
      button.disabled = false;

      showToast("Sample investigation preview completed.");
    }, 450);
  }

  function initialize() {
    $("startInvestigation").addEventListener("click", runInvestigation);

    $("aiReviewAcknowledged").addEventListener("change", event => {
      $("aiMarkReviewed").disabled = !event.target.checked;
      $("aiReviewMessage").textContent = event.target.checked
        ? "Ready to record your review acknowledgement."
        : "Review acknowledgement has not been recorded.";
    });

    $("aiMarkReviewed").addEventListener("click", () => {
      if (!$("aiReviewAcknowledged").checked) return;

      $("aiReviewMessage").textContent =
        "You acknowledged reviewing this sample investigation.";

      showToast("Review acknowledgement recorded locally.");
      $("aiMarkReviewed").disabled = true;
    });

    $("menuToggle")?.addEventListener("click", () => {
      $("sidebar")?.classList.toggle("open");
    });
  }

  document.addEventListener("DOMContentLoaded", initialize);
})();
