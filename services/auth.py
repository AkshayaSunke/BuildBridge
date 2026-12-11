"""Authentication, session management, and Role-Based Access Control (RBAC) helpers."""

from functools import wraps
from flask import flash, g, redirect, request, session, url_for
from database.db import get_db


def load_logged_in_user():
    """Load the authenticated user from SQLite into flask.g for the current request."""
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        return None

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None or not user["is_active"]:
        session.clear()
        g.user = None
        return None

    g.user = user
    return user


def login_user_session(user_row):
    """Store authenticated user details in a secure Flask session."""
    session.clear()
    session["user_id"] = user_row["id"]
    session["user_role"] = user_row["role"]
    session.permanent = True


def login_required(view):
    """Redirect unauthenticated visitors to the login page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("user") is None:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped_view


def role_required(*allowed_roles):
    """Restrict access to users whose role matches one of allowed_roles."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            user = g.get("user")
            if user is None:
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if user["role"] not in allowed_roles:
                flash("You do not have permission to access that section.", "danger")
                return redirect(get_home_route_for_role(user["role"]))
            return view(*args, **kwargs)
        return wrapped_view
    return decorator


def get_home_route_for_role(role):
    """Return the appropriate dashboard URL for the given user role."""
    if role == "admin":
        return url_for("admin.dashboard")
    if role == "provider":
        return url_for("provider.dashboard")
    return url_for("projects.dashboard")
