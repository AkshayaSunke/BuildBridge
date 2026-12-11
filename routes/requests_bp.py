from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database.db import get_db
from routes.auth import login_required, role_required, get_current_user

requests_bp = Blueprint("requests_bp", __name__)


@requests_bp.route("/requests")
@login_required
@role_required("user", "admin")
def list_requests():
    user = get_current_user()
    db = get_db()
    status_filter = (request.args.get("status") or "").strip()
    project_filter = request.args.get("project_id", type=int)

    sql = """
        SELECT req.*,
               res.title AS resource_title,
               res.resource_category,
               res.provider_name,
               res.contact_email,
               res.contact_phone,
               res.location AS resource_location,
               p.name AS project_name
        FROM requests req
        JOIN resources res ON req.resource_id = res.id
        JOIN projects p ON req.project_id = p.id
        WHERE req.user_id = ?
    """
    params = [user["id"]]
    if status_filter in ("Pending", "Accepted", "Rejected", "Completed"):
        sql += " AND req.status = ?"
        params.append(status_filter)
    if project_filter:
        sql += " AND req.project_id = ?"
        params.append(project_filter)
    sql += " ORDER BY req.created_at DESC"

    user_requests = db.execute(sql, params).fetchall()
    user_projects = db.execute(
        "SELECT id, name FROM projects WHERE user_id = ? ORDER BY created_at DESC", (user["id"],)
    ).fetchall()

    counts = {"All": 0, "Pending": 0, "Accepted": 0, "Rejected": 0, "Completed": 0}
    for r in db.execute("SELECT status FROM requests WHERE user_id = ?", (user["id"],)).fetchall():
        counts["All"] += 1
        if r["status"] in counts:
            counts[r["status"]] += 1

    # Check which requests already have logged expenses
    paid_request_ids = {
        row["request_id"]
        for row in db.execute(
            "SELECT request_id FROM expenses WHERE user_id = ? AND request_id IS NOT NULL", (user["id"],)
        ).fetchall()
    }

    return render_template(
        "user/requests.html",
        requests_list=user_requests,
        user_projects=user_projects,
        counts=counts,
        paid_request_ids=paid_request_ids,
        status_filter=status_filter,
        project_filter=project_filter,
    )


@requests_bp.route("/requests/create", methods=["POST"])
@login_required
@role_required("user", "admin")
def create_request():
    user = get_current_user()
    db = get_db()

    resource_id = request.form.get("resource_id", type=int)
    project_id = request.form.get("project_id", type=int)
    requirement_id = request.form.get("requirement_id", type=int)
    message = (request.form.get("message") or "").strip()
    requested_date = (request.form.get("requested_date") or "").strip()

    resource = db.execute("SELECT * FROM resources WHERE id = ? AND is_active = 1", (resource_id,)).fetchone()
    if not resource:
        flash("Selected resource is unavailable.", "danger")
        return redirect(url_for("marketplace.marketplace"))

    project = db.execute(
        "SELECT * FROM projects WHERE id = ? AND user_id = ?", (project_id, user["id"])
    ).fetchone()
    if not project:
        flash("Please select a valid project to attach this request to.", "danger")
        return redirect(url_for("marketplace.marketplace"))

    try:
        quoted_price = float(request.form.get("quoted_price") or resource["price"])
        if quoted_price < 0:
            quoted_price = float(resource["price"])
    except ValueError:
        quoted_price = float(resource["price"])

    if not message:
        message = f"Requesting {resource['title']} for project '{project['name']}'."

    db.execute(
        """INSERT INTO requests
           (project_id, user_id, resource_id, provider_id, requirement_id, message, quoted_price, requested_date, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending')""",
        (project["id"], user["id"], resource["id"], resource["provider_id"],
         requirement_id, message, quoted_price, requested_date),
    )

    if requirement_id:
        db.execute(
            "UPDATE project_requirements SET status = 'Sourced' WHERE id = ? AND project_id = ? AND status = 'Pending'",
            (requirement_id, project["id"]),
        )

    db.commit()
    flash(f"Request sent to {resource['provider_name']} for '{resource['title']}'!", "success")
    return redirect(url_for("requests_bp.list_requests"))


@requests_bp.route("/requests/<int:req_id>/complete", methods=["POST"])
@login_required
@role_required("user", "admin")
def mark_completed(req_id):
    user = get_current_user()
    db = get_db()
    req = db.execute(
        """SELECT req.*, res.title AS resource_title, res.resource_category
           FROM requests req JOIN resources res ON req.resource_id = res.id
           WHERE req.id = ? AND req.user_id = ?""",
        (req_id, user["id"]),
    ).fetchone()
    if not req:
        flash("Request not found.", "danger")
        return redirect(url_for("requests_bp.list_requests"))

    if req["status"] not in ("Accepted", "Pending"):
        flash("Only Accepted or Pending requests can be marked completed.", "warning")
        return redirect(url_for("requests_bp.list_requests"))

    db.execute(
        "UPDATE requests SET status = 'Completed', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (req_id,),
    )
    if req["requirement_id"]:
        db.execute(
            "UPDATE project_requirements SET status = 'Completed' WHERE id = ?",
            (req["requirement_id"],),
        )

    # Optionally auto-log expense if requested
    if request.form.get("log_expense") == "1":
        existing_exp = db.execute("SELECT id FROM expenses WHERE request_id = ?", (req_id,)).fetchone()
        if not existing_exp:
            db.execute(
                """INSERT INTO expenses (project_id, user_id, request_id, title, category, amount, expense_date, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (req["project_id"], user["id"], req_id, req["resource_title"],
                 req["resource_category"], req["quoted_price"], date.today().isoformat(),
                 "Auto-logged upon completing provider request"),
            )

    db.commit()
    flash("Request marked as Completed!", "success")
    return redirect(url_for("requests_bp.list_requests"))


@requests_bp.route("/requests/<int:req_id>/cancel", methods=["POST"])
@login_required
@role_required("user", "admin")
def cancel_request(req_id):
    user = get_current_user()
    db = get_db()
    req = db.execute(
        "SELECT * FROM requests WHERE id = ? AND user_id = ?", (req_id, user["id"])
    ).fetchone()
    if not req:
        flash("Request not found.", "danger")
        return redirect(url_for("requests_bp.list_requests"))

    if req["status"] != "Pending":
        flash("Only Pending requests can be cancelled.", "warning")
        return redirect(url_for("requests_bp.list_requests"))

    db.execute("DELETE FROM requests WHERE id = ?", (req_id,))
    db.commit()
    flash("Pending request cancelled.", "info")
    return redirect(url_for("requests_bp.list_requests"))
