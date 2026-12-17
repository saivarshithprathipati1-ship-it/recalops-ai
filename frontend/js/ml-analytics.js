
(() => {
  "use strict";

  const $ = id => document.getElementById(id);

  const modelData = {
    classifier: {
      name: "Incident classification model",
      version: "v2.4.1",
      accuracy: 94.8,
      precision: 92.3,
      recall: 91.6,
      f1: 91.9,
      latency: 128,
      p95: 246,
      throughput: 184,
      drift: 0.08,
      anomalies: 36,
      flagged: 12,
      detection: 3.2,
      history: [
        ["v2.4.1", "Incident classifier", 94.8, 92.3, 91.6, 91.9, "Active"],
        ["v2.3.0", "Incident classifier", 93.0, 91.4, 90.4, 90.9, "Previous"],
        ["v2.2.0", "Incident classifier", 91.6, 89.8, 89.2, 89.5, "Archived"]
      ],
      severity: [128, 321, 513, 322]
    },
    severity: {
      name: "Severity prediction model",
      version: "v1.8.0",
      accuracy: 91.2,
      precision: 90.1,
      recall: 89.4,
      f1: 89.7,
      latency: 102,
      p95: 210,
      throughput: 210,
      drift: 0.12,
      anomalies: 29,
      flagged: 9,
      detection: 2.7,
      history: [
        ["v1.8.0", "Severity prediction", 91.2, 90.1, 89.4, 89.7, "Active"],
        ["v1.7.0", "Severity prediction", 89.8, 88.2, 87.5, 87.8, "Previous"],
        ["v1.6.0", "Severity prediction", 88.4, 86.9, 86.1, 86.5, "Archived"]
      ],
      severity: [165, 290, 480, 349]
    },
    anomaly: {
      name: "Anomaly detection model",
      version: "v1.3.2",
      accuracy: 96.1,
      precision: 93.7,
      recall: 92.8,
      f1: 93.2,
      latency: 85,
      p95: 172,
      throughput: 235,
      drift: 0.19,
      anomalies: 52,
      flagged: 17,
      detection: 4.1,
      history: [
        ["v1.3.2", "Isolation Forest", 96.1, 93.7, 92.8, 93.2, "Active"],
        ["v1.2.0", "Isolation Forest", 94.5, 92.1, 91.0, 91.5, "Previous"],
        ["v1.1.0", "Isolation Forest", 92.8, 90.6, 89.7, 90.1, "Archived"]
      ],
      severity: [90, 260, 520, 414]
    }
  };

  const series = {
    "24h": {
      label: "Last 24 hours",
      accuracy: [92.2, 92.8, 93.1, 92.9, 94.0, 94.3, 94.8],
      anomalies: [3, 5, 2, 7, 4, 8, 7],
      latency: [140, 128, 145, 119, 132, 124, 128]
    },
    "7d": {
      label: "Last 7 days",
      accuracy: [91.4, 92.1, 91.8, 93.2, 93.5, 94.0, 94.8],
      anomalies: [4, 6, 3, 8, 5, 7, 3],
      latency: [155, 142, 138, 149, 121, 133, 128]
    },
    "30d": {
      label: "Last 30 days",
      accuracy: [89.8, 90.4, 90.1, 91.3, 92.0, 93.2, 94.8],
      anomalies: [8, 5, 9, 6, 4, 7, 3],
      latency: [175, 162, 158, 149, 141, 135, 128]
    }
  };

  let currentModel = "classifier";
  let currentRange = "7d";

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
    const item = document.createElement("div");
    item.className = "toast";
    item.textContent = message;
    region.appendChild(item);
    window.setTimeout(() => item.remove(), 3000);
  }

  function renderMetrics() {
    const data = modelData[currentModel];

    $("modelStatus").textContent = "Model operational";
    $("modelVersion").textContent = `Version ${data.version} · Demo`;

    $("metricAccuracy").textContent = `${data.accuracy}%`;
    $("metricPrecision").textContent = `${data.precision}%`;
    $("metricRecall").textContent = `${data.recall}%`;
    $("metricF1").textContent = `${data.f1}%`;

    $("anomalySignals").textContent = data.anomalies;
    $("flaggedEvents").textContent = data.flagged;
    $("detectionRate").textContent = `${data.detection}%`;

    $("avgLatency").textContent = `${data.latency} ms`;
    $("p95Latency").textContent = `${data.p95} ms`;
    $("throughput").textContent = data.throughput;

    $("driftScore").textContent = data.drift.toFixed(2);
    $("driftMeter").style.width = `${Math.min(data.drift * 100, 100)}%`;

    const driftStatus = $("driftStatus");
    driftStatus.textContent = data.drift >= 0.18 ? "ELEVATED DRIFT" : data.drift >= 0.1 ? "MONITOR DRIFT" : "LOW DRIFT";
    driftStatus.className = data.drift >= 0.18 ? "ml-drift-badge ml-drift-high" : "ml-drift-badge";

    $("criticalCount").textContent = data.severity[0];
    $("highCount").textContent = data.severity[1];
    $("mediumCount").textContent = data.severity[2];
    $("lowCount").textContent = data.severity[3];

    const total = data.severity.reduce((sum, value) => sum + value, 0);
    $("predictionTotal").textContent = total.toLocaleString("en-IN");

    const percentages = data.severity.map(value => value / total * 100);
    let offset = 0;
    const colors = ["#ee718b", "#e9ae63", "#d9ca79", "#62bfd9"];
    const gradient = percentages.map((percentage, index) => {
      const start = offset;
      offset += percentage;
      return `${colors[index]} ${start}% ${offset}%`;
    }).join(", ");
    $("severityDonut").style.background = `conic-gradient(${gradient})`;
  }

  function makeLineChart(values) {
    const width = 700;
    const height = 245;
    const left = 44;
    const right = 14;
    const top = 16;
    const bottom = 33;
    const chartWidth = width - left - right;
    const chartHeight = height - top - bottom;
    const min = Math.floor(Math.min(...values) - 2);
    const max = Math.ceil(Math.max(...values) + 2);
    const x = index => left + index * chartWidth / (values.length - 1);
    const y = value => top + (max - value) * chartHeight / (max - min);

    const points = values.map((value, index) => `${x(index)},${y(value)}`).join(" ");
    const area = `${left},${height - bottom} ${points} ${width - right},${height - bottom}`;

    const grid = Array.from({ length: 5 }, (_, index) => {
      const value = max - (max - min) * index / 4;
      const py = y(value);
      return `
        <line x1="${left}" y1="${py}" x2="${width-right}" y2="${py}" stroke="#26384f" stroke-dasharray="3 5"/>
        <text x="${left-10}" y="${py+4}" text-anchor="end" fill="#8498b3" font-size="10">${value.toFixed(0)}%</text>
      `;
    }).join("");

    const circles = values.map((value, index) =>
      `<circle cx="${x(index)}" cy="${y(value)}" r="4" fill="#7ea8ff" stroke="#0f1b2c" stroke-width="2"><title>${value}%</title></circle>`
    ).join("");

    const labels = ["01", "02", "03", "04", "05", "06", "07"].map((label, index) =>
      `<text x="${x(index)}" y="${height-9}" text-anchor="middle" fill="#8296b0" font-size="10">${label}</text>`
    ).join("");

    $("accuracyChart").innerHTML = `
      ${grid}
      <polygon points="${area}" fill="rgba(111,153,244,.12)"/>
      <polyline points="${points}" fill="none" stroke="#7ea8ff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
      ${circles}
      ${labels}
    `;
    $("accuracyRangeLabel").textContent = series[currentRange].label;
  }

  function renderBars(values, targetId, suffix = "") {
    const max = Math.max(...values, 1);
    $(targetId).innerHTML = values.map((value, index) => `
      <div class="ml-bar-item">
        <div class="ml-bar-value">${value}${escapeHTML(suffix)}</div>
        <div class="ml-bar-track"><i style="height:${Math.max(7, value/max*100)}%"></i></div>
        <small>${["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][index]}</small>
      </div>
    `).join("");
  }

  function renderLatency(values) {
    const max = Math.max(...values);
    $("latencyChart").innerHTML = values.map((value, index) => `
      <div class="ml-latency-item">
        <div class="ml-latency-track"><i style="height:${value/max*100}%"></i></div>
        <small>${["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][index]}</small>
      </div>
    `).join("");
  }

  function renderHistory() {
    const rows = modelData[currentModel].history;
    $("modelHistoryBody").innerHTML = rows.map(row => `
      <tr>
        <td><b class="ml-version">${escapeHTML(row[0])}</b></td>
        <td>${escapeHTML(row[1])}</td>
        <td>${row[2]}%</td>
        <td>${row[3]}%</td>
        <td>${row[4]}%</td>
        <td>${row[5]}%</td>
        <td><span class="ml-history-status ${row[6] === "Active" ? "active" : ""}">${escapeHTML(row[6])}</span></td>
      </tr>
    `).join("");
  }

  function renderAll() {
    renderMetrics();
    const data = series[currentRange];
    makeLineChart(data.accuracy);
    renderBars(data.anomalies, "anomalyChart");
    renderLatency(data.latency);
    renderHistory();
  }

  function exportReport() {
    const data = modelData[currentModel];
    const rows = [
      ["Metric", "Value"],
      ["Model", data.name],
      ["Version", data.version],
      ["Accuracy", `${data.accuracy}%`],
      ["Precision", `${data.precision}%`],
      ["Recall", `${data.recall}%`],
      ["F1 score", `${data.f1}%`],
      ["Average latency", `${data.latency} ms`],
      ["P95 latency", `${data.p95} ms`],
      ["Throughput", data.throughput],
      ["Drift score", data.drift],
      ["Anomaly signals", data.anomalies],
      ["Flagged events", data.flagged],
      ["Data type", "Illustrative frontend demo data"]
    ];

    const csv = rows.map(row =>
      row.map(value => `"${String(value).replace(/"/g, '""')}"`).join(",")
    ).join("\r\n");

    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `recallops-ml-report-${currentModel}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);

    notify("ML demo report exported.");
  }

  function initialize() {
    $("modelSelect").addEventListener("change", event => {
      currentModel = event.target.value;
      renderAll();
      notify("Model preview changed.");
    });

    $("timeRange").addEventListener("change", event => {
      currentRange = event.target.value;
      renderAll();
      notify("Time window updated.");
    });

    $("refreshMl").addEventListener("click", () => {
      renderAll();
      notify("Demo metrics refreshed.");
    });

    $("exportMl").addEventListener("click", exportReport);

    $("menuToggle")?.addEventListener("click", () => {
      $("sidebar")?.classList.toggle("open");
    });

    renderAll();
  }

  document.addEventListener("DOMContentLoaded", initialize);
})();
