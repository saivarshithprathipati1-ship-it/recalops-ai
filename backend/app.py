from backend.routes.ml_analytics import ml_analytics_bp
from flask import Flask, jsonify, g, send_from_directory, request
from flask_cors import CORS
from sqlalchemy import text, inspect
from pathlib import Path
from backend.routes.telemetry import telemetry_bp

from backend.config import Config
from backend.database import engine, SessionLocal, initialize_database, MODE

from backend.routes.incidents import incidents_bp
from backend.routes.incident_logs import incident_logs_bp
from backend.routes.predictions import predictions_bp
from backend.routes.resolutions import resolutions_bp
from backend.telemetry.instrumentation import RequestMetrics
from backend.routes.memory import memory_bp


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    frontend = Path(__file__).resolve().parents[1] / "frontend"
    if MODE == "demo":
        initialize_database()

    # Load application configuration
    app.config.from_object(Config)
    origins = app.config.get("CORS_ORIGINS", "")
    if origins:
        CORS(app, resources={r"/api/*": {"origins": [item.strip() for item in origins.split(",") if item.strip()]}})

    # Store database engine
    app.extensions["database_engine"] = engine
    app.extensions["request_metrics"] = RequestMetrics()

    # Register API blueprints
    app.register_blueprint(incidents_bp)
    app.register_blueprint(incident_logs_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(resolutions_bp)
    app.register_blueprint(telemetry_bp)
    app.register_blueprint(ml_analytics_bp)
    app.register_blueprint(memory_bp)

    # Create database session for each request
    @app.before_request
    def create_database_session():
        g.request_started = app.extensions["request_metrics"].request_started()
        g.db_session = SessionLocal()

    @app.after_request
    def record_response(response):
        g.response_error = response.status_code >= 500
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Frame-Options", "DENY")
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    # Close database session after each request
    @app.teardown_appcontext
    def close_database_session(exception=None):
        app.extensions["request_metrics"].request_finished(
            error=exception is not None or g.get("response_error", False),
            started=g.pop("request_started", None)
        )
        session = g.pop("db_session", None)

        if session is not None:
            try:
                if exception is not None:
                    session.rollback()
            finally:
                session.close()

    @app.get("/")
    def home():
        return send_from_directory(frontend, "index.html")

    @app.get("/<path:asset>")
    def frontend_asset(asset):
        if asset.startswith("api/"):
            return jsonify({"error": "Endpoint not found"}), 404
        return send_from_directory(frontend, asset)

    @app.get("/api/config")
    def public_config():
        return jsonify({"mode": MODE, "database": "SQLite" if MODE == "demo" else "PostgreSQL",
                        "ai_provider": "Local diagnostic rules" if MODE == "demo" else "Groq",
                        "memory_provider": "Local demo memory" if MODE == "demo" else "Hindsight",
                        "telemetry_enabled": app.config["TELEMETRY_COLLECTION_ENABLED"]})

    # Database health check
    @app.route("/api/health", methods=["GET"])
    def health_check():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))

            return jsonify({
                "application": "RecallOPS-AI",
                "status": "healthy",
                "database": "connected",
                "mode": MODE
            }), 200

        except Exception:
            app.logger.exception("Health check failed")

            return jsonify({
                "application": "RecallOPS-AI",
                "status": "unhealthy",
                "database": "disconnected"
            }), 503

    # Database tables information
    @app.route("/api/database/tables", methods=["GET"])
    def database_tables():
        try:
            tables = inspect(engine).get_table_names()
            return jsonify({"tables": tables, "total_tables": len(tables)})
        except Exception:
            return jsonify({"error": "Database unavailable"}), 503

    return app


# Create Flask application
app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=app.config["DEBUG"]
    )
