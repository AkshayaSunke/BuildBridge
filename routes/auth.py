"""User & Provider registration, login, and logout routes."""

import re
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import get_db
from services.auth import get_home_route_for_role, login_user_session

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new User (Project Creator) or Resource Provider."""
    if g.get("user"):
        return redirect(get_home_route_for_role(g.user["role"]))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""
        role = (request.form.get("role") or "user").strip()
        location = (request.form.get("location") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        company_name = (request.form.get("company_name") or "").strip()

        errors = []
        if len(name) < 2:
            errors.append("Full name must be at least 2 characters.")
        if not EMAIL_REGEX.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if role not in ("user", "provider"):
            errors.append("Please select a valid account type.")
        if not location:
            errors.append("City / Location is required for smart matching.")
        if role == "provider" and not company_name:
            company_name = name

        db = get_db()
        if not errors:
            existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                errors.append("An account with this email already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "register.html",
                form_data=request.form,
            )

        pw_hash = generate_password_hash(password)
        cur = db.execute(
            """
            INSERT INTO users (name, email, password_hash, role, location, phone, company_name)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, email, pw_hash, role, location, phone, company_name),
        )
        db.commit()

        new_user = db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
        login_user_session(new_user)
        flash(f"Welcome to BuildBridge, {name}! Your {role} account is ready.", "success")
        return redirect(get_home_route_for_role(role))

    default_role = request.args.get("role", "user")
    if default_role not in ("user", "provider"):
        default_role = "user"
    return render_template("register.html", form_data={"role": default_role})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing user, provider, or admin."""
    if g.get("user"):
        return redirect(get_home_route_for_role(g.user["role"]))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("login.html", email=email)

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html", email=email)

        if not user["is_active"]:
            flash("This account has been deactivated by an administrator.", "danger")
            return render_template("login.html", email=email)

        login_user_session(user)
        flash(f"Welcome back, {user['name']}!", "success")

        next_url = request.args.get("next") or request.form.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)
        return redirect(get_home_route_for_role(user["role"]))

    return render_template("login.html", email="")


@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    """Clear the user session and redirect to landing page."""
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.landing"))
