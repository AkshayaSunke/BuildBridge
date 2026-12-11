"""Resource Marketplace, Smart Matching, OpenStreetMap data, and Price Comparison routes."""

from flask import Blueprint, flash, g, jsonify, redirect, render_template, request, session, url_for
from database.db import get_db
from services.auth import login_required
from services.matching import rank_resources_for_project
from services.templates_data import RESOURCE_CATEGORIES

marketplace_bp = Blueprint("marketplace", __name__)


@marketplace_bp.route("/marketplace")
def index():
    """Render the Resource Marketplace with search, filters, sorting, and Smart Matching."""
    db = get_db()

    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()
    location = (request.args.get("location") or "").strip()
    availability = (request.args.get("availability") or "").strip()
    sort_by = (request.args.get("sort") or "smart_match").strip()
    project_id = request.args.get("project_id", type=int)
    req_id = request.args.get("req_id", type=int)

    max_price_raw = (request.args.get("max_price") or "").strip()
    try:
        max_price = float(max_price_raw) if max_price_raw else None
    except ValueError:
        max_price = None

    # Fetch user's projects if authenticated so they can enable project-aware Smart Matching & send requests
    user_projects = []
    active_project = None
    active_requirement = None

    if g.get("user"):
        user_projects = db.execute(
            "SELECT * FROM projects WHERE user_id = ? ORDER BY created_at DESC",
            (g.user["id"],),
        ).fetchall()
        if project_id:
            proj = db.execute(
                "SELECT * FROM projects WHERE id = ? AND user_id = ?",
                (project_id, g.user["id"]),
            ).fetchone()
            if proj:
                reqs = db.execute(
                    "SELECT * FROM project_requirements WHERE project_id = ?", (proj["id"],)
                ).fetchall()
                active_project = dict(proj)
                active_project["requirements"] = [dict(r) for r in reqs]
                if req_id:
                    active_requirement = db.execute(
                        "SELECT * FROM project_requirements WHERE id = ? AND project_id = ?",
                        (req_id, proj["id"]),
                    ).fetchone()
        elif user_projects and g.user["role"] == "user":
            # Auto-context to latest project if none specified? Keep explicit optional, or allow ?project_id=0 for none
            pass

    # SQL Filtering
    sql = "SELECT * FROM resources WHERE is_active = 1"
    params = []

    if q:
        sql += " AND (LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(provider_name) LIKE ? OR LOWER(tags) LIKE ? OR LOWER(resource_category) LIKE ?)"
        like_q = f"%{q.lower()}%"
        params.extend([like_q, like_q, like_q, like_q, like_q])

    if category:
        sql += " AND resource_category = ?"
        params.append(category)

    if location:
        sql += " AND LOWER(location) LIKE ?"
        params.append(f"%{location.lower()}%")

    if availability in ("Available", "Limited", "Booked"):
        sql += " AND availability = ?"
        params.append(availability)

    if max_price is not None and max_price > 0:
        sql += " AND price <= ?"
        params.append(max_price)

    raw_resources = db.execute(sql, params).fetchall()

    # Smart Matching scoring
    target_budget = None
    if active_requirement and float(active_requirement["estimated_cost"] or 0) > 0:
        target_budget = float(active_requirement["estimated_cost"])
    elif max_price:
        target_budget = max_price

    target_loc = location or (active_project["location"] if active_project else (g.user["location"] if g.get("user") else None))

    ranked = rank_resources_for_project(
        raw_resources,
        project=active_project,
        target_category=category or (active_requirement["resource_category"] if active_requirement else None),
        target_budget=target_budget,
        target_location=target_loc,
    )

    # Apply requested sort order
    if sort_by == "price_asc":
        ranked.sort(key=lambda r: r["price"])
    elif sort_by == "price_desc":
        ranked.sort(key=lambda r: r["price"], reverse=True)
    elif sort_by == "rating_desc":
        ranked.sort(key=lambda r: (r["rating"], r["review_count"]), reverse=True)
    # else smart_match (already sorted by rank_resources_for_project)

    # Distinct locations for filter dropdown
    locations_rows = db.execute(
        "SELECT DISTINCT location FROM resources WHERE is_active = 1 ORDER BY location ASC"
    ).fetchall()
    available_locations = [r["location"] for r in locations_rows]

    compare_ids = session.get("compare_ids", [])

    # Fetch requirements per project for the Send Request modal dropdowns
    project_reqs_map = {}
    for p in user_projects:
        reqs = db.execute(
            "SELECT id, item_name, resource_category FROM project_requirements WHERE project_id = ?",
            (p["id"],),
        ).fetchall()
        project_reqs_map[p["id"]] = [dict(r) for r in reqs]

    return render_template(
        "marketplace.html",
        resources=ranked,
        categories=RESOURCE_CATEGORIES,
        locations=available_locations,
        filters={
            "q": q,
            "category": category,
            "location": location,
            "availability": availability,
            "max_price": max_price_raw,
            "sort": sort_by,
            "project_id": project_id,
            "req_id": req_id,
        },
        user_projects=user_projects,
        active_project=active_project,
        active_requirement=active_requirement,
        project_reqs_map=project_reqs_map,
        compare_ids=compare_ids,
    )


@marketplace_bp.route("/marketplace/<int:resource_id>")
def resource_detail(resource_id):
    """Display full provider resource details, OpenStreetMap pin, and verified reviews."""
    db = get_db()
    resource = db.execute(
        """
        SELECT r.*, u.company_name, u.phone AS provider_phone
        FROM resources r
        JOIN users u ON r.provider_id = u.id
        WHERE r.id = ? AND r.is_active = 1
        """,
        (resource_id,),
    ).fetchone()

    if resource is None:
        flash("Resource listing not found.", "danger")
        return redirect(url_for("marketplace.index"))

    reviews = db.execute(
        """
        SELECT rev.*, u.name AS reviewer_name
        FROM reviews rev
        JOIN users u ON rev.user_id = u.id
        WHERE rev.resource_id = ?
        ORDER BY rev.created_at DESC
        """,
        (resource_id,),
    ).fetchall()

    user_projects = []
    if g.get("user") and g.user["role"] != "provider":
        user_projects = db.execute(
            "SELECT * FROM projects WHERE user_id = ? ORDER BY created_at DESC",
            (g.user["id"],),
        ).fetchall()

    compare_ids = session.get("compare_ids", [])

    return render_template(
        "resource_detail.html",
        resource=resource,
        reviews=reviews,
        user_projects=user_projects,
        compare_ids=compare_ids,
    )


@marketplace_bp.route("/marketplace/<int:resource_id>/review", methods=["POST"])
@login_required
def add_review(resource_id):
    """Submit a rating & review for a resource provider and update average rating."""
    db = get_db()
    resource = db.execute(
        "SELECT * FROM resources WHERE id = ? AND is_active = 1", (resource_id,)
    ).fetchone()
    if resource is None:
        flash("Resource not found.", "danger")
        return redirect(url_for("marketplace.index"))

    if resource["provider_id"] == g.user["id"]:
        flash("You cannot review your own listing.", "warning")
        return redirect(url_for("marketplace.resource_detail", resource_id=resource_id))

    try:
        rating = int(request.form.get("rating") or 5)
    except ValueError:
        rating = 5
    rating = max(1, min(5, rating))
    comment = (request.form.get("comment") or "").strip()

    if len(comment) < 5:
        flash("Please write a brief review (at least 5 characters).", "danger")
        return redirect(url_for("marketplace.resource_detail", resource_id=resource_id))

    request_id = request.form.get("request_id", type=int)
    db.execute(
        """
        INSERT INTO reviews (resource_id, user_id, request_id, rating, comment)
        VALUES (?, ?, ?, ?, ?)
        """,
        (resource_id, g.user["id"], request_id, rating, comment),
    )

    # Recalculate rolling rating & review_count
    agg = db.execute(
        "SELECT AVG(rating) AS avg_r, COUNT(*) AS cnt FROM reviews WHERE resource_id = ?",
        (resource_id,),
    ).fetchone()
    new_avg = round(float(agg["avg_r"] or rating), 1)
    new_cnt = int(agg["cnt"] or 1)
    db.execute(
        "UPDATE resources SET rating = ?, review_count = ? WHERE id = ?",
        (new_avg, new_cnt, resource_id),
    )
    db.commit()

    flash("Thank you! Your review has been published.", "success")
    return redirect(url_for("marketplace.resource_detail", resource_id=resource_id))


# ---------------------------------------------------------------------------
# Resource Comparison Routes
# ---------------------------------------------------------------------------

@marketplace_bp.route("/compare")
def compare():
    """Compare selected resource providers side by side."""
    db = get_db()

    # Allow query parameter ?ids=1,2,3 or session compare_ids
    ids_param = (request.args.get("ids") or "").strip()
    if ids_param:
        selected_ids = []
        for part in ids_param.split(","):
            if part.strip().isdigit():
                val = int(part.strip())
                if val not in selected_ids:
                    selected_ids.append(val)
        selected_ids = selected_ids[:4]
        session["compare_ids"] = selected_ids
    else:
        selected_ids = session.get("compare_ids", [])

    project_id = request.args.get("project_id", type=int)
    active_project = None
    user_projects = []
    if g.get("user"):
        user_projects = db.execute(
            "SELECT * FROM projects WHERE user_id = ? ORDER BY created_at DESC",
            (g.user["id"],),
        ).fetchall()
        if project_id:
            proj = db.execute(
                "SELECT * FROM projects WHERE id = ? AND user_id = ?",
                (project_id, g.user["id"]),
            ).fetchone()
            if proj:
                reqs = db.execute(
                    "SELECT * FROM project_requirements WHERE project_id = ?", (proj["id"],)
                ).fetchall()
                active_project = dict(proj)
                active_project["requirements"] = [dict(r) for r in reqs]

    compared_resources = []
    if selected_ids:
        placeholders = ",".join("?" for _ in selected_ids)
        rows = db.execute(
            f"SELECT * FROM resources WHERE id IN ({placeholders}) AND is_active = 1",
            selected_ids,
        ).fetchall()
        compared_resources = rank_resources_for_project(rows, project=active_project)

    # Identify best price & highest rating for visual highlights
    best_price = min((r["price"] for r in compared_resources), default=None)
    best_rating = max((r["rating"] for r in compared_resources), default=None)
    best_score = max((r["match_score"] for r in compared_resources), default=None)

    # Also provide quick add options from marketplace
    all_options = db.execute(
        "SELECT id, title, provider_name, resource_category, price FROM resources WHERE is_active = 1 ORDER BY resource_category, title"
    ).fetchall()

    return render_template(
        "compare.html",
        resources=compared_resources,
        best_price=best_price,
        best_rating=best_rating,
        best_score=best_score,
        all_options=all_options,
        compare_ids=selected_ids,
        user_projects=user_projects,
        active_project=active_project,
    )


@marketplace_bp.route("/compare/toggle/<int:resource_id>", methods=["POST"])
def toggle_compare(resource_id):
    """Add or remove a resource ID from the comparison tray (max 4)."""
    compare_ids = list(session.get("compare_ids", []))
    action = "added"
    if resource_id in compare_ids:
        compare_ids.remove(resource_id)
        action = "removed"
    else:
        if len(compare_ids) >= 4:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"ok": False, "message": "Maximum 4 providers can be compared at once.", "count": len(compare_ids)}), 400
            flash("You can compare up to 4 providers at once. Remove one first.", "warning")
            return redirect(request.referrer or url_for("marketplace.compare"))
        compare_ids.append(resource_id)

    session["compare_ids"] = compare_ids
    session.modified = True

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"ok": True, "action": action, "count": len(compare_ids), "compare_ids": compare_ids})

    flash(
        "Added provider to comparison tray." if action == "added" else "Removed provider from comparison.",
        "info",
    )
    return redirect(request.referrer or url_for("marketplace.index"))


@marketplace_bp.route("/compare/clear", methods=["POST"])
def clear_compare():
    """Clear all resources from the comparison tray."""
    session["compare_ids"] = []
    session.modified = True
    flash("Comparison list cleared.", "info")
    return redirect(url_for("marketplace.compare"))
