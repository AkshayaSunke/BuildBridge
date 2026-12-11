"""Definitions for BuildBridge project categories, 6 predefined templates, and Smart Project Kits."""

PROJECT_CATEGORIES = [
    {
        "key": "Business & Entrepreneurship",
        "label": "Business & Entrepreneurship",
        "description": "Launch studios, retail shops, hospitality ventures, and product startups.",
        "icon": "briefcase",
    },
    {
        "key": "Events & Celebrations",
        "label": "Events & Celebrations",
        "description": "Organize memorable ceremonies, milestone parties, and large weddings.",
        "icon": "sparkles",
    },
    {
        "key": "Custom",
        "label": "Custom Project",
        "description": "Design your own venture or event with custom requirements and budget.",
        "icon": "sliders",
    },
]

PROJECT_TEMPLATES = {
    "ceramics": {
        "key": "ceramics",
        "name": "Ceramics Business",
        "category": "Business & Entrepreneurship",
        "suggested_budget": 12000,
        "summary": "Launch a boutique pottery studio with kilns, wheels, raw clay, moulds, and artisan talent.",
        "icon": "flame",
        "kit_items": [
            {"item_name": "Clay and raw materials", "resource_category": "Raw Materials & Supplies", "quantity": 1, "estimated_cost": 1400, "priority": "High", "notes": "Stoneware, porcelain clay bodies, and glazes"},
            {"item_name": "Pottery wheels", "resource_category": "Machinery & Equipment", "quantity": 2, "estimated_cost": 2600, "priority": "High", "notes": "Electric variable-speed throwing wheels"},
            {"item_name": "Ceramic kiln", "resource_category": "Machinery & Equipment", "quantity": 1, "estimated_cost": 3800, "priority": "High", "notes": "Digital programmable electric studio kiln"},
            {"item_name": "Moulds", "resource_category": "Raw Materials & Supplies", "quantity": 1, "estimated_cost": 800, "priority": "Medium", "notes": "Plaster slip-casting & press moulds"},
            {"item_name": "Skilled artists", "resource_category": "Talent & Staffing", "quantity": 2, "estimated_cost": 2400, "priority": "High", "notes": "Experienced ceramicist and glaze technician"},
            {"item_name": "Packaging", "resource_category": "Packaging & Branding", "quantity": 1, "estimated_cost": 1000, "priority": "Medium", "notes": "Eco-friendly corrugated boxes & protective inserts"},
        ],
    },
    "bouquet": {
        "key": "bouquet",
        "name": "Bouquet Business",
        "category": "Business & Entrepreneurship",
        "suggested_budget": 6500,
        "summary": "Start a modern floral design and curated bouquet studio with cold storage and delivery.",
        "icon": "flower-2",
        "kit_items": [
            {"item_name": "Fresh flowers", "resource_category": "Floral & Botanicals", "quantity": 1, "estimated_cost": 1600, "priority": "High", "notes": "Wholesale seasonal roses, lilies, eucalyptus & fillers"},
            {"item_name": "Wrapping materials", "resource_category": "Packaging & Branding", "quantity": 1, "estimated_cost": 650, "priority": "High", "notes": "Korean matte kraft paper, cellophane & tissue wraps"},
            {"item_name": "Ribbons", "resource_category": "Packaging & Branding", "quantity": 1, "estimated_cost": 350, "priority": "Medium", "notes": "Satin, grosgrain & custom branded ribbons"},
            {"item_name": "Floral designers", "resource_category": "Talent & Staffing", "quantity": 1, "estimated_cost": 1500, "priority": "High", "notes": "Lead floral stylist for signature arrangements"},
            {"item_name": "Storage", "resource_category": "Storage & Logistics", "quantity": 1, "estimated_cost": 1400, "priority": "High", "notes": "Commercial floral display chiller & cold room"},
            {"item_name": "Delivery", "resource_category": "Transportation & Delivery", "quantity": 1, "estimated_cost": 1000, "priority": "Medium", "notes": "Same-day climate-safe local courier partner"},
        ],
    },
    "cafe": {
        "key": "cafe",
        "name": "Café Setup",
        "category": "Business & Entrepreneurship",
        "suggested_budget": 28000,
        "summary": "Build an inviting specialty coffee shop with espresso machines, interior design, and kitchen gear.",
        "icon": "coffee",
        "kit_items": [
            {"item_name": "Coffee machines", "resource_category": "Machinery & Equipment", "quantity": 1, "estimated_cost": 7500, "priority": "High", "notes": "2-group commercial espresso machine & burr grinder"},
            {"item_name": "Furniture", "resource_category": "Furniture & Fixtures", "quantity": 1, "estimated_cost": 5500, "priority": "High", "notes": "Café tables, chairs, counter seating & bar stools"},
            {"item_name": "Kitchen equipment", "resource_category": "Machinery & Equipment", "quantity": 1, "estimated_cost": 4800, "priority": "High", "notes": "Undercounter fridge, ovens, blenders & prep station"},
            {"item_name": "Raw materials", "resource_category": "Raw Materials & Supplies", "quantity": 1, "estimated_cost": 2400, "priority": "High", "notes": "Specialty Arabica beans, syrups, milk & bakery stock"},
            {"item_name": "Interior designers", "resource_category": "Design & Interiors", "quantity": 1, "estimated_cost": 4200, "priority": "Medium", "notes": "Space layout, lighting, signage & acoustic styling"},
            {"item_name": "Staff", "resource_category": "Talent & Staffing", "quantity": 3, "estimated_cost": 3600, "priority": "High", "notes": "Head barista, pastry prep & front-of-house crew"},
        ],
    },
    "housewarming": {
        "key": "housewarming",
        "name": "Housewarming Ceremony",
        "category": "Events & Celebrations",
        "suggested_budget": 4500,
        "summary": "Host a warm, welcoming home blessing and reception with decor, catering, and photography.",
        "icon": "home",
        "kit_items": [
            {"item_name": "Decorations", "resource_category": "Decor & Styling", "quantity": 1, "estimated_cost": 950, "priority": "High", "notes": "Fresh floral torans, fairy lights & entryway styling"},
            {"item_name": "Catering", "resource_category": "Catering & Bakery", "quantity": 1, "estimated_cost": 1600, "priority": "High", "notes": "Traditional & modern buffet for 60 guests"},
            {"item_name": "Cleaning", "resource_category": "Cleaning & Maintenance", "quantity": 1, "estimated_cost": 450, "priority": "High", "notes": "Pre-event deep clean & post-event tidy-up crew"},
            {"item_name": "Furniture", "resource_category": "Furniture & Fixtures", "quantity": 1, "estimated_cost": 650, "priority": "Medium", "notes": "Extra lounge seating, dining tables & linens"},
            {"item_name": "Photography", "resource_category": "Photography & Media", "quantity": 1, "estimated_cost": 850, "priority": "Medium", "notes": "Candid family & home architecture photo session"},
        ],
    },
    "birthday": {
        "key": "birthday",
        "name": "Birthday Party",
        "category": "Events & Celebrations",
        "suggested_budget": 5200,
        "summary": "Plan an unforgettable birthday celebration with a custom cake, venue, balloons, and entertainment.",
        "icon": "cake",
        "kit_items": [
            {"item_name": "Cake", "resource_category": "Catering & Bakery", "quantity": 1, "estimated_cost": 350, "priority": "High", "notes": "Custom tiered theme cake & dessert table"},
            {"item_name": "Balloons", "resource_category": "Decor & Styling", "quantity": 1, "estimated_cost": 450, "priority": "Medium", "notes": "Organic balloon arch, backdrop & table centerpieces"},
            {"item_name": "Venue", "resource_category": "Venues & Spaces", "quantity": 1, "estimated_cost": 1500, "priority": "High", "notes": "Private rooftop lounge or garden party hall"},
            {"item_name": "Catering", "resource_category": "Catering & Bakery", "quantity": 1, "estimated_cost": 1400, "priority": "High", "notes": "Appetizers, live stations & kids/adult beverages"},
            {"item_name": "Photography", "resource_category": "Photography & Media", "quantity": 1, "estimated_cost": 700, "priority": "Medium", "notes": "Event photographer & instant print photobooth"},
            {"item_name": "Entertainment", "resource_category": "Entertainment & Music", "quantity": 1, "estimated_cost": 800, "priority": "Medium", "notes": "DJ, acoustic host or interactive magic/games"},
        ],
    },
    "wedding": {
        "key": "wedding",
        "name": "Wedding",
        "category": "Events & Celebrations",
        "suggested_budget": 35000,
        "summary": "Orchestrate a complete wedding experience with venue, catering, bridal styling, florals, and transport.",
        "icon": "heart",
        "kit_items": [
            {"item_name": "Venue", "resource_category": "Venues & Spaces", "quantity": 1, "estimated_cost": 11000, "priority": "High", "notes": "Grand banquet hall & outdoor ceremony lawn"},
            {"item_name": "Catering", "resource_category": "Catering & Bakery", "quantity": 1, "estimated_cost": 9500, "priority": "High", "notes": "Multi-cuisine gourmet dining for 250 guests"},
            {"item_name": "Photography", "resource_category": "Photography & Media", "quantity": 1, "estimated_cost": 4200, "priority": "High", "notes": "Candid photography, cinema film & drone coverage"},
            {"item_name": "Makeup artists", "resource_category": "Beauty & Styling", "quantity": 1, "estimated_cost": 2200, "priority": "High", "notes": "Bridal HD/airbrush makeup & hair styling team"},
            {"item_name": "Flowers", "resource_category": "Floral & Botanicals", "quantity": 1, "estimated_cost": 2800, "priority": "Medium", "notes": "Bridal bouquets, mandap/aisle florals & garlands"},
            {"item_name": "Stage decoration", "resource_category": "Decor & Styling", "quantity": 1, "estimated_cost": 3500, "priority": "High", "notes": "Custom stage backdrop, lighting & floral drapery"},
            {"item_name": "Transportation", "resource_category": "Transportation & Delivery", "quantity": 1, "estimated_cost": 1800, "priority": "Medium", "notes": "Luxury bridal car & guest shuttle coaches"},
        ],
    },
    "custom": {
        "key": "custom",
        "name": "Custom Project",
        "category": "Custom",
        "suggested_budget": 5000,
        "summary": "Build a tailored checklist for your unique business venture, pop-up, or celebration.",
        "icon": "sliders",
        "kit_items": [
            {"item_name": "Primary Space / Venue", "resource_category": "Venues & Spaces", "quantity": 1, "estimated_cost": 1500, "priority": "High", "notes": "Core physical location or studio setup"},
            {"item_name": "Core Equipment / Supplies", "resource_category": "Raw Materials & Supplies", "quantity": 1, "estimated_cost": 1200, "priority": "High", "notes": "Essential tools and materials for launch"},
            {"item_name": "Specialist / Talent Support", "resource_category": "Talent & Staffing", "quantity": 1, "estimated_cost": 1000, "priority": "Medium", "notes": "Skilled professionals or operational help"},
        ],
    },
}

RESOURCE_CATEGORIES = [
    "Machinery & Equipment",
    "Raw Materials & Supplies",
    "Talent & Staffing",
    "Packaging & Branding",
    "Floral & Botanicals",
    "Storage & Logistics",
    "Transportation & Delivery",
    "Furniture & Fixtures",
    "Design & Interiors",
    "Decor & Styling",
    "Catering & Bakery",
    "Cleaning & Maintenance",
    "Photography & Media",
    "Venues & Spaces",
    "Entertainment & Music",
    "Beauty & Styling",
]


def get_template_by_key(template_key):
    """Return template metadata dict for a given template key, defaulting to custom."""
    return PROJECT_TEMPLATES.get(template_key, PROJECT_TEMPLATES["custom"])


def get_kit_items_for_template(template_key):
    """Return a fresh list of Smart Project Kit item dicts for the given template key."""
    template = get_template_by_key(template_key)
    return [dict(item) for item in template["kit_items"]]
