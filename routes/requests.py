"""User Request Management routes: send, track, complete, cancel, and review requests."""

from datetime import date
from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from database.db import get_db
from services.auth import login_required

requests_bp = Blueprint("requests", __name__)


@requests_bp.route("/requests")
@login_required
def list_requests():
    """Display all requests sent by the current user, with status filters."""
    if g.user["role"] == "provider":
        return redirect(url_for("provider.dashboard"))

    db = get_db()
    status_filter = (request.args.get("status") or "All").strip()
    project_filter = request.args.get("project_id", type=int)

    sql = """
        SELECT req.*,
               res.title AS resource_title,
               res.provider_name,
               res.resource_category,
               res.location AS resource_location,
               res.contact_email,
               res.contact_phone,
               p.name AS project_name,
               pr.item_name AS requirement_name
        FROM requests req
        JOIN resources res ON req.resource_id = res.id
        JOIN projects p ON req.project_id = p.id
        LEFT JOIN project_requirements pr ON req.requirement_id = pr.id
        WHERE req.user_id = ?
    """
    params = [g.user["id"]]

    if status_filter in ("Pending", "Accepted", "Rejected", "Completed"):
        sql += " AND req.status = ?"
        params.append(status_filter)

    if project_filter:
        sql += " AND req.project_id = ?"
        params.append(project_filter)

    sql += " ORDER BY req.updated_at DESC, req.created_at DESC"
    user_requests = db.execute(sql, params).fetchall()

    # Check which requests already have an expense logged or review written
    logged_exp_ids = {
        row["request_id"]
        for row in db.execute(
            "SELECT request_id FROM expenses WHERE user_id = ? AND request_id IS NOT NULL",
            (g.user["id"],),
        ).fetchall()
    }
    reviewed_req_ids = {
        row["request_id"]
        for row in db.execute(
            "SELECT request_id FROM reviews WHERE user_id = ? AND request_id IS NOT NULL",
            (g.user["id"],),
        ).fetchall()
    }

    counts_rows = db.execute(
        "SELECT status, COUNT(*) AS cnt FROM requests WHERE user_id = ? GROUP BY status",
        (g.user["id"],),
    ).fetchall()
    status_counts = {"Pending": 0, "Accepted": 0, "Rejected": 0, "Completed": 0}
    for row in counts_rows:
        status_counts[row["status"]] = row["cnt"]
    status_counts["All"] = sum(status_counts.values())

    user_projects = db.execute(
        "SELECT id, name FROM projects WHERE user_id = ? ORDER BY created_at DESC",
        (g.user["id"],),
    ).fetchall()

    return render_template(
        "requests.html",
        requests_list=user_requests,
        status_filter=status_filter,
        project_filter=project_filter,
        status_counts=status_counts,
        user_projects=user_projects,
        logged_exp_ids=logged_exp_ids,
        reviewed_req_ids=reviewed_req_ids,
        today_str=date.today().isoformat(),
    )


@requests_bp.route("/requests/create", methods=["POST"])
@login_required
def create_request():
    """Send a resource booking / quote request to a provider for a user's project."""
    if g.user["role"] == "provider":
        flash("Providers cannot send resource requests from a provider account.", "warning")
        return redirect(url_for("marketplace.index"))

    db = get_db()
    project_id = request.form.get("project_id", type=int)
    resource_id = request.form.get("resource_id", type=int)
    requirement_id = request.form.get("requirement_id", type=int)
    requested_date = (request.form.get("requested_date") or "").strip()
    message = (request.form.get("message") or "").strip()

    if not project_id or not resource_id:
        flash("Please select a project and resource to send a request.", "danger")
        return redirect(request.referrer or url_for("marketplace.index"))

    project = db.execute(
        "SELECT * FROM projects WHERE id = ? AND user_id = ?",
        (project_id, g.user["id"]),
    ).fetchone()
    if project is None:
        flash("Selected project was not found.", "danger")
        return redirect(url_for("marketplace.index"))

    resource = db.execute(
        "SELECT * FROM resources WHERE id = ? AND is_active = 1", (resource_id,)
    ).fetchone()
    if resource is None:
        flash("Selected resource listing is unavailable.", "danger")
        return redirect(url_for("marketplace.index"))

    if resource["provider_id"] == g.user["id"]:
        flash("You cannot request your own listing.", "warning")
        return redirect(url_for("marketplace.index"))

    if requirement_id:
        req_item = db.execute(
            "SELECT id FROM project_requirements WHERE id = ? AND project_id = ?",
            (requirement_id, project_id),
        ).fetchone()
        if req_item is None:
            requirement_id = None

    quoted_raw = request.form.get("quoted_price")
    try:
        quoted_price = float(quoted_raw) if quoted_raw else float(resource["price"])
    except ValueError:
        quoted_price = float(resource["price"])
    if quoted_price < 0:
        quoted_price = float(resource["price"])

    db.execute(
        """
        INSERT INTO requests (
            project_id, user_id, resource_id, provider_id, requirement_id,
            message, quoted_price, requested_date, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
        """,
        (
            project_id,
            g.user["id"],
            resource_id,
            resource["provider_id"],
            requirement_id,
            message or f"Requesting {resource['title']} for project '{project['name']}'.",
            quoted_price,
            requested_date,
        ),
    )
    db.commit()
    flash(f"Request sent to {resource['provider_name']} for '{project['name']}'!", "success")
    return redirect(url_for("requests.list_requests"))


@requests_bp.route("/requests/<int:req_id>/complete", methods=["POST"])
@login_required
def mark_completed(req_id):
    """Allow project owner to mark an Accepted request as Completed."""
    db = get_db()
    req_row = db.execute(
        "SELECT * FROM requests WHERE id = ? AND user_id = ?", (req_id, g.user["id"])
    ).fetchone()
    if req_row is None:
        flash("Request not found.", "danger")
        return redirect(url_for("requests.list_requests"))

    if req_row["status"] != "Accepted":
        flash("Only accepted requests can be marked as completed.", "warning")
        return redirect(url_for("requests.list_requests"))

    db.execute(
        "UPDATE requests SET status = 'Completed', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (req_id,),
    )
    if req_row["requirement_id"]:
        db.execute(
            "UPDATE project_requirements SET status = 'Completed' WHERE id = ?",
            (req_row["requirement_id"],),
        )
    db.commit()
    flash("Request marked as Completed!", "success")
    return redirect(url_for("requests.list_requests"))


@requests_bp.route("/requests/<int:req_id>/cancel", methods=["POST"])
@login_required
def cancel_request(req_id):
    """Allow user to cancel/withdraw a Pending request."""
    db = get_db()
    req_row = db.execute(
        "SELECT * FROM requests WHERE id = ? AND user_id = ?", (req_id, g.user["id"])
    ).fetchone()
    if req_row is None:
        flash("Request not found.", "danger")
        return redirect(url_for("requests.list_requests"))

    if req_row["status"] != "Pending":
        flash("Only pending requests can be cancelled.", "warning")
        return redirect(url_for("requests.list_requests"))

    db.execute("DELETE FROM requests WHERE id = ?", (req_id,))
    db.commit()
    flash("Pending request withdrawn.", "info")
    return redirect(url_for("requests.list_requests"))
