"""Seed SQLite database with realistic hackathon demo users, projects, kits, resources, requests, expenses, and reviews."""

from werkzeug.security import generate_password_hash
from services.templates_data import get_kit_items_for_template


def seed_if_empty(db):
    """Populate initial demo data if the users table is empty."""
    existing = db.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
    if existing > 0:
        return

    # 1. Seed Users (Admin, Demo Project Creator, and 6 Specialized Providers)
    users_data = [
        (
            "Elena Vance",
            "admin@buildbridge.io",
            generate_password_hash("Admin@123"),
            "admin",
            "Bengaluru",
            "+91 98450 11000",
            "BuildBridge HQ",
        ),
        (
            "Alex Rivera",
            "alex@buildbridge.io",
            generate_password_hash("Demo@123"),
            "user",
            "Bengaluru",
            "+91 98450 22001",
            "Rivera Ventures",
        ),
        (
            "Maya Lin",
            "maya@buildbridge.io",
            generate_password_hash("Demo@123"),
            "user",
            "Mumbai",
            "+91 98201 33002",
            "Lin Events Studio",
        ),
        (
            "KilnCraft Studio Supplies",
            "ceramics.pro@buildbridge.io",
            generate_password_hash("Provider@123"),
            "provider",
            "Bengaluru",
            "+91 98451 40010",
            "KilnCraft Industrial & Clay Co.",
        ),
        (
            "BloomVault Botanicals",
            "floral.studio@buildbridge.io",
            generate_password_hash("Provider@123"),
            "provider",
            "Bengaluru",
            "+91 98452 50020",
            "BloomVault Cold-Chain Florals",
        ),
        (
            "BrewTech Commercial",
            "cafe.equip@buildbridge.io",
            generate_password_hash("Provider@123"),
            "provider",
            "Mumbai",
            "+91 98202 60030",
            "BrewTech Espresso & Interiors",
        ),
        (
            "GrandVista Celebrations",
            "events.celebrate@buildbridge.io",
            generate_password_hash("Provider@123"),
            "provider",
            "Bengaluru",
            "+91 98453 70040",
            "GrandVista Venues & Decor",
        ),
        (
            "Saffron & Sage Hospitality",
            "gourmet.cater@buildbridge.io",
            generate_password_hash("Provider@123"),
            "provider",
            "Delhi",
            "+91 98101 80050",
            "Saffron & Sage Catering",
        ),
        (
            "Lumiere Media & Talent",
            "lens.media@buildbridge.io",
            generate_password_hash("Provider@123"),
            "provider",
            "Bengaluru",
            "+91 98454 90060",
            "Lumiere Collective",
        ),
    ]

    user_ids = {}
    for name, email, pw_hash, role, loc, phone, company in users_data:
        cur = db.execute(
            """
            INSERT INTO users (name, email, password_hash, role, location, phone, company_name)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, email, pw_hash, role, loc, phone, company),
        )
        user_ids[email] = cur.lastrowid

    p_ceramics = user_ids["ceramics.pro@buildbridge.io"]
    p_floral = user_ids["floral.studio@buildbridge.io"]
    p_cafe = user_ids["cafe.equip@buildbridge.io"]
    p_events = user_ids["events.celebrate@buildbridge.io"]
    p_cater = user_ids["gourmet.cater@buildbridge.io"]
    p_media = user_ids["lens.media@buildbridge.io"]

    # 2. Seed 28 Realistic Resource Listings across all 6 templates & categories
    # (provider_id, title, provider_name, category, description, price, price_unit, location, lat, lng, rating, review_count, availability, email, phone, tags)
    resources_data = [
        # Ceramics Business Resources
        (
            p_ceramics,
            "Digital Pro Studio Kiln (180L Cone 10)",
            "KilnCraft Studio Supplies",
            "Machinery & Equipment",
            "Programmable front-loading electric ceramic kiln with 12-segment ramp controller, kiln furniture kit, and 2-year warranty.",
            3650.0,
            "per unit",
            "Bengaluru",
            12.9716,
            77.5946,
            4.9,
            18,
            "Available",
            "ceramics.pro@buildbridge.io",
            "+91 98451 40010",
            "ceramic kiln pottery firing studio equipment",
        ),
        (
            p_ceramics,
            "EcoFire Compact Electric Kiln (100L)",
            "KilnCraft Studio Supplies",
            "Machinery & Equipment",
            "Energy-efficient starter kiln ideal for small ceramics studios and test batches. Includes digital pyrometer.",
            2450.0,
            "per unit",
            "Mumbai",
            19.0760,
            72.8777,
            4.6,
            11,
            "Available",
            "ceramics.pro@buildbridge.io",
            "+91 98451 40010",
            "ceramic kiln starter pottery studio",
        ),
        (
            p_ceramics,
            "Brushless Silent Pottery Wheel Bundle (2x)",
            "KilnCraft Studio Supplies",
            "Machinery & Equipment",
            "Two heavy-duty variable-speed electric pottery wheels with splash pans, bat pins, and foot pedals.",
            2350.0,
            "per pair",
            "Bengaluru",
            12.9352,
            77.6245,
            4.8,
            14,
            "Available",
            "ceramics.pro@buildbridge.io",
            "+91 98451 40010",
            "pottery wheels throwing ceramics studio",
        ),
        (
            p_ceramics,
            "Artisan Stoneware & Porcelain Clay Pack (500kg)",
            "KilnCraft Studio Supplies",
            "Raw Materials & Supplies",
            "De-aired stoneware, translucent porcelain, food-safe glazes, oxides, and custom plaster casting moulds.",
            1250.0,
            "per batch",
            "Bengaluru",
            12.9784,
            77.6408,
            4.7,
            22,
            "Available",
            "ceramics.pro@buildbridge.io",
            "+91 98451 40010",
            "clay raw materials moulds glaze stoneware porcelain",
        ),
        (
            p_ceramics,
            "Custom Slip-Casting Plaster Mould Set (24 pcs)",
            "KilnCraft Studio Supplies",
            "Raw Materials & Supplies",
            "Precision-milled plaster moulds for mugs, dinner plates, bowls, and minimalist vases ready for production.",
            740.0,
            "per set",
            "Nationwide",
            12.9716,
            77.5946,
            4.5,
            9,
            "Available",
            "ceramics.pro@buildbridge.io",
            "+91 98451 40010",
            "moulds plaster slip casting ceramics",
        ),
        (
            p_media,
            "Master Ceramicist & Glaze Specialist Placement",
            "Lumiere Media & Talent",
            "Talent & Staffing",
            "Two experienced ceramic artists (1 wheel thrower, 1 glaze chemist) available on a 3-month studio launch contract.",
            2200.0,
            "per contract",
            "Bengaluru",
            12.9611,
            77.6387,
            4.8,
            12,
            "Limited",
            "lens.media@buildbridge.io",
            "+91 98454 90060",
            "skilled artists ceramicist talent staffing",
        ),
        (
            p_ceramics,
            "Shockproof Kraft Ceramic Packaging Suite",
            "KilnCraft Studio Supplies",
            "Packaging & Branding",
            "500 double-wall corrugated boxes with molded pulp inserts, custom foil branding stickers, and tissue.",
            920.0,
            "per 500 units",
            "Nationwide",
            12.9716,
            77.5946,
            4.7,
            16,
            "Available",
            "ceramics.pro@buildbridge.io",
            "+91 98451 40010",
            "packaging boxes branding ceramics fragile",
        ),
        # Bouquet Business Resources
        (
            p_floral,
            "Daily Farm-Fresh Wholesale Flower Subscription",
            "BloomVault Botanicals",
            "Floral & Botanicals",
            "Direct farm-to-studio supply of Ecuadorian roses, tulips, eucalyptus, baby's breath, and seasonal foliage.",
            1450.0,
            "per month",
            "Bengaluru",
            12.9719,
            77.6412,
            4.9,
            27,
            "Available",
            "floral.studio@buildbridge.io",
            "+91 98452 50020",
            "fresh flowers floral bouquet roses foliage",
        ),
        (
            p_floral,
            "Boutique Korean Wrap & Satin Ribbon Kit",
            "BloomVault Botanicals",
            "Packaging & Branding",
            "Waterproof matte bouquet papers, embossed tissue, grosgrain & satin ribbons, and gold-foil gift tags.",
            850.0,
            "per bundle",
            "Nationwide",
            12.9719,
            77.6412,
            4.8,
            19,
            "Available",
            "floral.studio@buildbridge.io",
            "+91 98452 50020",
            "wrapping materials ribbons bouquet packaging",
        ),
        (
            p_floral,
            "Commercial Glass-Door Floral Chiller & Cold Room",
            "BloomVault Botanicals",
            "Storage & Logistics",
            "Humidity-controlled 4-door floral display cooler (2°C-6°C) keeps stems crisp for up to 14 days.",
            1320.0,
            "per quarter",
            "Bengaluru",
            12.9141,
            77.6411,
            4.7,
            10,
            "Available",
            "floral.studio@buildbridge.io",
            "+91 98452 50020",
            "storage floral chiller cold room bouquet",
        ),
        (
            p_floral,
            "Lead Floral Stylist & Bouquet Designer",
            "BloomVault Botanicals",
            "Talent & Staffing",
            "Certified ikebana & European hand-tied bouquet specialist to design launch collections and train staff.",
            1380.0,
            "per month",
            "Bengaluru",
            12.9538,
            77.5936,
            4.9,
            15,
            "Available",
            "floral.studio@buildbridge.io",
            "+91 98452 50020",
            "floral designers bouquet stylist talent",
        ),
        (
            p_floral,
            "Climate-Controlled Same-Day Flower Courier",
            "BloomVault Botanicals",
            "Transportation & Delivery",
            "Dedicated chilled van fleet with GPS tracking for fragile bouquets and wedding floral installations.",
            920.0,
            "per month",
            "Bengaluru",
            12.9716,
            77.5946,
            4.6,
            13,
            "Available",
            "floral.studio@buildbridge.io",
            "+91 98452 50020",
            "delivery courier bouquet logistics transportation",
        ),
        # Café Setup Resources
        (
            p_cafe,
            "La Marzocco Style 2-Group Espresso & Grinder Pro",
            "BrewTech Commercial",
            "Machinery & Equipment",
            "Dual-boiler commercial espresso machine paired with Mythos-grade stepless burr grinder and water filtration.",
            6950.0,
            "per setup",
            "Mumbai",
            19.0760,
            72.8777,
            4.9,
            31,
            "Available",
            "cafe.equip@buildbridge.io",
            "+91 98202 60030",
            "coffee machines espresso grinder cafe",
        ),
        (
            p_cafe,
            "Compact Commercial Café Kitchen Pack",
            "BrewTech Commercial",
            "Machinery & Equipment",
            "Includes undercounter chiller, convection pastry oven, commercial blender, ice maker, and stainless prep table.",
            4450.0,
            "per pack",
            "Mumbai",
            19.0596,
            72.8295,
            4.7,
            14,
            "Available",
            "cafe.equip@buildbridge.io",
            "+91 98202 60030",
            "kitchen equipment oven chiller cafe",
        ),
        (
            p_cafe,
            "Nordic Oak Café Seating & Bar Counter Set",
            "BrewTech Commercial",
            "Furniture & Fixtures",
            "10 solid oak bistro tables, 24 ergonomic chairs, 6 bar stools, and modular espresso service counter.",
            5100.0,
            "per set",
            "Bengaluru",
            12.9716,
            77.5946,
            4.8,
            17,
            "Available",
            "cafe.equip@buildbridge.io",
            "+91 98202 60030",
            "furniture tables chairs cafe counter",
        ),
        (
            p_cafe,
            "Specialty Single-Origin Beans & Barista Pantry",
            "BrewTech Commercial",
            "Raw Materials & Supplies",
            "200kg freshly roasted Arabica blends, oat/almond milk cases, artisanal syrups, and matcha supplies.",
            2150.0,
            "per bundle",
            "Nationwide",
            19.0760,
            72.8777,
            4.8,
            21,
            "Available",
            "cafe.equip@buildbridge.io",
            "+91 98202 60030",
            "raw materials coffee beans syrups cafe",
        ),
        (
            p_cafe,
            "Hospitality Space & Café Interior Design Studio",
            "BrewTech Commercial",
            "Design & Interiors",
            "Turnkey 3D concept, lighting plan, acoustic paneling, menu board signage, and contractor supervision.",
            3900.0,
            "per project",
            "Mumbai",
            19.0760,
            72.8777,
            4.7,
            12,
            "Limited",
            "cafe.equip@buildbridge.io",
            "+91 98202 60030",
            "interior designers cafe design signage",
        ),
        (
            p_cafe,
            "SCA-Certified Barista & Café Launch Crew (3 Staff)",
            "BrewTech Commercial",
            "Talent & Staffing",
            "Head barista, pastry prep cook, and front-of-house hospitality lead for your opening 60 days.",
            3400.0,
            "per team",
            "Bengaluru",
            12.9716,
            77.5946,
            4.6,
            9,
            "Available",
            "cafe.equip@buildbridge.io",
            "+91 98202 60030",
            "staff barista cafe crew talent",
        ),
        # Events: Housewarming, Birthday, Wedding
        (
            p_events,
            "Emerald Courtyard & Rooftop Party Venue",
            "GrandVista Celebrations",
            "Venues & Spaces",
            "Lush open-air rooftop lounge and glass pavilion accommodating 40-180 guests with AV and valet parking.",
            1400.0,
            "per event",
            "Bengaluru",
            12.9698,
            77.7499,
            4.8,
            24,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "venue birthday rooftop party space",
        ),
        (
            p_events,
            "GrandVista Heritage Banquet Hall & Lawn",
            "GrandVista Celebrations",
            "Venues & Spaces",
            "Pillarless 600-guest luxury ballroom paired with manicured garden lawn for grand weddings & receptions.",
            10200.0,
            "per day",
            "Bengaluru",
            13.0068,
            77.5813,
            4.9,
            34,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "venue wedding banquet hall lawn",
        ),
        (
            p_events,
            "Marigold & Fairy-Light Home Ceremony Decor",
            "GrandVista Celebrations",
            "Decor & Styling",
            "Warm traditional entryway torans, brass urli floral bowls, warm Edison string lights, and balloon backdrops.",
            850.0,
            "per setup",
            "Bengaluru",
            12.9304,
            77.6784,
            4.8,
            19,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "decorations housewarming balloons floral decor",
        ),
        (
            p_events,
            "Bespoke Balloon Arch & Birthday Theme Styling",
            "GrandVista Celebrations",
            "Decor & Styling",
            "Custom organic balloon garland, neon birthday signage, shimmer wall backdrop, and themed table styling.",
            420.0,
            "per event",
            "Bengaluru",
            12.9716,
            77.5946,
            4.7,
            15,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "balloons birthday decorations backdrop",
        ),
        (
            p_events,
            "Royal Floral Mandap & Wedding Stage Design",
            "GrandVista Celebrations",
            "Decor & Styling",
            "Architectural stage drapery, suspended crystal chandeliers, LED uplighting, and fresh floral stage arch.",
            3250.0,
            "per event",
            "Bengaluru",
            12.9716,
            77.5946,
            4.9,
            23,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "stage decoration wedding floral lighting",
        ),
        (
            p_events,
            "Sparkle Home Deep Clean & Event Turnaround",
            "GrandVista Celebrations",
            "Cleaning & Maintenance",
            "4-person eco-certified cleaning team for pre-housewarming sanitization and post-event spotless cleanup.",
            390.0,
            "per service",
            "Bengaluru",
            12.9500,
            77.6000,
            4.6,
            11,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "cleaning housewarming maintenance",
        ),
        (
            p_events,
            "Event Lounge Furniture & Dining Rental Pack",
            "GrandVista Celebrations",
            "Furniture & Fixtures",
            "Velvet sofas, cocktail tables, 50 cushioned banquet chairs, and crisp linen table settings delivered & set up.",
            590.0,
            "per event",
            "Bengaluru",
            12.9716,
            77.5946,
            4.7,
            12,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "furniture housewarming event seating",
        ),
        (
            p_cater,
            "Saffron & Sage Artisan Celebration Catering",
            "Saffron & Sage Hospitality",
            "Catering & Bakery",
            "Curated multi-course buffet with live chaat & pasta counters, uniformed servers, and fine chafing ware (60-80 pax).",
            1450.0,
            "per event",
            "Bengaluru",
            12.9760,
            77.5993,
            4.9,
            29,
            "Available",
            "gourmet.cater@buildbridge.io",
            "+91 98101 80050",
            "catering housewarming birthday food buffet",
        ),
        (
            p_cater,
            "Grand Wedding Feast & Live Culinary Stations (250 pax)",
            "Saffron & Sage Hospitality",
            "Catering & Bakery",
            "Luxury 5-cuisine wedding banquet with artisanal dessert bar, mocktail mixologists, and full hospitality service.",
            8900.0,
            "per event",
            "Delhi",
            28.6139,
            77.2090,
            4.8,
            21,
            "Available",
            "gourmet.cater@buildbridge.io",
            "+91 98101 80050",
            "catering wedding banquet gourmet",
        ),
        (
            p_cater,
            "Patisserie Tiered Custom Cake & Dessert Table",
            "Saffron & Sage Hospitality",
            "Catering & Bakery",
            "3-tier custom fondant or buttercream celebration cake with 36 matching cupcakes and macarons.",
            320.0,
            "per order",
            "Bengaluru",
            12.9716,
            77.5946,
            4.9,
            32,
            "Available",
            "gourmet.cater@buildbridge.io",
            "+91 98101 80050",
            "cake birthday bakery dessert",
        ),
        (
            p_media,
            "Candid Event Photography & Instant Photobooth",
            "Lumiere Media & Talent",
            "Photography & Media",
            "6-hour coverage with 2 photographers, edited online gallery within 48h, and unlimited instant prints.",
            680.0,
            "per event",
            "Bengaluru",
            12.9716,
            77.5946,
            4.8,
            26,
            "Available",
            "lens.media@buildbridge.io",
            "+91 98454 90060",
            "photography birthday housewarming photobooth",
        ),
        (
            p_media,
            "Wedding Cinema Film, Drone & Candid Studio",
            "Lumiere Media & Talent",
            "Photography & Media",
            "Full 2-day wedding team: 2 candid photographers, 2 cinematographers, 4K drone, and heirloom album.",
            3950.0,
            "per wedding",
            "Bengaluru",
            12.9716,
            77.5946,
            4.9,
            20,
            "Available",
            "lens.media@buildbridge.io",
            "+91 98454 90060",
            "photography wedding cinema drone",
        ),
        (
            p_media,
            "Pulse DJ, Sound Rig & Interactive Party Host",
            "Lumiere Media & Talent",
            "Entertainment & Music",
            "Pro sound system, intelligent party lighting, live DJ + interactive emcee for birthdays and receptions.",
            750.0,
            "per event",
            "Bengaluru",
            12.9716,
            77.5946,
            4.7,
            16,
            "Available",
            "lens.media@buildbridge.io",
            "+91 98454 90060",
            "entertainment dj music birthday",
        ),
        (
            p_media,
            "Aura Bridal Airbrush Makeup & Hair Atelier",
            "Lumiere Media & Talent",
            "Beauty & Styling",
            "Senior bridal makeup artist and hair stylist using luxury HD/airbrush cosmetics plus saree/lehenga draping.",
            2050.0,
            "per bridal package",
            "Mumbai",
            19.0760,
            72.8777,
            4.9,
            18,
            "Available",
            "lens.media@buildbridge.io",
            "+91 98454 90060",
            "makeup artists bridal beauty wedding",
        ),
        (
            p_events,
            "Chauffeur Luxury Bridal Sedan & Guest Coaches",
            "GrandVista Celebrations",
            "Transportation & Delivery",
            "Decorated luxury sedan for bridal arrival plus two 35-seater AC coaches for seamless guest shuttles.",
            1650.0,
            "per event",
            "Bengaluru",
            12.9716,
            77.5946,
            4.7,
            10,
            "Available",
            "events.celebrate@buildbridge.io",
            "+91 98453 70040",
            "transportation wedding shuttle car",
        ),
    ]

    resource_ids = []
    for row in resources_data:
        cur = db.execute(
            """
            INSERT INTO resources (
                provider_id, title, provider_name, resource_category, description,
                price, price_unit, location, latitude, longitude, rating, review_count,
                availability, contact_email, contact_phone, tags
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            row,
        )
        resource_ids.append(cur.lastrowid)

    # 3. Seed 2 Rich Sample Projects for Alex Rivera so dashboards & charts shine immediately
    alex_id = user_ids["alex@buildbridge.io"]
    maya_id = user_ids["maya@buildbridge.io"]

    cur_p1 = db.execute(
        """
        INSERT INTO projects (user_id, name, category, template_key, description, estimated_budget, location, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            alex_id,
            "Terra & Glaze Ceramics Studio",
            "Business & Entrepreneurship",
            "ceramics",
            "Boutique pottery workshop and handmade tableware studio launching in Indiranagar, Bengaluru.",
            12000.0,
            "Bengaluru",
            "In Progress",
        ),
    )
    p1_id = cur_p1.lastrowid

    p1_req_ids = []
    for idx, item in enumerate(get_kit_items_for_template("ceramics")):
        status = "Sourced" if idx in (0, 2) else ("Completed" if idx == 1 else "Pending")
        cur_r = db.execute(
            """
            INSERT INTO project_requirements (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                p1_id,
                item["item_name"],
                item["resource_category"],
                item["quantity"],
                item["estimated_cost"],
                item["priority"],
                status,
                item["notes"],
            ),
        )
        p1_req_ids.append(cur_r.lastrowid)

    cur_p2 = db.execute(
        """
        INSERT INTO projects (user_id, name, category, template_key, description, estimated_budget, location, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            alex_id,
            "Aarav's 30th Rooftop Celebration",
            "Events & Celebrations",
            "birthday",
            "Evening rooftop birthday bash for 70 guests with live DJ, custom cake, and instant photobooth.",
            5200.0,
            "Bengaluru",
            "Planning",
        ),
    )
    p2_id = cur_p2.lastrowid
    for item in get_kit_items_for_template("birthday"):
        db.execute(
            """
            INSERT INTO project_requirements (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                p2_id,
                item["item_name"],
                item["resource_category"],
                item["quantity"],
                item["estimated_cost"],
                item["priority"],
                "Pending",
                item["notes"],
            ),
        )

    # Seed a project for Maya too (gives Admin Dashboard multi-user data)
    cur_p3 = db.execute(
        """
        INSERT INTO projects (user_id, name, category, template_key, description, estimated_budget, location, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            maya_id,
            "Roast & Ritual Specialty Café",
            "Business & Entrepreneurship",
            "cafe",
            "Neighborhood espresso bar and artisan pastry cafe in Bandra, Mumbai.",
            28000.0,
            "Mumbai",
            "In Progress",
        ),
    )
    p3_id = cur_p3.lastrowid
    for item in get_kit_items_for_template("cafe"):
        db.execute(
            """
            INSERT INTO project_requirements (project_id, item_name, resource_category, quantity, estimated_cost, priority, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                p3_id,
                item["item_name"],
                item["resource_category"],
                item["quantity"],
                item["estimated_cost"],
                item["priority"],
                "Pending",
                item["notes"],
            ),
        )

    # 4. Seed Sample Requests (Covering Pending, Accepted, Completed, Rejected)
    # resource_ids[0] = Kiln (3650), resource_ids[2] = Wheels (2350), resource_ids[3] = Clay (1250), resource_ids[6] = Packaging (920)
    req1 = db.execute(
        """
        INSERT INTO requests (project_id, user_id, resource_id, provider_id, requirement_id, message, quoted_price, requested_date, status, provider_response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            p1_id,
            alex_id,
            resource_ids[2],
            p_ceramics,
            p1_req_ids[1],
            "Need 2 electric pottery wheels delivered to Indiranagar studio next Tuesday.",
            2350.0,
            "2026-12-20",
            "Completed",
            "Delivered and calibrated on site! Enjoy throwing.",
        ),
    ).lastrowid

    req2 = db.execute(
        """
        INSERT INTO requests (project_id, user_id, resource_id, provider_id, requirement_id, message, quoted_price, requested_date, status, provider_response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            p1_id,
            alex_id,
            resource_ids[0],
            p_ceramics,
            p1_req_ids[2],
            "Requesting 180L Digital Studio Kiln with 3-phase wiring inspection.",
            3650.0,
            "2026-12-28",
            "Accepted",
            "Confirmed! Our technician will inspect studio power and deliver on Dec 28.",
        ),
    ).lastrowid

    db.execute(
        """
        INSERT INTO requests (project_id, user_id, resource_id, provider_id, requirement_id, message, quoted_price, requested_date, status, provider_response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            p1_id,
            alex_id,
            resource_ids[3],
            p_ceramics,
            p1_req_ids[0],
            "Looking for 500kg stoneware + porcelain batch plus glaze starter kit.",
            1250.0,
            "2027-01-05",
            "Pending",
            "",
        ),
    )

    db.execute(
        """
        INSERT INTO requests (project_id, user_id, resource_id, provider_id, requirement_id, message, quoted_price, requested_date, status, provider_response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            p2_id,
            alex_id,
            resource_ids[18],
            p_events,
            None,
            "Checking rooftop availability for Saturday evening, 70 guests.",
            1400.0,
            "2027-01-15",
            "Pending",
            "",
        ),
    )

    db.execute(
        """
        INSERT INTO requests (project_id, user_id, resource_id, provider_id, requirement_id, message, quoted_price, requested_date, status, provider_response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            p3_id,
            maya_id,
            resource_ids[12],
            p_cafe,
            None,
            "Requesting commercial 2-group espresso setup & installation in Bandra.",
            6950.0,
            "2027-01-10",
            "Accepted",
            "Slot reserved! Barista calibration included.",
        ),
    )

    # 5. Seed Sample Expenses for Project 1 (Terra & Glaze Ceramics Studio)
    expenses_data = [
        (p1_id, alex_id, req1, "Brushless Silent Pottery Wheels (2x)", "Machinery & Equipment", 2350.0, "2026-12-01", "Paid in full upon studio delivery"),
        (p1_id, alex_id, req2, "Digital Studio Kiln Deposit (50%)", "Machinery & Equipment", 1825.0, "2026-12-05", "50% advance deposit to lock delivery"),
        (p1_id, alex_id, None, "Studio Electrical & Ventilation Upgrade", "Machinery & Equipment", 950.0, "2026-12-06", "3-phase outlet and kiln exhaust hood"),
        (p1_id, alex_id, None, "Initial Clay Test Samples & Tools", "Raw Materials & Supplies", 480.0, "2026-12-08", "Ribs, trimming tools, and test stoneware"),
    ]
    for exp in expenses_data:
        db.execute(
            """
            INSERT INTO expenses (project_id, user_id, request_id, title, category, amount, expense_date, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            exp,
        )

    # 6. Seed Sample Reviews
    reviews_data = [
        (resource_ids[2], alex_id, req1, 5, "Whisper-quiet wheels and seamless delivery right to our studio floor. Highly recommend KilnCraft!"),
        (resource_ids[0], maya_id, None, 5, "Consistent cone 10 firings and super intuitive digital ramp controller."),
        (resource_ids[7], alex_id, None, 5, "Stems arrived fresh in insulated crates, lasted over two weeks."),
        (resource_ids[12], maya_id, None, 5, "BrewTech's installation crew dialed in our espresso shots perfectly on day one."),
        (resource_ids[25], alex_id, None, 5, "Guests raved about the live chaat station and attentive service."),
    ]
    for rev in reviews_data:
        db.execute(
            """
            INSERT INTO reviews (resource_id, user_id, request_id, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            rev,
        )

    db.commit()
