"""Admin Dashboard and platform governance routes with strict RBAC."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from database.db import get_db
from services.auth import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    """Render the Admin Dashboard for managing users, providers, listings, projects, and requests."""
    db = get_db()
    tab = (request.args.get("tab") or "overview").strip()

    users = db.execute(
        "SELECT * FROM users ORDER BY created_at DESC"
    ).fetchall()
    providers = [u for u in users if u["role"] == "provider"]
    regular_users = [u for u in users if u["role"] == "user"]

    resources = db.execute(
        """
        SELECT r.*, u.email AS owner_email
        FROM resources r
        JOIN users u ON r.provider_id = u.id
        ORDER BY r.is_active DESC, r.created_at DESC
        """
    ).fetchall()

    projects = db.execute(
        """
        SELECT p.*, u.name AS owner_name, u.email AS owner_email
        FROM projects p
        JOIN users u ON p.user_id = u.id
        ORDER BY p.created_at DESC
        """
    ).fetchall()

    requests_list = db.execute(
        """
        SELECT req.*,
               res.title AS resource_title,
               res.provider_name,
               p.name AS project_name,
               u.name AS requester_name
        FROM requests req
        JOIN resources res ON req.resource_id = res.id
        JOIN projects p ON req.project_id = p.id
        JOIN users u ON req.user_id = u.id
        ORDER BY req.created_at DESC
        """
    ).fetchall()

    # Analytics for Chart.js
    cat_counts = {}
    for res in resources:
        if res["is_active"]:
            cat = res["resource_category"]
            cat_counts[cat] = cat_counts.get(cat, 0) + 1

    req_status_counts = {"Pending": 0, "Accepted": 0, "Rejected": 0, "Completed": 0}
    for req in requests_list:
        req_status_counts[req["status"]] = req_status_counts.get(req["status"], 0) + 1

    stats = {
        "total_users": len(regular_users),
        "total_providers": len(providers),
        "active_resources": sum(1 for r in resources if r["is_active"]),
        "total_projects": len(projects),
        "total_requests": len(requests_list),
        "total_gmv": round(
            sum(
                float(r["quoted_price"] or 0)
                for r in requests_list
                if r["status"] in ("Accepted", "Completed")
            ),
            2,
        ),
    }

    return render_template(
        "admin_dashboard.html",
        tab=tab,
        stats=stats,
        users=users,
        providers=providers,
        resources=resources,
        projects=projects,
        requests_list=requests_list,
        cat_counts=cat_counts,
        req_status_counts=req_status_counts,
    )


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_user_status(user_id):
    """Activate or deactivate a user or provider account."""
    if user_id == g.user["id"]:
        flash("You cannot deactivate your own admin account.", "warning")
        return redirect(url_for("admin.dashboard", tab="users"))

    db = get_db()
    target = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if target is None:
        flash("User not found.", "danger")
        return redirect(url_for("admin.dashboard", tab="users"))

    new_state = 0 if target["is_active"] else 1
    db.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_state, user_id))
    db.commit()
    state_label = "activated" if new_state else "deactivated"
    flash(f"Account '{target['email']}' has been {state_label}.", "success")
    tab = "providers" if target["role"] == "provider" else "users"
    return redirect(url_for("admin.dashboard", tab=tab))


@admin_bp.route("/resources/<int:resource_id>/remove", methods=["POST"])
@role_required("admin")
def remove_resource(resource_id):
    """Remove or restore an inappropriate resource listing."""
    db = get_db()
    res = db.execute("SELECT * FROM resources WHERE id = ?", (resource_id,)).fetchone()
    if res is None:
        flash("Listing not found.", "danger")
        return redirect(url_for("admin.dashboard", tab="resources"))

    action = request.form.get("action", "deactivate")
    if action == "restore":
        db.execute("UPDATE resources SET is_active = 1 WHERE id = ?", (resource_id,))
        flash(f"Restored listing '{res['title']}'.", "success")
    elif action == "delete":
        db.execute("DELETE FROM resources WHERE id = ?", (resource_id,))
        flash(f"Permanently removed listing '{res['title']}'.", "info")
    else:
        db.execute("UPDATE resources SET is_active = 0 WHERE id = ?", (resource_id,))
        flash(f"Removed listing '{res['title']}' from marketplace.", "warning")

    db.commit()
    return redirect(url_for("admin.dashboard", tab="resources"))


@admin_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
@role_required("admin")
def delete_project(project_id):
    """Delete a project as administrator."""
    db = get_db()
    proj = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if proj is None:
        flash("Project not found.", "danger")
        return redirect(url_for("admin.dashboard", tab="projects"))

    db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    db.commit()
    flash(f"Project '{proj['name']}' deleted.", "info")
    return redirect(url_for("admin.dashboard", tab="projects"))
