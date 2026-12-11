"""Project management, User Dashboard, Smart Project Kit, and Budget Tracker routes."""

from datetime import date
from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from database.db import get_db
from services.auth import login_required, role_required
from services.matching import compute_project_budget_summary, rank_resources_for_project
from services.templates_data import (
    PROJECT_CATEGORIES,
    PROJECT_TEMPLATES,
    RESOURCE_CATEGORIES,
    get_kit_items_for_template,
    get_template_by_key,
)

projects_bp = Blueprint("projects", __name__)


def _get_owned_project(db, project_id):
    """Fetch a project and verify ownership (unless admin). Returns None if missing or unauthorized."""
    project = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if project is None:
        return None
    if project["user_id"] != g.user["id"] and g.user["role"] != "admin":
        return None
    return project


@projects_bp.route("/dashboard")
@login_required
def dashboard():
    """Render the User Dashboard with active projects, budget rollups, and recent requests."""
    if g.user["role"] == "provider":
        return redirect(url_for("provider.dashboard"))
    if g.user["role"] == "admin":
        return redirect(url_for("admin.dashboard"))

    db = get_db()
    projects = db.execute(
        """
        SELECT * FROM projects
        WHERE user_id = ?
        ORDER BY created_at DESC
        """,
        (g.user["id"],),
    ).fetchall()

    project_cards = []
    total_budget = 0.0
    total_spent = 0.0
    total_kit_items = 0
    sourced_kit_items = 0

    for proj in projects:
        reqs = db.execute(
            "SELECT * FROM project_requirements WHERE project_id = ?", (proj["id"],)
        ).fetchall()
        requests_rows = db.execute(
            "SELECT * FROM requests WHERE project_id = ?", (proj["id"],)
        ).fetchall()
        expenses_rows = db.execute(
            "SELECT * FROM expenses WHERE project_id = ?", (proj["id"],)
        ).fetchall()

        budget_info = compute_project_budget_summary(proj, reqs, requests_rows, expenses_rows)
        total_budget += budget_info["estimated_budget"]
        total_spent += budget_info["actual_expenses"]

        kit_total = len(reqs)
        kit_done = sum(1 for r in reqs if r["status"] in ("Sourced", "Completed"))
        total_kit_items += kit_total
        sourced_kit_items += kit_done

        project_cards.append(
            {
                "project": proj,
                "kit_total": kit_total,
                "kit_done": kit_done,
                "kit_pct": round((kit_done / kit_total) * 100) if kit_total else 0,
                "budget": budget_info,
                "request_count": len(requests_rows),
            }
        )

    recent_requests = db.execute(
        """
        SELECT req.*, res.title AS resource_title, res.provider_name, p.name AS project_name
        FROM requests req
        JOIN resources res ON req.resource_id = res.id
        JOIN projects p ON req.project_id = p.id
        WHERE req.user_id = ?
        ORDER BY req.updated_at DESC, req.created_at DESC
        LIMIT 6
        """,
        (g.user["id"],),
    ).fetchall()

    pending_count = db.execute(
        "SELECT COUNT(*) AS cnt FROM requests WHERE user_id = ? AND status = 'Pending'",
        (g.user["id"],),
    ).fetchone()["cnt"]
    accepted_count = db.execute(
        "SELECT COUNT(*) AS cnt FROM requests WHERE user_id = ? AND status IN ('Accepted', 'Completed')",
        (g.user["id"],),
    ).fetchone()["cnt"]

    return render_template(
        "user_dashboard.html",
        project_cards=project_cards,
        recent_requests=recent_requests,
        summary={
            "project_count": len(projects),
            "total_budget": round(total_budget, 2),
            "total_spent": round(total_spent, 2),
            "pending_requests": pending_count,
            "accepted_requests": accepted_count,
            "total_kit_items": total_kit_items,
            "sourced_kit_items": sourced_kit_items,
        },
    )


@projects_bp.route("/projects/new", methods=["GET", "POST"])
@login_required
def create_project():
    """Create a new project from one of the 6 predefined templates or Custom Project."""
    if g.user["role"] == "provider":
        flash("Switch to a User account to create and manage projects.", "info")
        return redirect(url_for("provider.dashboard"))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        category = (request.form.get("category") or "").strip()
        template_key = (request.form.get("template_key") or "custom").strip()
        description = (request.form.get("description") or "").strip()
        location = (request.form.get("location") or "").strip()
        budget_raw = request.form.get("estimated_budget") or "0"

        try:
            estimated_budget = float(budget_raw)
        except ValueError:
            estimated_budget = -1

        valid_categories = {c["key"] for c in PROJECT_CATEGORIES}
        errors = []
        if len(name) < 2:
            errors.append("Project name must be at least 2 characters.")
        if category not in valid_categories:
            errors.append("Please select a valid project category.")
        if template_key not in PROJECT_TEMPLATES:
            template_key = "custom"
        if estimated_budget <= 0:
            errors.append("Estimated budget must be greater than zero.")
        if not location:
            errors.append("Project location is required for matching nearby providers.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "create_project.html",
                categories=PROJECT_CATEGORIES,
                templates=PROJECT_TEMPLATES,
                resource_categories=RESOURCE_CATEGORIES,
                selected_template=request.form.get("template_key", "ceramics"),
                form_data=request.form,
            )

        db = get_db()
        cur = db.execute(
            """
            INSERT INTO projects (user_id, name, category, template_key, description, estimated_budget, location, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Planning')
            """,
            (g.user["id"], name, category, template_key, description, estimated_budget, location),
        )
        project_id = cur.lastrowid

        # Populate Smart Project Kit based on selected checkboxes + custom items
        selected_indices = request.form.getlist("selected_kit_items")
        template_items = get_kit_items_for_template(template_key)

        if selected_indices:
            for idx_str in selected_indices:
                try:
                    idx = int(idx_str)
                    if 0 <= idx < len(template_items):
                        item = template_items[idx]
                        db.execute(
                            """
                            INSERT INTO project_requirements
                            (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
                            VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
                            """,
                            (
                                project_id,
                                item["item_name"],
                                item["resource_category"],
                                item["quantity"],
                                item["estimated_cost"],
                                item["priority"],
                                item["notes"],
                            ),
                        )
                except ValueError:
                    continue
        else:
            # If user didn't uncheck anything or submitted programmatically, generate full template kit
            for item in template_items:
                db.execute(
                    """
                    INSERT INTO project_requirements
                    (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
                    """,
                    (
                        project_id,
                        item["item_name"],
                        item["resource_category"],
                        item["quantity"],
                        item["estimated_cost"],
                        item["priority"],
                        item["notes"],
                    ),
                )

        # Optional custom starter items added during creation
        custom_names = request.form.getlist("custom_item_name")
        custom_cats = request.form.getlist("custom_item_category")
        custom_costs = request.form.getlist("custom_item_cost")
        for cname, ccat, ccost in zip(custom_names, custom_cats, custom_costs):
            cname = cname.strip()
            if not cname:
                continue
            try:
                cost_val = max(0.0, float(ccost or 0))
            except ValueError:
                cost_val = 0.0
            cat_val = ccat if ccat in RESOURCE_CATEGORIES else "Raw Materials & Supplies"
            db.execute(
                """
                INSERT INTO project_requirements
                (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
                VALUES (?, ?, ?, 1, ?, 'Medium', 'Pending', 'Custom requirement added during setup')
                """,
                (project_id, cname, cat_val, cost_val),
            )

        db.commit()
        flash(f"Project '{name}' created with its Smart Project Kit!", "success")
        return redirect(url_for("projects.project_detail", project_id=project_id))

    preset_template = request.args.get("template", "ceramics")
    if preset_template not in PROJECT_TEMPLATES:
        preset_template = "ceramics"

    return render_template(
        "create_project.html",
        categories=PROJECT_CATEGORIES,
        templates=PROJECT_TEMPLATES,
        resource_categories=RESOURCE_CATEGORIES,
        selected_template=preset_template,
        form_data={},
    )


@projects_bp.route("/projects/<int:project_id>")
@login_required
def project_detail(project_id):
    """Show comprehensive Project Details, Smart Kit overview, Smart Matched providers, and Budget snapshot."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    requirements = db.execute(
        "SELECT * FROM project_requirements WHERE project_id = ? ORDER BY id ASC",
        (project_id,),
    ).fetchall()
    requests_rows = db.execute(
        """
        SELECT req.*, res.title AS resource_title, res.provider_name, res.resource_category, res.location AS resource_location
        FROM requests req
        JOIN resources res ON req.resource_id = res.id
        WHERE req.project_id = ?
        ORDER BY req.created_at DESC
        """,
        (project_id,),
    ).fetchall()
    expenses_rows = db.execute(
        "SELECT * FROM expenses WHERE project_id = ? ORDER BY expense_date DESC, id DESC",
        (project_id,),
    ).fetchall()

    budget_summary = compute_project_budget_summary(project, requirements, requests_rows, expenses_rows)

    all_resources = db.execute("SELECT * FROM resources WHERE is_active = 1").fetchall()
    project_context = dict(project)
    project_context["requirements"] = [dict(r) for r in requirements]
    recommended_providers = rank_resources_for_project(all_resources, project=project_context)[:6]

    template_meta = get_template_by_key(project["template_key"])

    return render_template(
        "project_detail.html",
        project=project,
        template_meta=template_meta,
        requirements=requirements,
        requests_list=requests_rows,
        expenses=expenses_rows,
        budget=budget_summary,
        recommended_providers=recommended_providers,
    )


@projects_bp.route("/projects/<int:project_id>/status", methods=["POST"])
@login_required
def update_project_status(project_id):
    """Update a project's lifecycle status."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    new_status = request.form.get("status", "")
    if new_status not in ("Planning", "In Progress", "Completed"):
        flash("Invalid project status.", "danger")
        return redirect(url_for("projects.project_detail", project_id=project_id))

    db.execute("UPDATE projects SET status = ? WHERE id = ?", (new_status, project_id))
    db.commit()
    flash(f"Project status updated to '{new_status}'.", "success")
    return redirect(url_for("projects.project_detail", project_id=project_id))


@projects_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
@login_required
def delete_project(project_id):
    """Delete a project and cascade delete its requirements, requests, and expenses."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    db.commit()
    flash(f"Project '{project['name']}' deleted.", "info")
    return redirect(url_for("projects.dashboard"))


# ---------------------------------------------------------------------------
# Smart Project Kit Routes
# ---------------------------------------------------------------------------

@projects_bp.route("/projects/<int:project_id>/kit")
@login_required
def smart_kit(project_id):
    """Render the interactive Smart Project Kit checklist page for a project."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    requirements = db.execute(
        "SELECT * FROM project_requirements WHERE project_id = ? ORDER BY id ASC",
        (project_id,),
    ).fetchall()

    total_items = len(requirements)
    sourced_count = sum(1 for r in requirements if r["status"] in ("Sourced", "Completed"))
    completed_count = sum(1 for r in requirements if r["status"] == "Completed")
    kit_estimated_total = sum(
        float(r["estimated_cost"] or 0) * int(r["quantity"] or 1) for r in requirements
    )

    # Find top matched resource per requirement category for instant discovery preview
    all_resources = db.execute("SELECT * FROM resources WHERE is_active = 1").fetchall()
    project_context = dict(project)
    project_context["requirements"] = [dict(r) for r in requirements]

    top_match_by_req = {}
    for req in requirements:
        ranked = rank_resources_for_project(
            all_resources,
            project=project_context,
            target_category=req["resource_category"],
            target_budget=float(req["estimated_cost"] or 0) or None,
            target_location=project["location"],
        )
        top_match_by_req[req["id"]] = ranked[0] if ranked else None

    template_meta = get_template_by_key(project["template_key"])

    return render_template(
        "smart_kit.html",
        project=project,
        template_meta=template_meta,
        requirements=requirements,
        resource_categories=RESOURCE_CATEGORIES,
        top_match_by_req=top_match_by_req,
        kit_stats={
            "total": total_items,
            "sourced": sourced_count,
            "completed": completed_count,
            "estimated_total": round(kit_estimated_total, 2),
            "progress_pct": round((sourced_count / total_items) * 100) if total_items else 0,
        },
    )


@projects_bp.route("/projects/<int:project_id>/kit/add", methods=["POST"])
@login_required
def add_kit_item(project_id):
    """Add a new requirement item to a project's Smart Project Kit."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    item_name = (request.form.get("item_name") or "").strip()
    resource_category = (request.form.get("resource_category") or "").strip()
    priority = (request.form.get("priority") or "Medium").strip()
    notes = (request.form.get("notes") or "").strip()

    try:
        quantity = max(1, int(request.form.get("quantity") or 1))
    except ValueError:
        quantity = 1

    try:
        estimated_cost = max(0.0, float(request.form.get("estimated_cost") or 0))
    except ValueError:
        estimated_cost = 0.0

    if not item_name:
        flash("Item name is required.", "danger")
        return redirect(url_for("projects.smart_kit", project_id=project_id))

    if resource_category not in RESOURCE_CATEGORIES:
        resource_category = RESOURCE_CATEGORIES[0]
    if priority not in ("High", "Medium", "Low"):
        priority = "Medium"

    db.execute(
        """
        INSERT INTO project_requirements
        (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (project_id, item_name, resource_category, quantity, estimated_cost, priority, notes),
    )
    db.commit()
    flash(f"Added '{item_name}' to your Smart Project Kit.", "success")
    return redirect(url_for("projects.smart_kit", project_id=project_id))


@projects_bp.route("/projects/<int:project_id>/kit/<int:item_id>/edit", methods=["POST"])
@login_required
def edit_kit_item(project_id, item_id):
    """Edit an existing Smart Project Kit checklist item."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    item = db.execute(
        "SELECT * FROM project_requirements WHERE id = ? AND project_id = ?",
        (item_id, project_id),
    ).fetchone()
    if item is None:
        flash("Checklist item not found.", "danger")
        return redirect(url_for("projects.smart_kit", project_id=project_id))

    item_name = (request.form.get("item_name") or "").strip()
    resource_category = (request.form.get("resource_category") or item["resource_category"]).strip()
    priority = (request.form.get("priority") or item["priority"]).strip()
    status = (request.form.get("status") or item["status"]).strip()
    notes = (request.form.get("notes") or "").strip()

    try:
        quantity = max(1, int(request.form.get("quantity") or 1))
    except ValueError:
        quantity = item["quantity"]

    try:
        estimated_cost = max(0.0, float(request.form.get("estimated_cost") or 0))
    except ValueError:
        estimated_cost = item["estimated_cost"]

    if not item_name:
        flash("Item name cannot be empty.", "danger")
        return redirect(url_for("projects.smart_kit", project_id=project_id))

    if status not in ("Pending", "Sourced", "Completed"):
        status = item["status"]
    if priority not in ("High", "Medium", "Low"):
        priority = item["priority"]

    db.execute(
        """
        UPDATE project_requirements
        SET item_name = ?, resource_category = ?, quantity = ?, estimated_cost = ?,
            priority = ?, status = ?, notes = ?
        WHERE id = ? AND project_id = ?
        """,
        (item_name, resource_category, quantity, estimated_cost, priority, status, notes, item_id, project_id),
    )
    db.commit()
    flash(f"Updated '{item_name}'.", "success")
    return redirect(url_for("projects.smart_kit", project_id=project_id))


@projects_bp.route("/projects/<int:project_id>/kit/<int:item_id>/status", methods=["POST"])
@login_required
def toggle_kit_item_status(project_id, item_id):
    """Update only the status of a Smart Project Kit item."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    status = request.form.get("status", "Pending")
    if status not in ("Pending", "Sourced", "Completed"):
        flash("Invalid status value.", "danger")
        return redirect(url_for("projects.smart_kit", project_id=project_id))

    db.execute(
        "UPDATE project_requirements SET status = ? WHERE id = ? AND project_id = ?",
        (status, item_id, project_id),
    )
    db.commit()
    flash("Checklist item status updated.", "success")
    return redirect(url_for("projects.smart_kit", project_id=project_id))


@projects_bp.route("/projects/<int:project_id>/kit/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_kit_item(project_id, item_id):
    """Remove an item from the Smart Project Kit."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    db.execute(
        "DELETE FROM project_requirements WHERE id = ? AND project_id = ?",
        (item_id, project_id),
    )
    db.commit()
    flash("Item removed from Smart Project Kit.", "info")
    return redirect(url_for("projects.smart_kit", project_id=project_id))


@projects_bp.route("/projects/<int:project_id>/kit/regenerate", methods=["POST"])
@login_required
def regenerate_kit_defaults(project_id):
    """Append missing default template checklist items without wiping user customizations."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    existing_names = {
        row["item_name"].strip().lower()
        for row in db.execute(
            "SELECT item_name FROM project_requirements WHERE project_id = ?", (project_id,)
        ).fetchall()
    }

    added = 0
    for item in get_kit_items_for_template(project["template_key"]):
        if item["item_name"].strip().lower() not in existing_names:
            db.execute(
                """
                INSERT INTO project_requirements
                (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
                VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
                """,
                (
                    project_id,
                    item["item_name"],
                    item["resource_category"],
                    item["quantity"],
                    item["estimated_cost"],
                    item["priority"],
                    item["notes"],
                ),
            )
            added += 1

    db.commit()
    if added:
        flash(f"Restored {added} missing template kit item(s).", "success")
    else:
        flash("All default template items are already in your checklist.", "info")
    return redirect(url_for("projects.smart_kit", project_id=project_id))


# ---------------------------------------------------------------------------
# Budget Tracker Routes
# ---------------------------------------------------------------------------

@projects_bp.route("/budget")
@login_required
def budget_index():
    """Redirect to the user's primary project Budget Tracker or prompt to create one."""
    if g.user["role"] == "provider":
        return redirect(url_for("provider.dashboard"))

    db = get_db()
    project_id = request.args.get("project_id", type=int)
    if project_id:
        return redirect(url_for("projects.budget_tracker", project_id=project_id))

    first_proj = db.execute(
        "SELECT id FROM projects WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
        (g.user["id"],),
    ).fetchone()
    if first_proj:
        return redirect(url_for("projects.budget_tracker", project_id=first_proj["id"]))

    flash("Create a project first to track its budget and expenses.", "info")
    return redirect(url_for("projects.create_project"))


@projects_bp.route("/projects/<int:project_id>/budget")
@login_required
def budget_tracker(project_id):
    """Display interactive Budget Tracker with Chart.js analytics, overspend alerts, and expenses."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    user_projects = db.execute(
        "SELECT id, name FROM projects WHERE user_id = ? ORDER BY created_at DESC",
        (project["user_id"],),
    ).fetchall()
    requirements = db.execute(
        "SELECT * FROM project_requirements WHERE project_id = ?", (project_id,)
    ).fetchall()
    requests_rows = db.execute(
        """
        SELECT req.*, res.title AS resource_title, res.provider_name, res.resource_category
        FROM requests req
        JOIN resources res ON req.resource_id = res.id
        WHERE req.project_id = ?
        ORDER BY req.created_at DESC
        """,
        (project_id,),
    ).fetchall()
    expenses_rows = db.execute(
        "SELECT * FROM expenses WHERE project_id = ? ORDER BY expense_date DESC, id DESC",
        (project_id,),
    ).fetchall()

    budget_summary = compute_project_budget_summary(project, requirements, requests_rows, expenses_rows)

    paid_request_ids = {exp["request_id"] for exp in expenses_rows if exp["request_id"] is not None}
    unlogged_accepted_requests = [
        req
        for req in requests_rows
        if req["status"] in ("Accepted", "Completed") and req["id"] not in paid_request_ids
    ]

    return render_template(
        "budget_tracker.html",
        project=project,
        user_projects=user_projects,
        budget=budget_summary,
        expenses=expenses_rows,
        requests_list=requests_rows,
        unlogged_requests=unlogged_accepted_requests,
        resource_categories=RESOURCE_CATEGORIES,
        today_str=date.today().isoformat(),
    )


@projects_bp.route("/projects/<int:project_id>/budget/update", methods=["POST"])
@login_required
def update_project_budget(project_id):
    """Allow updating the project's estimated budget target."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    try:
        new_budget = float(request.form.get("estimated_budget") or 0)
    except ValueError:
        new_budget = -1

    if new_budget <= 0:
        flash("Estimated budget must be a positive amount.", "danger")
        return redirect(url_for("projects.budget_tracker", project_id=project_id))

    db.execute("UPDATE projects SET estimated_budget = ? WHERE id = ?", (new_budget, project_id))
    db.commit()
    flash(f"Estimated budget updated to ${new_budget:,.2f}.", "success")
    return redirect(url_for("projects.budget_tracker", project_id=project_id))


@projects_bp.route("/projects/<int:project_id>/expenses/add", methods=["POST"])
@login_required
def add_expense(project_id):
    """Record a new actual expense for a project (optionally linked to a provider request)."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    title = (request.form.get("title") or "").strip()
    category = (request.form.get("category") or "Other").strip()
    expense_date = (request.form.get("expense_date") or date.today().isoformat()).strip()
    notes = (request.form.get("notes") or "").strip()
    request_id = request.form.get("request_id", type=int)

    try:
        amount = float(request.form.get("amount") or -1)
    except ValueError:
        amount = -1

    if not title or amount <= 0:
        flash("Please provide a valid expense title and positive amount.", "danger")
        return redirect(url_for("projects.budget_tracker", project_id=project_id))

    if request_id:
        req_row = db.execute(
            "SELECT id FROM requests WHERE id = ? AND project_id = ?", (request_id, project_id)
        ).fetchone()
        if req_row is None:
            request_id = None

    db.execute(
        """
        INSERT INTO expenses (project_id, user_id, request_id, title, category, amount, expense_date, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (project_id, project["user_id"], request_id, title, category, amount, expense_date, notes),
    )
    db.commit()
    flash(f"Logged expense '{title}' (${amount:,.2f}).", "success")
    return redirect(url_for("projects.budget_tracker", project_id=project_id))


@projects_bp.route("/projects/<int:project_id>/expenses/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete_expense(project_id, expense_id):
    """Delete an expense record from a project."""
    db = get_db()
    project = _get_owned_project(db, project_id)
    if project is None:
        flash("Project not found or access denied.", "danger")
        return redirect(url_for("projects.dashboard"))

    db.execute(
        "DELETE FROM expenses WHERE id = ? AND project_id = ?",
        (expense_id, project_id),
    )
    db.commit()
    flash("Expense entry deleted.", "info")
    return redirect(url_for("projects.budget_tracker", project_id=project_id))
