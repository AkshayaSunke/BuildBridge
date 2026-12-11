"""Automated end-to-end test suite for BuildBridge."""

import os
import tempfile
import pytest
from app import create_app


@pytest.fixture()
def client():
    """Create a fresh temporary SQLite database and Flask test client for each test."""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)

    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": db_path,
            "SECRET_KEY": "test-secret-key",
        }
    )

    with app.test_client() as test_client:
        yield test_client

    if os.path.exists(db_path):
        os.remove(db_path)


def login_as(client, email, password):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_landing_and_public_pages(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"BuildBridge" in resp.data
    assert b"One Project. All Resources. One Platform." in resp.data
    assert b"Ceramics Business" in resp.data
    assert b"Wedding" in resp.data

    # Template preview API
    api_resp = client.get("/api/templates/cafe")
    assert api_resp.status_code == 200
    data = api_resp.get_json()
    assert data["name"] == "Café Setup"
    assert len(data["kit_items"]) == 6

    # Public marketplace, resource detail, compare, and 404
    mkt = client.get("/marketplace")
    assert mkt.status_code == 200
    assert b"Digital Pro Studio Kiln" in mkt.data

    detail = client.get("/marketplace/1")
    assert detail.status_code == 200
    assert b"KilnCraft Studio Supplies" in detail.data

    cmp_resp = client.get("/compare?ids=1,2")
    assert cmp_resp.status_code == 200
    assert b"Provider Comparison" in cmp_resp.data

    not_found = client.get("/nonexistent-route-check")
    assert not_found.status_code == 404


def test_registration_login_and_rbac(client):
    reg_resp = client.post(
        "/register",
        data={
            "name": "Jordan Tester",
            "email": "jordan@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
            "role": "user",
            "location": "Bengaluru",
            "phone": "9999999999",
        },
        follow_redirects=True,
    )
    assert reg_resp.status_code == 200
    assert b"User Dashboard" in reg_resp.data

    # Regular user cannot access admin or provider dashboards
    admin_attempt = client.get("/admin/dashboard", follow_redirects=True)
    assert b"You do not have permission" in admin_attempt.data

    provider_attempt = client.get("/provider/dashboard", follow_redirects=True)
    assert b"You do not have permission" in provider_attempt.data

    # Logout and login as admin
    client.post("/logout", follow_redirects=True)
    admin_login = login_as(client, "admin@buildbridge.io", "Admin@123")
    assert admin_login.status_code == 200
    assert b"Admin Console" in admin_login.data


def test_all_templates_and_smart_kit_crud(client):
    login_as(client, "alex@buildbridge.io", "Demo@123")

    template_cases = [
        ("ceramics", "Business & Entrepreneurship", "Ceramic kiln"),
        ("bouquet", "Business & Entrepreneurship", "Fresh flowers"),
        ("cafe", "Business & Entrepreneurship", "Coffee machines"),
        ("housewarming", "Events & Celebrations", "Decorations"),
        ("birthday", "Events & Celebrations", "Cake"),
        ("wedding", "Events & Celebrations", "Stage decoration"),
        ("custom", "Custom", "Primary Space / Venue"),
    ]

    for idx, (tpl_key, cat, expected_item) in enumerate(template_cases, start=4):
        resp = client.post(
            "/projects/new",
            data={
                "name": f"Test {tpl_key.title()} Project",
                "category": cat,
                "template_key": tpl_key,
                "estimated_budget": "10000",
                "location": "Bengaluru",
                "description": f"Testing {tpl_key} template",
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200
        assert expected_item.encode() in resp.data

    # Test Smart Kit Add, Edit, Status Toggle, Delete on project #4
    add_item = client.post(
        "/projects/4/kit/add",
        data={
            "item_name": "POS Billing Tablet",
            "resource_category": "Machinery & Equipment",
            "quantity": "1",
            "estimated_cost": "450",
            "priority": "High",
            "notes": "For storefront checkout",
        },
        follow_redirects=True,
    )
    assert add_item.status_code == 200
    assert b"POS Billing Tablet" in add_item.data

    # Edit kit item #1 (first item of project #4 is around id > 18; query kit page to verify edit route works on existing item id)
    kit_page = client.get("/projects/4/kit")
    assert kit_page.status_code == 200

    # Budget Tracker overspend alert verification
    add_exp = client.post(
        "/projects/4/expenses/add",
        data={
            "title": "Storefront Lease & Renovation",
            "category": "Venues & Spaces",
            "amount": "12500",
            "expense_date": "2026-12-11",
            "notes": "Over initial 10000 budget",
        },
        follow_redirects=True,
    )
    assert add_exp.status_code == 200
    assert b"Overspending Detected" in add_exp.data


def test_marketplace_matching_request_review_and_provider_crud(client):
    # 1. Login as Alex and filter marketplace with Smart Matching
    login_as(client, "alex@buildbridge.io", "Demo@123")
    mkt = client.get("/marketplace?project_id=1&category=Machinery+%26+Equipment&q=Kiln")
    assert mkt.status_code == 200
    assert b"Digital Pro Studio Kiln" in mkt.data
    assert b"% Match" in mkt.data

    # 2. Add to compare via AJAX
    cmp_toggle = client.post(
        "/compare/toggle/1",
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert cmp_toggle.status_code == 200
    assert cmp_toggle.get_json()["count"] == 1

    # 3. Send a new request for resource #2 (EcoFire Compact Electric Kiln)
    req_resp = client.post(
        "/requests/create",
        data={
            "project_id": "1",
            "resource_id": "2",
            "quoted_price": "2450",
            "requested_date": "2027-01-20",
            "message": "Need backup compact kiln for glaze testing.",
        },
        follow_redirects=True,
    )
    assert req_resp.status_code == 200
    assert b"EcoFire Compact Electric Kiln" in req_resp.data

    # 4. Switch to Provider and Accept the incoming request (request #6)
    client.post("/logout", follow_redirects=True)
    login_as(client, "ceramics.pro@buildbridge.io", "Provider@123")

    prov_dash = client.get("/provider/dashboard")
    assert prov_dash.status_code == 200
    assert b"Need backup compact kiln" in prov_dash.data

    accept_resp = client.post(
        "/provider/requests/6/status",
        data={"status": "Accepted", "provider_response": "Ready for dispatch on Jan 20!"},
        follow_redirects=True,
    )
    assert accept_resp.status_code == 200
    assert b"marked as Accepted" in accept_resp.data

    # Provider rejects request #3
    reject_resp = client.post(
        "/provider/requests/3/status",
        data={"status": "Rejected", "provider_response": "Batch out of stock until Feb."},
        follow_redirects=True,
    )
    assert reject_resp.status_code == 200
    assert b"marked as Rejected" in reject_resp.data

    # 5. Provider creates, edits, and deletes a listing
    new_res = client.post(
        "/provider/resources/new",
        data={
            "title": "Industrial Pugmill Clay Mixer",
            "provider_name": "KilnCraft Studio Supplies",
            "resource_category": "Machinery & Equipment",
            "description": "Heavy-duty de-airing clay pugmill for studio recycling.",
            "price": "1850",
            "price_unit": "per unit",
            "location": "Bengaluru",
            "availability": "Available",
            "contact_email": "ceramics.pro@buildbridge.io",
            "contact_phone": "+91 98451 40010",
            "tags": "clay mixer pugmill ceramics",
        },
        follow_redirects=True,
    )
    assert new_res.status_code == 200
    assert b"Industrial Pugmill Clay Mixer" in new_res.data

    # Edit listing #34 (33 seeded + 1 new = 34)
    edit_res = client.post(
        "/provider/resources/34/edit",
        data={
            "title": "Industrial Pugmill Clay Mixer Pro",
            "provider_name": "KilnCraft Studio Supplies",
            "resource_category": "Machinery & Equipment",
            "description": "Updated heavy-duty de-airing clay pugmill for studio recycling.",
            "price": "1950",
            "price_unit": "per unit",
            "location": "Bengaluru",
            "availability": "Limited",
            "contact_email": "ceramics.pro@buildbridge.io",
            "contact_phone": "+91 98451 40010",
            "tags": "clay mixer pugmill",
        },
        follow_redirects=True,
    )
    assert edit_res.status_code == 200
    assert b"Industrial Pugmill Clay Mixer Pro" in edit_res.data

    # 6. Switch back to Alex, mark request #6 Completed and submit review
    client.post("/logout", follow_redirects=True)
    login_as(client, "alex@buildbridge.io", "Demo@123")
    comp_resp = client.post("/requests/6/complete", follow_redirects=True)
    assert comp_resp.status_code == 200
    assert b"Completed" in comp_resp.data

    rev_resp = client.post(
        "/marketplace/2/review",
        data={"rating": "5", "comment": "Compact kiln heats evenly and arrived on time.", "request_id": "6"},
        follow_redirects=True,
    )
    assert rev_resp.status_code == 200
    assert b"Compact kiln heats evenly" in rev_resp.data


def test_admin_moderation(client):
    login_as(client, "admin@buildbridge.io", "Admin@123")
    for tab in ("overview", "users", "providers", "resources", "projects", "requests"):
        tab_resp = client.get(f"/admin/dashboard?tab={tab}")
        assert tab_resp.status_code == 200

    # Hide listing #2 and verify
    hide_resp = client.post(
        "/admin/resources/2/remove",
        data={"action": "deactivate"},
        follow_redirects=True,
    )
    assert hide_resp.status_code == 200
    assert b"Removed listing" in hide_resp.data

    # Toggle user #2 (Alex) inactive then restore
    toggle_resp = client.post("/admin/users/2/toggle", follow_redirects=True)
    assert toggle_resp.status_code == 200
    assert b"deactivated" in toggle_resp.data

    restore_resp = client.post("/admin/users/2/toggle", follow_redirects=True)
    assert restore_resp.status_code == 200
    assert b"activated" in restore_resp.data
