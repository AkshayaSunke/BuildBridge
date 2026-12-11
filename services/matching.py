"""Smart Matching recommendation engine and Budget Tracker analytics."""

import re


def _tokenize(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def calculate_match_score(resource, project=None, target_category=None, target_budget=None, target_location=None):
    """
    Score a resource provider (0-100) based on:
    1. Resource Category & Requirement relevance (40 pts)
    2. Budget fit (25 pts)
    3. Location proximity (15 pts)
    4. Availability (10 pts)
    5. Provider Rating & Review reliability (10 pts)
    Returns (score_int, match_reasons_list).
    """
    score = 0.0
    reasons = []

    res_cat = (resource["resource_category"] or "").strip().lower()
    res_price = float(resource["price"] or 0)
    res_loc = (resource["location"] or "").strip().lower()
    res_avail = (resource["availability"] or "Available").strip()
    res_rating = float(resource["rating"] or 0)
    res_reviews = int(resource["review_count"] or 0)
    res_text_tokens = _tokenize(
        f"{resource['title']} {resource['description']} {resource['tags']} {resource['resource_category']}"
    )

    # 1. Category & Project Requirement Fit (max 40 pts)
    needed_categories = []
    requirement_tokens = set()
    if project:
        for req in project.get("requirements", []):
            if req.get("status") != "Completed":
                needed_categories.append((req.get("resource_category") or "").lower())
                requirement_tokens |= _tokenize(req.get("item_name", ""))

    if target_category:
        tc = target_category.strip().lower()
        if res_cat == tc:
            score += 40
            reasons.append("Exact Category Match")
        elif tc in res_cat or res_cat in tc or (_tokenize(tc) & res_text_tokens):
            score += 24
            reasons.append("Related Category")
        else:
            score += 6
    elif needed_categories:
        if res_cat in needed_categories:
            score += 36
            if requirement_tokens & res_text_tokens:
                score += 4
            reasons.append("Matches Project Kit")
        elif requirement_tokens & res_text_tokens:
            score += 24
            reasons.append("Relevant to Kit Items")
        else:
            score += 10
    else:
        # Neutral baseline when browsing without a project or category filter
        score += 25

    # 2. Budget Fit (max 25 pts)
    budget_ref = None
    if target_budget is not None and float(target_budget) > 0:
        budget_ref = float(target_budget)
    elif project:
        # Check if any matching requirement has an estimated_cost
        matching_costs = [
            float(r["estimated_cost"])
            for r in project.get("requirements", [])
            if (r.get("resource_category") or "").lower() == res_cat and float(r.get("estimated_cost") or 0) > 0
        ]
        if matching_costs:
            budget_ref = sum(matching_costs) / len(matching_costs)
        elif float(project.get("estimated_budget") or 0) > 0:
            req_count = max(len(project.get("requirements", [])), 4)
            budget_ref = float(project["estimated_budget"]) / req_count

    if budget_ref and budget_ref > 0:
        ratio = res_price / budget_ref
        if ratio <= 0.85:
            score += 25
            reasons.append("Great Value")
        elif ratio <= 1.05:
            score += 22
            reasons.append("Within Budget")
        elif ratio <= 1.30:
            score += 14
        elif ratio <= 1.60:
            score += 7
        else:
            score += 2
    else:
        score += 16

    # 3. Location Proximity (max 15 pts)
    loc_ref = (target_location or (project.get("location") if project else "") or "").strip().lower()
    if loc_ref:
        loc_tokens = _tokenize(loc_ref)
        res_loc_tokens = _tokenize(res_loc)
        if loc_ref == res_loc or (loc_tokens and loc_tokens == res_loc_tokens):
            score += 15
            reasons.append("Same City")
        elif loc_tokens & res_loc_tokens:
            score += 12
            reasons.append("Nearby Location")
        elif "nationwide" in res_loc or "remote" in res_loc or "pan-" in res_loc:
            score += 10
            reasons.append("Nationwide Delivery")
        else:
            score += 4
    else:
        score += 10

    # 4. Availability (max 10 pts)
    if res_avail == "Available":
        score += 10
        reasons.append("Ready Now")
    elif res_avail == "Limited":
        score += 5
    else:
        score += 0

    # 5. Ratings & Review Volume (max 10 pts)
    rating_pts = min(8.5, (res_rating / 5.0) * 8.5)
    review_bonus = min(1.5, res_reviews * 0.15)
    score += rating_pts + review_bonus
    if res_rating >= 4.7:
        reasons.append("Top Rated")

    final_score = max(0, min(100, round(score)))
    return final_score, reasons[:3]


def rank_resources_for_project(resources, project=None, target_category=None, target_budget=None, target_location=None):
    """Attach match_score and match_reasons to each resource dict and return sorted highest first."""
    enriched = []
    for row in resources:
        item = dict(row)
        score, reasons = calculate_match_score(
            item,
            project=project,
            target_category=target_category,
            target_budget=target_budget,
            target_location=target_location,
        )
        item["match_score"] = score
        item["match_reasons"] = reasons
        enriched.append(item)

    enriched.sort(key=lambda r: (r["match_score"], r["rating"], -r["price"]), reverse=True)
    return enriched


def compute_project_budget_summary(project_row, requirements, requests_list, expenses_list):
    """
    Compute full financial metrics for the Budget Tracker:
    - estimated_budget: Project's target budget
    - planned_kit_cost: Sum of (quantity * estimated_cost) from Smart Project Kit
    - committed_cost: Sum of quoted_price for Accepted or Completed requests
    - pending_cost: Sum of quoted_price for Pending requests
    - actual_expenses: Sum of recorded expenses in expenses table
    - total_projected_spend: max(actual_expenses, committed_cost) + non-overlapping actuals
      Specifically: actual_expenses + committed requests that don't yet have an expense logged.
    - remaining_budget: estimated_budget - actual_expenses
    - utilization_pct: percentage of estimated_budget used by actual_expenses
    - committed_utilization_pct: percentage including committed requests not yet paid
    - is_over_budget: True if actual_expenses > estimated_budget
    - is_committed_over_budget: True if effective_spend > estimated_budget
    """
    estimated_budget = float(project_row["estimated_budget"] or 0)
    planned_kit_cost = sum(
        float(r["estimated_cost"] or 0) * int(r["quantity"] or 1) for r in requirements
    )
    committed_cost = sum(
        float(req["quoted_price"] or 0)
        for req in requests_list
        if req["status"] in ("Accepted", "Completed")
    )
    pending_cost = sum(
        float(req["quoted_price"] or 0)
        for req in requests_list
        if req["status"] == "Pending"
    )
    actual_expenses = sum(float(exp["amount"] or 0) for exp in expenses_list)

    # Track which accepted/completed requests already have an expense row linked
    paid_request_ids = {exp["request_id"] for exp in expenses_list if exp["request_id"] is not None}
    unpaid_committed = sum(
        float(req["quoted_price"] or 0)
        for req in requests_list
        if req["status"] in ("Accepted", "Completed") and req["id"] not in paid_request_ids
    )
    total_projected = actual_expenses + unpaid_committed

    remaining_budget = estimated_budget - actual_expenses
    projected_remaining = estimated_budget - total_projected
    utilization_pct = round((actual_expenses / estimated_budget) * 100, 1) if estimated_budget > 0 else 0.0
    projected_utilization_pct = round((total_projected / estimated_budget) * 100, 1) if estimated_budget > 0 else 0.0

    # Category breakdown for Chart.js
    category_totals = {}
    for exp in expenses_list:
        cat = exp["category"] or "Other"
        category_totals[cat] = category_totals.get(cat, 0.0) + float(exp["amount"] or 0)

    planned_category_totals = {}
    for req in requirements:
        cat = req["resource_category"] or "Other"
        planned_category_totals[cat] = planned_category_totals.get(cat, 0.0) + (
            float(req["estimated_cost"] or 0) * int(req["quantity"] or 1)
        )

    return {
        "estimated_budget": round(estimated_budget, 2),
        "planned_kit_cost": round(planned_kit_cost, 2),
        "committed_cost": round(committed_cost, 2),
        "unpaid_committed": round(unpaid_committed, 2),
        "pending_cost": round(pending_cost, 2),
        "actual_expenses": round(actual_expenses, 2),
        "total_projected": round(total_projected, 2),
        "remaining_budget": round(remaining_budget, 2),
        "projected_remaining": round(projected_remaining, 2),
        "utilization_pct": utilization_pct,
        "projected_utilization_pct": projected_utilization_pct,
        "is_over_budget": actual_expenses > estimated_budget if estimated_budget > 0 else False,
        "is_projected_over_budget": total_projected > estimated_budget if estimated_budget > 0 else False,
        "is_near_limit": 85.0 <= utilization_pct <= 100.0,
        "category_totals": category_totals,
        "planned_category_totals": planned_category_totals,
    }
