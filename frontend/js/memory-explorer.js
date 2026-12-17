
(() => {
  "use strict";

  const $ = id => document.getElementById(id);

  const memories = [
    {
      id: "MEM-0204",
      incident: "INC-1048",
      title: "Database connection saturation",
      service: "Database",
      type: "pattern",
      severity: "critical",
      confidence: 78,
      outcome: "Successful",
      description: "Database connection pressure occurred during concurrent application requests. Connection acquisition delays and timeout errors affected service availability.",
      rootCause: "Connection pool utilization may have reached its configured maximum due to concurrent requests and connections held by long-running operations.",
      resolution: [
        "Reviewed active connections and connection pool utilization.",
        "Identified long-running queries and connection lifecycle issues.",
        "Validated database capacity and application connection behavior."
      ],
      lessons: "Monitor connection pool utilization and investigate connection acquisition delays before increasing database capacity.",
      tags: ["PostgreSQL", "Connection pool", "Database", "Performance"],
      related: ["MEM-0187", "MEM-0162"]
    },
    {
      id: "MEM-0187",
      incident: "INC-1039",
      title: "Slow query accumulation",
      service: "Database",
      type: "diagnostic",
      severity: "high",
      confidence: 64,
      outcome: "Successful",
      description: "Database queries accumulated and increased processing time for dependent services.",
      rootCause: "Inefficient queries and possible missing indexes may have contributed to longer database execution times.",
      resolution: [
        "Reviewed query execution statistics.",
        "Identified queries with higher execution duration.",
        "Reviewed indexing and query optimization opportunities."
      ],
      lessons: "Track query duration and inspect database execution plans when application latency increases.",
      tags: ["SQL", "Query performance", "Database"],
      related: ["MEM-0204", "MEM-0162"]
    },
    {
      id: "MEM-0162",
      incident: "INC-1028",
      title: "API latency increase",
      service: "API Gateway",
      type: "pattern",
      severity: "high",
      confidence: 81,
      outcome: "Successful",
      description: "API response latency increased and affected multiple application endpoints.",
      rootCause: "An upstream service delay or resource contention may have increased request processing time.",
      resolution: [
        "Compared gateway and upstream response times.",
        "Identified endpoints with higher latency.",
        "Reviewed traffic and deployment changes."
      ],
      lessons: "Use endpoint-level latency monitoring and compare upstream service timings when diagnosing gateway issues.",
      tags: ["API", "Latency", "Gateway", "Monitoring"],
      related: ["MEM-0187", "MEM-0128"]
    },
    {
      id: "MEM-0128",
      incident: "INC-1019",
      title: "Upstream dependency delay",
      service: "Microservices",
      type: "resolution",
      severity: "medium",
      confidence: 67,
      outcome: "Successful",
      description: "A dependency delay affected the response time of a connected application service.",
      rootCause: "The upstream dependency may have experienced resource contention or slower request processing.",
      resolution: [
        "Inspected dependency response-time metrics.",
        "Compared service-to-service request latency.",
        "Reviewed dependency health monitoring."
      ],
      lessons: "Monitor dependency health separately from the application gateway to isolate performance bottlenecks.",
      tags: ["Microservices", "Dependency", "Latency"],
      related: ["MEM-0162"]
    },
    {
      id: "MEM-0113",
      incident: "INC-1008",
      title: "Worker memory pressure",
      service: "Job Worker",
      type: "prevention",
      severity: "medium",
      confidence: 76,
      outcome: "Successful",
      description: "Background workers experienced elevated memory utilization while processing queued jobs.",
      rootCause: "Memory-intensive jobs or delayed resource cleanup may have contributed to worker memory pressure.",
      resolution: [
        "Reviewed worker memory utilization.",
        "Identified resource-intensive job types.",
        "Checked memory behavior after job completion."
      ],
      lessons: "Monitor worker memory trends and review job payload limits to prevent repeated resource pressure.",
      tags: ["Worker", "Memory", "Background jobs"],
      related: ["MEM-0098"]
    },
    {
      id: "MEM-0098",
      incident: "INC-0994",
      title: "Repeated worker restart loop",
      service: "Job Worker",
      type: "failure",
      severity: "high",
      confidence: 59,
      outcome: "Failed approach",
      description: "A worker restart loop was observed during an earlier resource utilization issue.",
      rootCause: "Repeatedly restarting the worker without identifying the underlying resource issue did not resolve the problem.",
      resolution: [
        "The initial restart-only approach did not provide a lasting resolution.",
        "Further investigation of memory utilization was required.",
        "Resource behavior needed to be monitored after recovery."
      ],
      lessons: "Avoid treating repeated restarts as a permanent fix. Identify and address the underlying resource issue.",
      tags: ["Worker", "Restart", "Failure learning"],
      related: ["MEM-0113"]
    }
  ];

  function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    })[char]);
  }

  function renderMetrics() {
    $("memoryTotal").textContent = "42";
    $("memoryPatterns").textContent = "18";
    $("memoryVerified").textContent = "31";
    $("memoryCategories").textContent = "5";
  }

  function filteredMemories() {
    const query = $("memorySearch").value.trim().toLowerCase();
    const type = $("memoryTypeFilter").value;
    const severity = $("memorySeverityFilter").value;

    return memories.filter(memory => {
      const text = [
        memory.id,
        memory.incident,
        memory.title,
        memory.service,
        memory.description,
        memory.tags.join(" ")
      ].join(" ").toLowerCase();

      return text.includes(query) &&
        (type === "all" || memory.type === type) &&
        (severity === "all" || memory.severity === severity);
    });
  }

  function renderTable() {
    const list = filteredMemories();

    $("memoryTableBody").innerHTML = list.map(memory => `
      <tr>
        <td><span class="memory-id">${escapeHTML(memory.id)}</span></td>
        <td>
          <span class="memory-incident">${escapeHTML(memory.incident)}</span>
          <span class="memory-title">${escapeHTML(memory.title)}</span>
          <small class="memory-service">${escapeHTML(memory.service)}</small>
        </td>
        <td><span class="memory-type type-${escapeHTML(memory.type)}">${escapeHTML(memory.type)}</span></td>
        <td><span class="priority-badge priority-${escapeHTML(memory.severity)}">${escapeHTML(memory.severity.toUpperCase())}</span></td>
        <td>
          <div class="memory-confidence">
            <span>${memory.confidence}%</span>
            <div><i style="width:${memory.confidence}%"></i></div>
          </div>
        </td>
        <td><span class="memory-outcome ${memory.outcome === "Successful" ? "outcome-success" : "outcome-failed"}">${escapeHTML(memory.outcome)}</span></td>
        <td><button class="memory-view-button" type="button" data-memory-id="${escapeHTML(memory.id)}">View ↗</button></td>
      </tr>
    `).join("");

    $("memoryResultCount").textContent =
      `${list.length} memories`;

    $("memoryTableSummary").textContent =
      `Showing ${list.length} of ${memories.length} sample memories`;

    $("memoryEmpty").hidden = list.length > 0;
  }

  function showMemory(id) {
    const memory = memories.find(item => item.id === id);
    if (!memory) return;

    $("memoryDetailTitle").textContent = memory.title;
    $("memoryDetailSubtitle").textContent =
      `${memory.incident} · ${memory.service}`;

    $("memoryDetailId").textContent = memory.id;
    $("memoryDetailService").textContent = memory.service;
    $("memoryDetailSeverity").textContent = memory.severity.toUpperCase();
    $("memoryDetailOutcome").textContent = memory.outcome;

    $("memoryDescription").textContent = memory.description;
    $("memoryRootCause").textContent = memory.rootCause;
    $("memoryLessons").textContent = memory.lessons;

    $("memoryResolution").innerHTML = memory.resolution
      .map(step => `<li>${escapeHTML(step)}</li>`)
      .join("");

    $("memoryTags").innerHTML = memory.tags
      .map(tag => `<span>${escapeHTML(tag)}</span>`)
      .join("");

    $("memoryDetailScore").textContent = `${memory.confidence}%`;

    const related = memory.related
      .map(id => memories.find(item => item.id === id))
      .filter(Boolean);

    $("relatedMemories").innerHTML = related.length
      ? related.map(item => `
        <button type="button" class="related-memory" data-memory-id="${escapeHTML(item.id)}">
          <span>${escapeHTML(item.id)}</span>
          <b>${escapeHTML(item.title)}</b>
          <small>${escapeHTML(item.service)}</small>
        </button>
      `).join("")
      : `<p class="memory-service">No related sample memories.</p>`;

    $("memoryDetail").hidden = false;
    $("memoryDetail").scrollIntoView({
      behavior: "smooth",
      block: "start"
    });
  }

  function resetFilters() {
    $("memorySearch").value = "";
    $("memoryTypeFilter").value = "all";
    $("memorySeverityFilter").value = "all";
    renderTable();
  }

  function initialize() {
    renderMetrics();
    renderTable();

    $("memorySearch").addEventListener("input", renderTable);
    $("memoryTypeFilter").addEventListener("change", renderTable);
    $("memorySeverityFilter").addEventListener("change", renderTable);

    $("resetMemoryFilters").addEventListener("click", resetFilters);
    $("clearMemoryFilters").addEventListener("click", resetFilters);

    $("memoryTableBody").addEventListener("click", event => {
      const button = event.target.closest("[data-memory-id]");
      if (button) showMemory(button.dataset.memoryId);
    });

    $("relatedMemories").addEventListener("click", event => {
      const button = event.target.closest("[data-memory-id]");
      if (button) showMemory(button.dataset.memoryId);
    });

    $("closeMemoryDetail").addEventListener("click", () => {
      $("memoryDetail").hidden = true;
    });

    $("menuToggle")?.addEventListener("click", () => {
      $("sidebar")?.classList.toggle("open");
    });
  }

  document.addEventListener("DOMContentLoaded", initialize);
})();
