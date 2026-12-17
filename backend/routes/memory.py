from hmac import compare_digest

from flask import Blueprint, current_app, jsonify, request

from backend.ml.predict import redact_text


memory_bp = Blueprint("memory", __name__, url_prefix="/api/memory")


def authorized_memory_request():
    expected = current_app.config.get("TELEMETRY_AUTH_TOKEN", "")
    if not expected:
        return False
    provided = request.headers.get("X-Telemetry-Token", "")
    return bool(provided) and compare_digest(provided, expected)


@memory_bp.route("/search", methods=["GET"])
def search_memory():
    if not authorized_memory_request():
        return jsonify({"error": "Memory search authentication required"}), 401
    query = request.args.get("q", "").strip()
    if not query or len(query) > 1000:
        return jsonify({"error": "A query between 1 and 1000 characters is required"}), 400
    try:
        from backend.memory.hindsight_client import recall_incidents
        memories = [redact_text(item) for item in recall_incidents(query)]
        memories = list(dict.fromkeys(memories))
        return jsonify({"query": query, "memories": memories, "memory_count": len(memories)}), 200
    except Exception:
        current_app.logger.exception("Memory search failed")
        return jsonify({"error": "Memory service unavailable", "memories": [], "memory_count": 0}), 503
