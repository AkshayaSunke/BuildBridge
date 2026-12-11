"""BuildBridge – Complete Project Resource Finder Flask Application."""

import os
from datetime import timedelta
from flask import Flask, g, render_template, session
from config import Config
from database.db import close_db, get_db, init_db
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.main import main_bp
from routes.marketplace import marketplace_bp
from routes.projects import projects_bp
from routes.provider import provider_bp
from routes.requests import requests_bp
from services.auth import load_logged_in_user


def create_app(test_config=None):
    """Application factory creating and configuring the BuildBridge Flask app."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)

    if test_config is not None:
        app.config.update(test_config)

    # Register teardown and request user loader
    app.teardown_appcontext(close_db)

    @app.before_request
    def before_request():
        load_logged_in_user()

    # Context processor so templates always have user, compare count, and notification badges
    @app.context_processor
    def inject_globals():
        compare_ids = session.get("compare_ids", [])
        pending_badge = 0
        if g.get("user"):
            db = get_db()
            if g.user["role"] == "provider":
                pending_badge = db.execute(
                    "SELECT COUNT(*) AS cnt FROM requests WHERE provider_id = ? AND status = 'Pending'",
                    (g.user["id"],),
                ).fetchone()["cnt"]
            elif g.user["role"] == "user":
                pending_badge = db.execute(
                    "SELECT COUNT(*) AS cnt FROM requests WHERE user_id = ? AND status = 'Pending'",
                    (g.user["id"],),
                ).fetchone()["cnt"]

        return {
            "current_user": g.get("user"),
            "compare_count": len(compare_ids),
            "pending_badge": pending_badge,
            "app_name": app.config.get("APP_NAME", "BuildBridge"),
            "app_tagline": app.config.get("APP_TAGLINE", "One Project. All Resources. One Platform."),
        }

    # Custom Jinja filters for clean currency & formatting
    @app.template_filter("currency")
    def currency_filter(value):
        try:
            num = float(value or 0)
            return f"${num:,.0f}" if num.is_integer() else f"${num:,.2f}"
        except (TypeError, ValueError):
            return "$0"

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(marketplace_bp)
    app.register_blueprint(requests_bp)
    app.register_blueprint(provider_bp)
    app.register_blueprint(admin_bp)

    # Error pages
    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, title="Page Not Found", message="The requested page could not be found."), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html", code=500, title="Server Error", message="An unexpected error occurred. Please try again."), 500

    # Initialize SQLite schema and seed data automatically on startup
    init_db(app)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=True)
