/* RecallOPS AI — Sage Edition
   Real API client and dashboard renderer */

(() => {
    "use strict";

    const root = document.querySelector("#liveRoot");
    const content = document.querySelector("#liveContent");
    const notice = document.querySelector("#liveNotice");

    const page = root.dataset.page;
    const prefix = page === "index" ? "pages/" : "";

    const fields = [
        "cpu_usage",
        "memory_usage",
        "disk_usage",
        "network_latency",
        "error_rate",
        "response_time",
        "active_connections",
        "request_count"
    ];

    const labels = [
        "CPU usage (%)",
        "Memory usage (%)",
        "Disk usage (%)",
        "Network latency (ms)",
        "Error rate (%)",
        "Response time (ms)",
        "Active connections",
        "Request count"
    ];

    const token = key => sessionStorage.getItem(key) || "";

    let config = {};

    /* =====================================
       SHARED UI HELPERS
    ===================================== */

    function node(tag, value, cls) {
        const n = document.createElement(tag);

        if (value !== undefined && value !== null) {
            n.textContent = String(value);
        }

        if (cls) n.className = cls;

        return n;
    }

    function add(parent, ...els) {
        parent.append(...els);
        return parent;
    }

    function say(message, error = false) {
        notice.textContent = message;
        notice.classList.toggle("live-danger", error);
    }

    function chip(value) {
        return node(
            "span",
            value,
            "status-chip " +
            String(value).toLowerCase().replace(/[^a-z]/g, "")
        );
    }

    function panel(title, parent = content) {
        const el = node("section", null, "live-panel");

        if (title) el.append(node("h2", title));

        parent.append(el);

        return el;
    }

    function text(parent, value, cls) {
        parent.append(node("p", value, cls));
    }

    function button(label, handler, primary = false) {
        const b = node(
            "button",
            label,
            "button " +
            (primary ? "button-primary" : "button-secondary")
        );

        b.type = "button";

        b.onclick = async () => {
            b.disabled = true;
            say("Working…");

            try {
                await handler();

                if (notice.textContent === "Working…") {
                    say("Completed.");
                }
            } catch (e) {
                say(e.message, true);
            } finally {
                b.disabled = false;
            }
        };

        return b;
    }

    function field(
        parent,
        label,
        type = "text",
        value = "",
        options = []
    ) {
        const wrap = node("label", null, "live-field");

        wrap.append(node("span", label));

        let el;

        if (type === "textarea") {
            el = node("textarea");
        } else if (type === "select") {
            el = node("select");

            for (const item of options) {
                const o = node(
                    "option",
                    Array.isArray(item) ? item[1] : item
                );

                o.value = Array.isArray(item)
                    ? item[0]
                    : item;

                el.append(o);
            }
        } else {
            el = node("input");
            el.type = type;
        }

        el.value = value;
        el.setAttribute("aria-label", label);

        wrap.append(el);
        parent.append(wrap);

        return el;
    }

    function check(parent, label, checked = false) {
        const l = node("label", null, "live-check");
        const c = node("input");

        c.type = "checkbox";
        c.checked = checked;

        l.append(c, node("span", label));
        parent.append(l);

        return c;
    }

    function jsonbox(parent, obj, title = "Full response") {
        const d = node("details", null, "live-details");

        d.append(
            node("summary", title),
            node("pre", JSON.stringify(obj, null, 2))
        );

        parent.append(d);
    }

    function table(parent, headers, rows) {
        const w = node("div", null, "live-table-wrap");
        const t = node("table", null, "live-table");
        const h = node("thead");
        const r = node("tr");

        headers.forEach(x => r.append(node("th", x)));

        h.append(r);
        t.append(h);

        const body = node("tbody");

        rows.forEach(row => {
            const tr = node("tr");

            row.forEach(x => {
                const td = node("td");

                td.append(
                    x instanceof Node
                        ? x
                        : node("span", x ?? "—")
                );

                tr.append(td);
            });

            body.append(tr);
        });

        t.append(body);
        w.append(t);
        parent.append(w);
    }

    function link(value, url) {
        const a = node("a", value, "live-link");
        a.href = url;
        return a;
    }

    /* =====================================
       BACKEND API
    ===================================== */

    async function api(
        path,
        method = "GET",
        data,
        extra = {}
    ) {
        const controller = new AbortController();

        const timeout = setTimeout(
            () => controller.abort(),
            120000
        );

        const headers = {
            Accept: "application/json",
            ...extra
        };

        if (data !== undefined) {
            headers["Content-Type"] = "application/json";
        }

        try {
            const res = await fetch(path, {
                method,
                headers,
                body: data === undefined
                    ? undefined
                    : JSON.stringify(data),
                signal: controller.signal
            });

            const out = await res.json().catch(() => ({}));

            if (!res.ok) {
                throw Error(
                    out.error ||
                    out.message ||
                    "HTTP " + res.status
                );
            }

            return out;
        } finally {
            clearTimeout(timeout);
        }
    }

    const telemetryHeaders = () => ({
        "X-Telemetry-Token": token("recallops_telemetry")
    });

    const verifyHeaders = () => ({
        "X-Verification-Token": token("recallops_verification")
    });

    async function incidents() {
        return (await api("/api/incidents/")).incidents;
    }

    const endpoint = id =>
        "/api/incidents/" + encodeURIComponent(id);

    function requireText(el, name) {
        if (!el.value.trim()) {
            throw Error(name + " is required.");
        }

        return el.value.trim();
    }

    function timestamp(x) {
        if (!x) return "—";

        const d = new Date(x);

        return Number.isNaN(d.valueOf())
            ? "—"
            : d.toLocaleString();
    }

    function selector(parent, records) {
        return field(
            parent,
            "Incident",
            "select",
            new URLSearchParams(location.search).get("incident")
                || records[0]?.id
                || "",
            records.map(i => [i.id, i.title])
        );
    }

    /* =====================================
       AI INVESTIGATION REPORT
    ===================================== */

    function renderReport(parent, r) {
        parent.replaceChildren(
            node("h2", "Investigation results")
        );

        text(
            parent,
            "Status: " + r.status +
            " · Severity: " + r.final_severity +
            " · " + (r.ai_provider || "AI") +
            " · " + (r.memory_provider || "memory"),
            "live-sub"
        );

        const c = r.ml_analysis?.classification?.result;

        if (c) {
            text(
                parent,
                "ML classification: " +
                c.incident_type +
                " (" + c.confidence +
                "% model score; synthetic training data)"
            );
        }

        const modules = node(
            "div",
            null,
            "analysis-modules"
        );

        parent.append(modules);

        for (const [name, status] of Object.entries(
            r.module_status || {}
        )) {
            const item = node(
                "div",
                null,
                "analysis-module"
            );

            item.append(
                node("span", name.replaceAll("_", " ")),
                chip(status)
            );

            modules.append(item);
        }

        const results = r.ml_analysis || {};

        const anomaly = results.anomaly_detection?.result;
        const severity = results.severity_prediction?.result;
        const failure = results.failure_prediction?.result;

        const modelCards = node("div", null, "live-grid");

        parent.append(modelCards);

        const cards = [
            [
                "Incident type",
                c?.incident_type,
                c
                    ? "Model score: " + c.confidence + "%"
                    : "No result"
            ],
            [
                "Anomaly",
                anomaly?.status,
                anomaly
                    ? "Score: " + anomaly.anomaly_score
                    : "Requires current metrics"
            ],
            [
                "ML severity",
                severity?.severity,
                severity
                    ? "Model score: " + severity.confidence + "%"
                    : "Requires current metrics"
            ],
            [
                "Failure risk",
                failure ? failure.failure_risk + "%" : null,
                failure
                    ? failure.risk_level +
                      " · " +
                      failure.prediction_horizon_minutes +
                      " min horizon"
                    : "Requires valid history and no ongoing incident"
            ]
        ];

        for (const [label, value, detail] of cards) {
            const card = panel(label, modelCards);

            text(card, value ?? "Unavailable", "model-value");
            text(card, detail, "live-muted");
        }

        text(
            parent,
            "Model scores come from models trained on synthetic data; do not treat them as confirmed operational probabilities.",
            "live-muted"
        );

        const a = r.ai_analysis?.result;

        if (a) {
            parent.append(node("h2", a.incident_title));

            text(parent, a.summary);

            text(
                parent,
                "Probable cause (unconfirmed): " +
                a.probable_root_cause
            );

            const sections = [
                ["alternative_causes", "Alternative causes"],
                ["diagnostic_steps", "Diagnostic steps"],
                ["recommended_solutions", "Recommended solutions"],
                ["preventive_measures", "Prevention"]
            ];

            for (const [k, label] of sections) {
                parent.append(node("h3", label));

                const ul = node("ul");

                (a[k] || []).forEach(x => {
                    ul.append(node("li", x));
                });

                parent.append(ul);
            }
        } else {
            text(
                parent,
                "AI provider unavailable; inspect the successful ML modules below.",
                "live-danger"
            );
        }

        text(
            parent,
            "Retrieved memories: " + r.memory_count +
            " · Human review required. No automatic remediation.",
            "live-sub"
        );

        if (r.historical_memories?.length) {
            jsonbox(
                parent,
                r.historical_memories,
                "Recalled memory"
            );
        }

        jsonbox(
            parent,
            r,
            "Module results, alerts and full analysis"
        );

        parent.append(
            button("Export investigation JSON", () => {
                const a = node("a");

                const u = URL.createObjectURL(
                    new Blob(
                        [JSON.stringify(r, null, 2)],
                        { type: "application/json" }
                    )
                );

                a.href = u;
                a.download = "recallops-investigation.json";
                a.click();

                setTimeout(() => URL.revokeObjectURL(u), 1000);
            })
        );
    }

    /* =====================================
       SAGE DASHBOARD
    ===================================== */

    async function sageDashboard() {
        const data = await incidents();

        const active = data.filter(x =>
            ["open", "investigating"].includes(x.status)
        );

        const resolved = data.filter(x =>
            ["resolved", "closed"].includes(x.status)
        );

        const high = active.filter(x =>
            ["high", "critical"].includes(x.severity)
        );

        const heading = document.querySelector(".page-heading");

        heading.querySelector("h1").textContent =
            "Operations overview";

        heading.querySelector(".subheading").textContent =
            "Here is your incident health and operational activity.";

        const date = node(
            "span",
            new Date().toLocaleDateString(
                undefined,
                { dateStyle: "full" }
            ),
            "sage-date"
        );

        heading.append(date);

        const summary = node("div", null, "sage-summary");

        content.append(summary);

        const kpis = [
            ["◇", "Active incidents", active.length],
            ["△", "High / critical", high.length],
            [
                "✓",
                "Resolution rate",
                data.length
                    ? Math.round(resolved.length / data.length * 100) + "%"
                    : "—"
            ],
            ["◷", "Avg. response", "—"]
        ];

        for (const [icon, label, value] of kpis) {
            const card = panel("", summary);
            const copy = node("div");

            copy.append(
                node("div", value, "live-value"),
                node("span", label)
            );

            card.append(
                node("span", icon, "sage-kpi-icon"),
                copy
            );

            if (label === "Avg. response") {
                card.title =
                    "First response timestamps are not recorded.";
            }
        }

        const grid = node("div", null, "sage-dashboard");

        content.append(grid);

        const colors = [
            "#78947a",
            "#cc916e",
            "#8ba4b6",
            "#d9bb80",
            "#b7b9b2"
        ];

        /* Incident trend */

        const days = Array.from(
            { length: 7 },
            (_, i) => {
                const d = new Date();

                d.setHours(0, 0, 0, 0);
                d.setDate(d.getDate() - 6 + i);

                return d;
            }
        );

        const counts = days.map(d =>
            data.filter(x => {
                const t = new Date(x.created_at);

                return t >= d && t < new Date(
                    d.getFullYear(),
                    d.getMonth(),
                    d.getDate() + 1
                );
            }).length
        );

        const trend = panel("Incident trend", grid);

        trend.classList.add("sage-trend");

        const ns = "http://www.w3.org/2000/svg";

        function svgEl(tag, attrs, label) {
            const e = document.createElementNS(ns, tag);

            Object.entries(attrs).forEach(([k, v]) => {
                e.setAttribute(k, v);
            });

            if (label !== undefined) {
                e.textContent = label;
            }

            return e;
        }

        const svg = svgEl("svg", {
            viewBox: "0 0 440 170",
            role: "img",
            "aria-label":
                "Incidents opened in the last seven days: " +
                counts.join(", ")
        });

        const max = Math.max(4, ...counts);

        const points = counts.map((v, i) => [
            38 + i * 63,
            135 - v / max * 110
        ]);

        for (let i = 0; i <= 4; i++) {
            const y = 135 - i * 27.5;

            svg.append(
                svgEl("line", {
                    x1: 38,
                    x2: 416,
                    y1: y,
                    y2: y,
                    stroke: "#e5dfd6"
                }),
                svgEl("text", {
                    x: 30,
                    y: y + 4,
                    "text-anchor": "end",
                    "font-size": 10
                }, Math.round(max * i / 4))
            );
        }

        svg.append(
            svgEl("polygon", {
                points:
                    "38,135 " +
                    points.map(p => p.join(",")).join(" ") +
                    " 416,135",
                fill: "#e1e9dd"
            }),
            svgEl("polyline", {
                points: points.map(p => p.join(",")).join(" "),
                fill: "none",
                stroke: "#56765a",
                "stroke-width": 2
            })
        );

        points.forEach(([x, y], i) => {
            svg.append(
                svgEl("circle", {
                    cx: x,
                    cy: y,
                    r: 3,
                    fill: "#faf8f2",
                    stroke: "#56765a",
                    "stroke-width": 2
                }),
                svgEl("text", {
                    x,
                    y: 155,
                    "text-anchor": "middle",
                    "font-size": 11
                }, days[i].toLocaleDateString(
                    undefined,
                    { weekday: "short" }
                ))
            );
        });

        trend.append(svg);

        /* Incidents by type */

        const types = panel("Incidents by type", grid);

        types.classList.add("sage-types");

        const groups = {};

        data.forEach(x => {
            const k = x.category || "Unclassified";

            groups[k] = (groups[k] || 0) + 1;
        });

        const sorted = Object.entries(groups)
            .sort((a, b) => b[1] - a[1]);

        const top = sorted.slice(0, 4);

        if (sorted.length > 4) {
            top.push([
                "Other",
                sorted.slice(4).reduce(
                    (s, x) => s + x[1],
                    0
                )
            ]);
        }

        let offset = 0;

        const stops = top.map(([k, n], i) => {
            const start = offset;

            offset += n / data.length * 100;

            return `${colors[i]} ${start}% ${offset}%`;
        });

        const donut = node("div", null, "sage-donut");

        donut.style.background = stops.length
            ? "conic-gradient(" + stops.join(",") + ")"
            : "#e5dfd6";

        donut.append(node("strong", data.length));

        types.append(donut);

        top.forEach(([k, n], i) => {
            const row = node("div", null, "sage-legend");
            const dot = node("i");

            dot.style.background = colors[i];

            row.append(
                dot,
                node("span", k),
                node(
                    "b",
                    Math.round(n / data.length * 100) + "%"
                )
            );

            types.append(row);
        });

        /* AI insights */

        const insights = panel("AI insights", grid);

        insights.classList.add("sage-insights");

        text(
            insights,
            `${high.length} active high or critical incidents require review.`
        );

        text(
            insights,
            "Run an investigation to obtain AI analysis and historical memory."
        );

        insights.append(
            link(
                "Open investigation →",
                prefix + "ai-workspace.html"
            )
        );

        /* Recent incidents */

        const recent = panel("Recent incidents", grid);

        recent.classList.add("sage-recent");

        const search = field(
            recent,
            "Search incidents",
            "search"
        );

        const output = node("div");

        recent.append(output);

        function render() {
            output.replaceChildren();

            const q = search.value.toLowerCase();

            const rows = data.filter(x =>
                [x.title, x.service_name, x.id].some(v =>
                    String(v || "").toLowerCase().includes(q)
                )
            );

            if (!rows.length) {
                text(
                    output,
                    "No matching incidents.",
                    "empty-state"
                );

                return;
            }

            table(
                output,
                ["ID", "Title", "Service", "Severity", "Opened", "Status"],
                rows.slice(0, 6).map(x => [
                    String(x.id).slice(0, 8),
                    link(
                        x.title,
                        prefix + "incidents.html?incident=" +
                        encodeURIComponent(x.id)
                    ),
                    x.service_name,
                    chip(x.severity),
                    timestamp(x.created_at),
                    chip(x.status)
                ])
            );
        }

        search.addEventListener("input", render);

        render();

        recent.append(
            link("View all →", prefix + "incidents.html")
        );

        /* System health */

        const health = panel("System health", grid);

        health.classList.add("sage-health");

        const healthOut = node("div");

        health.append(healthOut);

        text(healthOut, "Load measured host telemetry.");

        health.append(
            button("Load latest", async () => {
                const r = await api(
                    "/api/telemetry/latest",
                    "GET",
                    undefined,
                    telemetryHeaders()
                );

                healthOut.replaceChildren();

                const metrics = [
                    ["cpu_usage", "CPU usage"],
                    ["memory_usage", "Memory usage"],
                    ["disk_usage", "Disk usage"]
                ];

                for (const [k, label] of metrics) {
                    const v = r.telemetry?.metrics?.[k];

                    text(
                        healthOut,
                        label + ": " +
                        (v == null ? "Unavailable" : v + "%")
                    );

                    if (v != null) {
                        const b = node("div", null, "live-bar");
                        const i = node("i");

                        i.style.width =
                            Math.max(
                                0,
                                Math.min(100, Number(v))
                            ) + "%";

                        b.append(i);
                        healthOut.append(b);
                    }
                }
            })
        );

        if (config.telemetry_enabled) {
            health.append(
                button("Collect observation", async () => {
                    await api(
                        "/api/telemetry/collect",
                        "POST",
                        {},
                        telemetryHeaders()
                    );

                    say("Observation collected. Select Load latest.");
                })
            );
        }

        /* Quick actions */

        const quick = panel("Quick actions", grid);

        quick.classList.add("sage-quick");

        const actions = node("div", null, "workflow");

        quick.append(actions);

        const quickLinks = [
            ["Log incident", "incidents.html"],
            ["Run analysis", "log-analyzer.html"],
            ["Recall similar", "memory-explorer.html"],
            ["Model reports", "ml-analytics.html"]
        ];

        for (const [label, url] of quickLinks) {
            actions.append(link(label, prefix + url));
        }

        /* Resolution overview */

        const resolution = panel("Resolution overview", grid);

        resolution.classList.add("sage-resolution");

        for (const [label, n] of [
            ["Resolved / closed", resolved.length],
            ["Active", active.length]
        ]) {
            text(resolution, label + " · " + n);

            const b = node("div", null, "live-bar");
            const i = node("i");

            i.style.width =
                (data.length ? n / data.length * 100 : 0) + "%";

            b.append(i);
            resolution.append(b);
        }

        text(
            resolution,
            "All stored incidents; exact resolution timestamps are not recorded.",
            "live-muted"
        );

        /* Activity timeline */

        const timeline = panel("Activity timeline", grid);

        timeline.classList.add("sage-timeline");

        for (const x of data.slice(0, 5)) {
            const row = node("div", null, "sage-event");

            row.append(
                node("strong", x.title),
                node("small", "Created " + timestamp(x.created_at))
            );

            timeline.append(row);
        }

        if (!data.length) {
            text(timeline, "No recorded incidents.");
        }

        /* Workspace connections */

        const connections = panel("Workspace connections", grid);

        connections.classList.add("sage-connections");

        for (const [k, v] of [
            ["Database", config.database],
            ["AI", config.ai_provider],
            ["Memory", config.memory_provider]
        ]) {
            text(connections, k + ": " + (v || "Unavailable"));
        }

        connections.append(
            link(
                "Connection settings →",
                prefix + "settings.html"
            )
        );
    }

    const dashboard = sageDashboard;

    /* =====================================
       INCIDENT MANAGEMENT
    ===================================== */

    async function incidentPage() {
        const form = panel("Create incident");

        const title = field(form, "Title");
        const desc = field(form, "Description", "textarea");
        const service = field(form, "Service");

        const sev = field(
            form,
            "Severity",
            "select",
            "medium",
            ["low", "medium", "high", "critical"]
        );

        form.append(
            button("Create incident", async () => {
                const created = await api(
                    "/api/incidents/",
                    "POST",
                    {
                        title: requireText(title, "Title"),
                        description: requireText(desc, "Description"),
                        service_name: service.value,
                        severity: sev.value
                    }
                );

                location.href = "?incident=" + created.incident.id;
            }, true)
        );

        const rows = await incidents();
        const list = panel("Incident records");

        if (!rows.length) {
            text(list, "No incidents recorded.");
            return;
        }

        const toolbar = node("div", null, "section-toolbar");

        list.append(toolbar);

        const search = field(toolbar, "Search incidents", "search");

        const filter = field(
            toolbar,
            "Status",
            "select",
            "",
            [
                ["", "All statuses"],
                "open",
                "investigating",
                "resolved",
                "closed"
            ]
        );

        const result = node("div");

        list.append(result);

        const update = () => {
            result.replaceChildren();

            const q = search.value.trim().toLowerCase();

            const filtered = rows.filter(x =>
                (!filter.value || x.status === filter.value) &&
                [x.title, x.description, x.service_name].some(v =>
                    String(v || "").toLowerCase().includes(q)
                )
            );

            if (!filtered.length) {
                text(result, "No matching incidents.", "empty-state");
            } else {
                table(
                    result,
                    ["Title", "Severity", "Status", "Action"],
                    filtered.map(x => [
                        x.title,
                        chip(x.severity),
                        chip(x.status),
                        link(
                            "Open",
                            "?incident=" + encodeURIComponent(x.id)
                        )
                    ])
                );
            }
        };

        search.addEventListener("input", update);
        filter.addEventListener("change", update);

        update();

        const id = new URLSearchParams(location.search)
            .get("incident");

        if (!id) return;

        const d = (await api(endpoint(id))).incident;
        const p = panel(d.title);

        text(p, d.description);

        const st = field(
            p,
            "Status",
            "select",
            d.status,
            ["open", "investigating", "resolved", "closed"]
        );

        const severity = field(
            p,
            "Severity",
            "select",
            d.severity,
            ["low", "medium", "high", "critical"]
        );

        p.append(
            button("Save status", async () => {
                await api(endpoint(id), "PUT", {
                    status: st.value,
                    severity: severity.value
                });

                location.reload();
            }, true),

            button("Delete incident", async () => {
                if (!confirm(
                    "Delete this incident and its linked records?"
                )) return;

                await api(endpoint(id), "DELETE");

                location.href = "incidents.html";
            })
        );

        p.append(node("p", null));

        p.append(
            link(
                "Investigate and record feedback",
                "ai-workspace.html?incident=" + id
            )
        );

        const logs = panel("Logs");

        const log = field(logs, "Add log", "textarea");

        logs.append(
            button("Save log", async () => {
                await api(endpoint(id) + "/logs", "POST", {
                    log_message: requireText(log, "Log"),
                    log_level: "INFO",
                    source: "manual"
                });

                location.reload();
            })
        );

        const results = await Promise.all([
            api(endpoint(id) + "/logs"),
            api(endpoint(id) + "/predictions"),
            api(endpoint(id) + "/resolutions")
        ]);

        for (const [i, name, key] of [
            [0, "Saved logs", "logs"],
            [1, "Saved predictions", "predictions"],
            [2, "Saved resolutions", "resolutions"]
        ]) {
            jsonbox(panel(name), results[i][key], name);
        }
    }

    /* =====================================
       LOG ANALYZER AND AI WORKSPACE
    ===================================== */

    async function analyzePage(workspace = false) {
        const data = await incidents();
        const p = panel("Incident context");

        if (workspace && !data.length) {
            text(p, "Create an incident first.");

            p.append(link("Create incident", "incidents.html"));

            return;
        }

        const existing = field(
            p,
            "Existing incident (optional for log analyzer)",
            "select",
            new URLSearchParams(location.search).get("incident") || "",
            [
                ...(!workspace ? [["", "Create new incident"]] : []),
                ...data.map(i => [i.id, i.title])
            ]
        );

        if (workspace && !existing.value) {
            existing.value = data[0].id;
        }

        const title = field(
            p,
            "New incident title",
            "text",
            "Log investigation"
        );

        const source = field(
            p,
            "Error logs / incident description",
            "textarea"
        );

        const populate = () => {
            const i = data.find(x => x.id === existing.value);

            source.value = i ? i.description : "";
            title.disabled = !!i;
        };

        existing.onchange = populate;

        populate();

        const memory = check(
            p,
            "Retrieve historical memory",
            true
        );

        const ongoing = check(
            p,
            "An incident is already occurring",
            true
        );

        const metrics = panel("Optional ML telemetry");

        const enabled = check(
            metrics,
            "Include all eight current metrics"
        );

        const grid = node("div", null, "live-grid");

        metrics.append(grid);

        const inputs = fields.map((f, i) =>
            field(grid, labels[i], "number")
        );

        const history = field(
            metrics,
            "Historical metrics JSON (10–1440 consecutive one-minute observations; optional)",
            "textarea"
        );

        text(
            metrics,
            "Supply real measurements only. Missing inputs are skipped; estimates are not presented as live data.",
            "live-muted"
        );

        const response = panel("Investigation results");

        text(response, "Run analysis to display results.");

        let lastId = existing.value;

        p.append(
            button("Analyze and save", async () => {
                const error_log = requireText(source, "Error log");

                if (error_log.length > 20000) {
                    throw Error(
                        "Maximum log length is 20,000 characters."
                    );
                }

                const body = {
                    error_log,
                    use_memory: memory.checked,
                    ongoing_failure: ongoing.checked
                };

                if (enabled.checked) {
                    body.metrics = Object.fromEntries(
                        fields.map((f, i) => [
                            f,
                            Number(requireText(inputs[i], labels[i]))
                        ])
                    );
                }

                if (history.value.trim()) {
                    try {
                        body.metrics_history = JSON.parse(history.value);
                    } catch {
                        throw Error("History must be valid JSON.");
                    }

                    if (ongoing.checked) {
                        throw Error(
                            "Uncheck ongoing incident to request future failure prediction."
                        );
                    }
                }

                lastId = existing.value;

                if (!lastId) {
                    const r = await api(
                        "/api/incidents/",
                        "POST",
                        {
                            title: requireText(title, "Title"),
                            description: error_log,
                            category: "Unknown",
                            severity: "medium"
                        }
                    );

                    lastId = r.incident.id;

                    existing.add(
                        new Option(r.incident.title, lastId)
                    );

                    existing.value = lastId;
                    title.disabled = true;
                }

                await api(endpoint(lastId) + "/logs", "POST", {
                    log_message: error_log,
                    log_level: "ERROR",
                    source: "manual"
                });

                const result = await api(
                    endpoint(lastId) + "/analyze",
                    "POST",
                    body
                );

                renderReport(response, result.analysis);

                say("Analysis saved to incident " + lastId);
            }, true)
        );

        if (!workspace) {
            response.append(
                link(
                    "Review and learn from an incident",
                    "ai-workspace.html"
                )
            );

            return;
        }

        /* Verified feedback and Hindsight learning */

        const feedback = panel("Verified feedback and learning");

        text(
            feedback,
            "Synthetic / hackathon feedback only. Verification token required. Successful and failed attempts are retained separately."
        );

        const cause = field(feedback, "Verified root cause");

        const solution = field(
            feedback,
            "Attempted solution",
            "textarea"
        );

        const notes = field(
            feedback,
            "Engineer notes",
            "textarea"
        );

        const success = check(feedback, "Solution succeeded");

        const verified = check(
            feedback,
            "I verified this synthetic outcome"
        );

        let saved = null;

        existing.addEventListener("change", () => {
            saved = null;
            cause.value = "";
            solution.value = "";
            notes.value = "";
            verified.checked = false;
            success.checked = false;
        });

        feedback.append(
            button("Save verified resolution", async () => {
                lastId = existing.value;

                if (!lastId) {
                    throw Error("Choose an incident.");
                }

                if (!verified.checked) {
                    throw Error("Verify the outcome before saving.");
                }

                const r = await api(
                    endpoint(lastId) + "/resolutions",
                    "POST",
                    {
                        root_cause: requireText(cause, "Root cause"),
                        resolution_steps: requireText(solution, "Solution"),
                        verified: true
                    },
                    verifyHeaders()
                );

                saved = {
                    id: r.resolution.id,
                    incident: lastId
                };

                say(
                    "Verified resolution saved. Select Learn to retain the outcome."
                );
            }, true),

            button("Learn from saved resolution", async () => {
                if (!saved || saved.incident !== existing.value) {
                    throw Error(
                        "Save a verified resolution for the selected incident first."
                    );
                }

                const r = await api(
                    endpoint(saved.incident) +
                    "/resolutions/" +
                    saved.id +
                    "/learn",
                    "POST",
                    {
                        successful: success.checked,
                        engineer_notes: notes.value,
                        synthetic: true
                    },
                    verifyHeaders()
                );

                jsonbox(feedback, r, "Learning receipt");

                say(
                    r.duplicate
                        ? "Already learned; no duplicate write."
                        : "Feedback retained successfully."
                );
            })
        );
    }

    /* =====================================
       HINDSIGHT MEMORY EXPLORER
    ===================================== */

    async function memoryPage() {
        const p = panel("Search historical memory");

        const q = field(p, "Search query");

        const out = panel("Matching memories");

        text(
            out,
            "Search for related incidents or attempted solutions. Configure the telemetry / memory token in Settings."
        );

        p.append(
            button("Search", async () => {
                const r = await api(
                    "/api/memory/search?q=" +
                    encodeURIComponent(requireText(q, "Query")),
                    "GET",
                    undefined,
                    telemetryHeaders()
                );

                out.replaceChildren(
                    node(
                        "h2",
                        r.memory_count + " retrieved memory entries"
                    )
                );

                if (!r.memories.length) {
                    text(out, "No matching memory.");
                }

                r.memories.forEach(m => {
                    out.append(node("pre", m));
                });

                say("Memory search completed.");
            }, true)
        );
    }

    /* =====================================
       ML ANALYTICS
    ===================================== */

    async function mlPage() {
        const report = await api("/api/ml/metrics");

        const p = panel("Model evaluation · synthetic holdout");

        text(
            p,
            "Generated " + timestamp(report.generated_at) +
            " · scikit-learn " + report.scikit_learn_version +
            " · Not validated on real production incidents.",
            "live-muted"
        );

        const grid = node("div", null, "live-grid");

        content.append(grid);

        Object.entries(report.models).forEach(([name, m]) => {
            const box = panel(name.replaceAll("_", " "), grid);

            text(
                box,
                m.test_records + " test observations",
                "live-muted"
            );

            for (const metric of [
                "accuracy",
                "precision",
                "recall",
                "f1_score"
            ]) {
                text(
                    box,
                    metric.replace("_", " ") +
                    ": " + m[metric] + "%"
                );

                const b = node("div", null, "live-bar");
                const i = node("i");

                i.style.width =
                    Math.max(0, Math.min(100, m[metric])) + "%";

                b.append(i);
                box.append(b);
            }

            jsonbox(
                box,
                {
                    labels: m.labels,
                    matrix: m.confusion_matrix,
                    classification_report: m.classification_report
                },
                "Confusion matrix and class metrics"
            );
        });

        p.append(
            button("Export evaluation JSON", () => {
                const a = node("a");

                const u = URL.createObjectURL(
                    new Blob(
                        [JSON.stringify(report, null, 2)],
                        { type: "application/json" }
                    )
                );

                a.href = u;
                a.download = "ml_evaluation.json";

                a.click();

                setTimeout(() => URL.revokeObjectURL(u), 1000);
            })
        );

        /* Telemetry prediction */

        const t = panel("Telemetry prediction");

        const hist = field(
            t,
            "Historical observations JSON",
            "textarea"
        );

        const out = node("div");

        t.append(
            button("Predict from metrics", async () => {
                let history;

                try {
                    history = JSON.parse(
                        requireText(hist, "History")
                    );
                } catch {
                    throw Error("Provide valid observation JSON.");
                }

                const r = await api(
                    "/api/telemetry/predict",
                    "POST",
                    { history },
                    telemetryHeaders()
                );

                out.replaceChildren();

                jsonbox(out, r, "Prediction and alert results");
            }, true),
            out
        );

        /* Stored alerts */

        const a = panel("Stored alerts");
        const aout = node("div");

        a.append(
            button("Load alerts", async () => {
                const r = await api(
                    "/api/telemetry/alerts",
                    "GET",
                    undefined,
                    telemetryHeaders()
                );

                aout.replaceChildren();

                if (!r.alerts.length) {
                    text(aout, "No alerts.");
                } else {
                    for (const entry of r.alerts) {
                        const b = node("div", null, "live-panel");

                        jsonbox(b, entry, "Alert");

                        if (
                            entry.alert_id &&
                            entry.status === "open"
                        ) {
                            b.append(
                                button("Acknowledge", async () => {
                                    await api(
                                        "/api/telemetry/alerts/" +
                                        entry.alert_id +
                                        "/acknowledge",
                                        "POST",
                                        {},
                                        telemetryHeaders()
                                    );

                                    b.append(
                                        node("p", "Acknowledged")
                                    );
                                })
                            );
                        }

                        aout.append(b);
                    }
                }
            }),
            aout
        );
    }

    /* =====================================
       SETTINGS
    ===================================== */

    async function settings() {
        const p = panel("Service configuration");

        table(
            p,
            ["Component", "Configured mode"],
            Object.entries(config)
        );

        const health = panel("Connection checks");

        health.append(
            button("Check database & API", async () => {
                const h = await api("/api/health");

                const t = await api("/api/database/tables");

                jsonbox(
                    health,
                    { health: h, tables: t },
                    "Health response"
                );
            }, true)
        );

        const s = panel(
            "Protected API tokens · current browser session"
        );

        text(
            s,
            "Copy the two generated tokens from your private local .env. Never paste Groq, Hindsight or database secrets here.",
            "live-muted"
        );

        const v = field(
            s,
            "Feedback verification token",
            "password",
            token("recallops_verification")
        );

        const t = field(
            s,
            "Telemetry / memory token",
            "password",
            token("recallops_telemetry")
        );

        s.append(
            button("Save session tokens", () => {
                sessionStorage.setItem(
                    "recallops_verification",
                    v.value
                );

                sessionStorage.setItem(
                    "recallops_telemetry",
                    t.value
                );

                say("Tokens saved for this browser session.");
            }, true),

            button("Clear", () => {
                sessionStorage.removeItem("recallops_verification");
                sessionStorage.removeItem("recallops_telemetry");

                v.value = t.value = "";

                say("Tokens cleared.");
            })
        );
    }

    /* =====================================
       MOBILE NAVIGATION
    ===================================== */

    const menu = document.querySelector("#menuToggle");
    const sidebar = document.querySelector("#sidebar");

    function closeMenu() {
        sidebar.classList.remove("open");

        menu?.setAttribute("aria-expanded", "false");
    }

    menu?.addEventListener("click", () => {
        const open = sidebar.classList.toggle("open");

        menu.setAttribute("aria-expanded", String(open));
    });

    document.addEventListener("keydown", e => {
        if (e.key === "Escape") closeMenu();
    });

    document.addEventListener("click", e => {
        if (
            sidebar.classList.contains("open") &&
            !sidebar.contains(e.target) &&
            !menu.contains(e.target)
        ) {
            closeMenu();
        }
    });

    /* =====================================
       PAGE INITIALIZATION
    ===================================== */

    const descriptions = {
        index:
            "Live incident records and host telemetry.",

        incidents:
            "Create, update, inspect and remove incident records.",

        "log-analyzer":
            "Run the integrated ML and diagnostic engine on your own logs.",

        "ai-workspace":
            "Investigate incidents and learn from verified synthetic outcomes.",

        "memory-explorer":
            "Search the configured memory provider.",

        "ml-analytics":
            "Actual model evaluation, telemetry prediction and alerts.",

        settings:
            "Check service configuration and set local session tokens."
    };

    document.querySelector("#pageDescription").textContent =
        descriptions[page];

    text(content, "Loading workspace…", "live-muted");

    (async () => {
        try {
            config = await api("/api/config");

            await api("/api/health");

            document.querySelector("#modeLabel").textContent =
                config.mode === "demo"
                    ? "LOCAL DEMO"
                    : "CLOUD WORKSPACE";

            document.querySelector("#liveConnection").textContent =
                "Connected";

            document.querySelector(".pulse-dot")
                ?.classList.add("connected");

            const f = {
                index: dashboard,
                incidents: incidentPage,
                "log-analyzer": () => analyzePage(false),
                "ai-workspace": () => analyzePage(true),
                "memory-explorer": memoryPage,
                "ml-analytics": mlPage,
                settings
            };

            content.replaceChildren();

            await f[page]();
        } catch (e) {
            say(e.message, true);

            document.querySelector("#liveConnection").textContent =
                "Check API";
        }
    })();

})();