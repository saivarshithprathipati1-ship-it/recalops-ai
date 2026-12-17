"""Offline diagnostic suggestions, not an LLM or confirmed root causes."""
def diagnose(log, memories):
    # Ignore appended ML observations; the classifier may return a category for
    # arbitrary text, which is not proof of a diagnosis.
    source = log.split("\n\nML OBSERVATIONS:", 1)[0]
    value = source.lower()
    categories = [
        (("postgres", "database", "connection pool", "sqlstate"), "Database", "Connection pressure, unavailable database or slow queries", ["Inspect database connectivity and read-only pool metrics.", "Review recent deployments and connection lifecycle."], ["If a leak is confirmed, ensure connections are returned to the pool.", "Review capacity with the database owner."]),
        (("out of memory", "oom", "memory leak", "heap"), "Memory", "Memory pressure or a resource leak", ["Compare memory usage over time.", "Inspect process memory and recent changes."], ["Identify the growing allocation and test a fix before rollout."]),
        (("disk full", "no space", "disk", "filesystem"), "Storage", "Storage capacity or I/O issues", ["Check free disk space and storage latency.", "Review logs and retention policies."], ["Plan safe retention cleanup or capacity expansion with owner approval."]),
        (("network", "dns", "connection refused", "packet loss"), "Network", "Connectivity, DNS or upstream availability", ["Check DNS resolution and the configured service endpoint.", "Review network and upstream service health."], ["Correct the confirmed configuration or upstream fault with approval."]),
        (("cpu", "load average"), "CPU", "CPU saturation or expensive work", ["Inspect CPU utilization and busy processes.", "Compare traffic and workload trends."], ["Optimize confirmed expensive work and review capacity."]),
        (("traceback", "exception", "500", "crash", "error"), "Application", "Application error or dependency failure", ["Inspect complete stack trace and correlated logs.", "Review recent deployments and dependencies."], ["Reproduce the error in a test environment and fix the confirmed cause."]),
    ]
    category, root, steps, solutions = "Unknown", "Insufficient evidence to identify a probable root cause.", ["Collect full logs, service name, recent changes and metrics."], ["Investigate the evidence before making changes."]
    for keywords, cat, cause, checks, fixes in categories:
        if any(keyword in value for keyword in keywords):
            category, root, steps, solutions = cat, cause, checks, fixes
            break
    severity = "High" if any(w in value for w in ("error", "failure", "exhaust", "crash", "out of memory", "unavailable")) else "Medium" if "warning" in value else "Low"
    if category == "Unknown":
        severity = "Medium"
    if memories:
        steps.append("Review retrieved historical feedback and verify that its evidence matches this incident. Synthetic memories are not production evidence.")
    return {"incident_title": category + " diagnostic review", "category": category,
            "severity": severity, "summary": "Offline rule-based diagnostic suggestions; root cause is unconfirmed.",
            "probable_root_cause": root, "alternative_causes": ["Recent deployment, configuration or dependency changes"],
            "diagnostic_steps": steps, "recommended_solutions": solutions,
            "preventive_measures": ["Monitor service health and record verified outcomes."],
            "memory_used": bool(memories), "requires_human_review": True,
            "analysis_provider": "local_rules"}
