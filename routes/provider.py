"""Provider Dashboard, Resource Listing CRUD, and Incoming Request Handling routes."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from database.db import get_db
from services.auth import role_required
from services.templates_data import RESOURCE_CATEGORIES

provider_bp = Blueprint("provider", __name__, url_prefix="/provider")

# City coordinate lookup for automatic OpenStreetMap marker placement
CITY_COORDS = {
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "new delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
    "kolkata": (22.5726, 88.3639),
    "austin": (30.2672, -97.7431),
    "san francisco": (37.7749, -122.4194),
    "new york": (40.7128, -74.0060),
    "london": (51.5072, -0.1276),
    "nationwide": (20.5937, 78.9629),
}


def _resolve_coords(location_str):
    key = (location_str or "").strip().lower()
    for city, coords in CITY_COORDS.items():
        if city in key:
            return coords
    return (12.9716, 77.5946)


@provider_bp.route("/dashboard")
@role_required("provider", "admin")
def dashboard():
    """Render the Provider Dashboard with listings, incoming requests, and revenue metrics."""
    db = get_db()
    provider_id = g.user["id"]

    listings = db.execute(
        """
        SELECT * FROM resources
        WHERE provider_id = ? AND is_active = 1
        ORDER BY created_at DESC
        """,
        (provider_id,),
    ).fetchall()

    incoming_requests = db.execute(
        """
        SELECT req.*,
               res.title AS resource_title,
               res.resource_category,
               p.name AS project_name,
               p.location AS project_location,
               u.name AS client_name,
               u.email AS client_email,
               u.phone AS client_phone
        FROM requests req
        JOIN resources res ON req.resource_id = res.id
        JOIN projects p ON req.project_id = p.id
        JOIN users u ON req.user_id = u.id
        WHERE req.provider_id = ?
        ORDER BY
            CASE req.status
                WHEN 'Pending' THEN 1
                WHEN 'Accepted' THEN 2
                WHEN 'Completed' THEN 3
                ELSE 4
            END,
            req.created_at DESC
        """,
        (provider_id,),
    ).fetchall()

    pending_count = sum(1 for r in incoming_requests if r["status"] == "Pending")
    accepted_count = sum(1 for r in incoming_requests if r["status"] == "Accepted")
    completed_count = sum(1 for r in incoming_requests if r["status"] == "Completed")
    total_earnings = sum(
        float(r["quoted_price"] or 0)
        for r in incoming_requests
        if r["status"] in ("Accepted", "Completed")
    )

    return render_template(
        "provider_dashboard.html",
        listings=listings,
        incoming_requests=incoming_requests,
        categories=RESOURCE_CATEGORIES,
        stats={
            "listings": len(listings),
            "pending": pending_count,
            "accepted": accepted_count,
            "completed": completed_count,
            "earnings": round(total_earnings, 2),
        },
    )


@provider_bp.route("/resources/new", methods=["GET", "POST"])
@role_required("provider", "admin")
def create_resource():
    """Create a new resource listing under the logged-in provider."""
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        provider_name = (request.form.get("provider_name") or g.user["company_name"] or g.user["name"]).strip()
        category = (request.form.get("resource_category") or "").strip()
        description = (request.form.get("description") or "").strip()
        price_unit = (request.form.get("price_unit") or "per service").strip()
        location = (request.form.get("location") or g.user["location"] or "").strip()
        availability = (request.form.get("availability") or "Available").strip()
        contact_email = (request.form.get("contact_email") or g.user["email"]).strip()
        contact_phone = (request.form.get("contact_phone") or g.user["phone"] or "").strip()
        tags = (request.form.get("tags") or "").strip()

        try:
            price = float(request.form.get("price") or -1)
        except ValueError:
            price = -1

        errors = []
        if len(title) < 3:
            errors.append("Listing title must be at least 3 characters.")
        if category not in RESOURCE_CATEGORIES:
            errors.append("Please select a valid resource category.")
        if len(description) < 10:
            errors.append("Please provide a descriptive overview (at least 10 characters).")
        if price < 0:
            errors.append("Price must be zero or positive.")
        if not location:
            errors.append("Location is required.")
        if availability not in ("Available", "Limited", "Booked"):
            availability = "Available"

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "provider_resource_form.html",
                mode="create",
                categories=RESOURCE_CATEGORIES,
                form_data=request.form,
            )

        lat, lng = _resolve_coords(location)
        db = get_db()
        db.execute(
            """
            INSERT INTO resources (
                provider_id, title, provider_name, resource_category, description,
                price, price_unit, location, latitude, longitude, rating, review_count,
                availability, contact_email, contact_phone, tags
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 4.8, 0, ?, ?, ?, ?)
            """,
            (
                g.user["id"],
                title,
                provider_name,
                category,
                description,
                price,
                price_unit,
                location,
                lat,
                lng,
                availability,
                contact_email,
                contact_phone,
                tags,
            ),
        )
        db.commit()
        flash(f"Resource listing '{title}' is now live in the marketplace!", "success")
        return redirect(url_for("provider.dashboard"))

    return render_template(
        "provider_resource_form.html",
        mode="create",
        categories=RESOURCE_CATEGORIES,
        form_data={
            "provider_name": g.user["company_name"] or g.user["name"],
            "location": g.user["location"],
            "contact_email": g.user["email"],
            "contact_phone": g.user["phone"],
            "price_unit": "per service",
            "availability": "Available",
        },
    )


@provider_bp.route("/resources/<int:resource_id>/edit", methods=["GET", "POST"])
@role_required("provider", "admin")
def edit_resource(resource_id):
    """Edit an existing resource listing owned by the provider (or admin)."""
    db = get_db()
    resource = db.execute("SELECT * FROM resources WHERE id = ?", (resource_id,)).fetchone()
    if resource is None or (resource["provider_id"] != g.user["id"] and g.user["role"] != "admin"):
        flash("Resource listing not found or unauthorized.", "danger")
        return redirect(url_for("provider.dashboard"))

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        provider_name = (request.form.get("provider_name") or resource["provider_name"]).strip()
        category = (request.form.get("resource_category") or resource["resource_category"]).strip()
        description = (request.form.get("description") or "").strip()
        price_unit = (request.form.get("price_unit") or "per service").strip()
        location = (request.form.get("location") or "").strip()
        availability = (request.form.get("availability") or "Available").strip()
        contact_email = (request.form.get("contact_email") or resource["contact_email"]).strip()
        contact_phone = (request.form.get("contact_phone") or "").strip()
        tags = (request.form.get("tags") or "").strip()

        try:
            price = float(request.form.get("price") or -1)
        except ValueError:
            price = -1

        if len(title) < 3 or price < 0 or not location:
            flash("Please provide valid title, price, and location.", "danger")
            return render_template(
                "provider_resource_form.html",
                mode="edit",
                resource=resource,
                categories=RESOURCE_CATEGORIES,
                form_data=request.form,
            )

        if category not in RESOURCE_CATEGORIES:
            category = resource["resource_category"]
        if availability not in ("Available", "Limited", "Booked"):
            availability = resource["availability"]

        lat, lng = _resolve_coords(location)
        db.execute(
            """
            UPDATE resources
            SET title = ?, provider_name = ?, resource_category = ?, description = ?,
                price = ?, price_unit = ?, location = ?, latitude = ?, longitude = ?,
                availability = ?, contact_email = ?, contact_phone = ?, tags = ?
            WHERE id = ?
            """,
            (
                title,
                provider_name,
                category,
                description,
                price,
                price_unit,
                location,
                lat,
                lng,
                availability,
                contact_email,
                contact_phone,
                tags,
                resource_id,
            ),
        )
        db.commit()
        flash(f"Updated listing '{title}'.", "success")
        return redirect(url_for("provider.dashboard"))

    return render_template(
        "provider_resource_form.html",
        mode="edit",
        resource=resource,
        categories=RESOURCE_CATEGORIES,
        form_data=dict(resource),
    )


@provider_bp.route("/resources/<int:resource_id>/delete", methods=["POST"])
@role_required("provider", "admin")
def delete_resource(resource_id):
    """Remove a resource listing (soft-delete or hard-delete if no requests)."""
    db = get_db()
    resource = db.execute("SELECT * FROM resources WHERE id = ?", (resource_id,)).fetchone()
    if resource is None or (resource["provider_id"] != g.user["id"] and g.user["role"] != "admin"):
        flash("Resource listing not found or unauthorized.", "danger")
        return redirect(url_for("provider.dashboard"))

    db.execute("UPDATE resources SET is_active = 0 WHERE id = ?", (resource_id,))
    db.commit()
    flash(f"Removed listing '{resource['title']}'.", "info")
    return redirect(url_for("provider.dashboard"))


@provider_bp.route("/requests/<int:req_id>/status", methods=["POST"])
@role_required("provider", "admin")
def update_request_status(req_id):
    """Accept, Reject, or Complete an incoming client request."""
    db = get_db()
    req_row = db.execute("SELECT * FROM requests WHERE id = ?", (req_id,)).fetchone()
    if req_row is None or (req_row["provider_id"] != g.user["id"] and g.user["role"] != "admin"):
        flash("Request not found or unauthorized.", "danger")
        return redirect(url_for("provider.dashboard"))

    new_status = (request.form.get("status") or "").strip()
    provider_response = (request.form.get("provider_response") or "").strip()

    if new_status not in ("Accepted", "Rejected", "Completed"):
        flash("Invalid status transition.", "danger")
        return redirect(url_for("provider.dashboard"))

    db.execute(
        """
        UPDATE requests
        SET status = ?, provider_response = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (new_status, provider_response, req_id),
    )

    # Sync linked Smart Project Kit item status automatically
    if req_row["requirement_id"]:
        if new_status == "Accepted":
            db.execute(
                "UPDATE project_requirements SET status = 'Sourced' WHERE id = ?",
                (req_row["requirement_id"],),
            )
        elif new_status == "Completed":
            db.execute(
                "UPDATE project_requirements SET status = 'Completed' WHERE id = ?",
                (req_row["requirement_id"],),
            )

    db.commit()
    flash(f"Request #{req_id} marked as {new_status}.", "success")
    return redirect(url_for("provider.dashboard"))
