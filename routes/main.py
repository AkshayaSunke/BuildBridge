"""Landing page and public discovery routes."""

from flask import Blueprint, jsonify, render_template
from database.db import get_db
from services.templates_data import PROJECT_CATEGORIES, PROJECT_TEMPLATES

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    """Render the BuildBridge landing page with featured providers, categories, and live stats."""
    db = get_db()
    featured_resources = db.execute(
        """
        SELECT * FROM resources
        WHERE is_active = 1
        ORDER BY rating DESC, review_count DESC
        LIMIT 6
        """
    ).fetchall()

    stats = {
        "providers": db.execute(
            "SELECT COUNT(*) AS cnt FROM users WHERE role = 'provider' AND is_active = 1"
        ).fetchone()["cnt"],
        "resources": db.execute(
            "SELECT COUNT(*) AS cnt FROM resources WHERE is_active = 1"
        ).fetchone()["cnt"],
        "projects": db.execute("SELECT COUNT(*) AS cnt FROM projects").fetchone()["cnt"],
        "templates": len([k for k in PROJECT_TEMPLATES if k != "custom"]),
    }

    business_templates = [
        t for t in PROJECT_TEMPLATES.values() if t["category"] == "Business & Entrepreneurship"
    ]
    event_templates = [
        t for t in PROJECT_TEMPLATES.values() if t["category"] == "Events & Celebrations"
    ]

    return render_template(
        "landing.html",
        categories=PROJECT_CATEGORIES,
        business_templates=business_templates,
        event_templates=event_templates,
        featured_resources=featured_resources,
        stats=stats,
    )


@main_bp.route("/api/templates/<template_key>")
def template_preview_api(template_key):
    """Return JSON kit items and suggested budget for a selected project template."""
    template = PROJECT_TEMPLATES.get(template_key)
    if not template:
        return jsonify({"error": "Template not found"}), 404
    return jsonify(template)
