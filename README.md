# BuildBridge – Complete Project Resource Finder

**Tagline:** *One Project. All Resources. One Platform.*

BuildBridge is a full-stack SaaS web platform built with Python Flask and SQLite that helps founders, event planners, and creators plan projects, auto-generate Smart Project Kits, discover and compare vetted resource providers using a Python Smart Matching algorithm, manage quote requests, and track project budgets with interactive Chart.js analytics.

---

## Features & Pages

- **Landing Page (`/`)**: Hero showcase, Business & Entrepreneurship + Events & Celebrations templates, How It Works, and featured providers.
- **Authentication (`/register`, `/login`)**: Secure Werkzeug password hashing, role selection (Project Creator or Resource Provider), and one-click demo account fill.
- **User Dashboard (`/dashboard`)**: Active projects overview, Smart Kit & Budget progress bars, and recent provider requests.
- **Create Project (`/projects/new`)**: Choose from 6 predefined templates (*Ceramics Business, Bouquet Business, Café Setup, Housewarming Ceremony, Birthday Party, Wedding*) or *Custom Project*, customize starter kit items, and set budget & location.
- **Project Details (`/projects/<id>`)**: Project lifecycle tracking, kit overview, Smart Matched provider recommendations, and budget snapshot.
- **Smart Project Kit (`/projects/<id>/kit`)**: Auto-generated resource checklist with full Add, Edit, Status Toggle, Remove, Restore Defaults, and direct *"Find Providers"* links.
- **Resource Marketplace (`/marketplace`)**: Search, category/location/availability/max-price filters, sorting, OpenStreetMap (Leaflet) interactive provider map, and project-aware Smart Matching scores.
- **Resource Comparison (`/compare`)**: Side-by-side comparison of up to 4 providers highlighting lowest price, best Smart Match score, and highest rating.
- **Request Management (`/requests`)**: Track `Pending`, `Accepted`, `Rejected`, and `Completed` requests, withdraw pending requests, mark accepted jobs completed, log payments to Budget Tracker, and submit reviews.
- **Budget Tracker (`/projects/<id>/budget`)**: KPI summary, utilization bar, Chart.js visualizations, overspending warnings, manual expense ledger, and 1-click expense logging from accepted quotes.
- **Provider Dashboard (`/provider/dashboard`)**: Publish, edit, and delete resource listings; accept, reject, or mark incoming client requests as completed.
- **Admin Dashboard (`/admin/dashboard`)**: Role-protected console with Chart.js platform analytics and management tabs for Users, Providers, Resource Listings, Projects, and Requests.

---

## Windows VS Code Setup Instructions

1. **Open the Project in VS Code**
   - Launch Visual Studio Code and open the folder:
     `c:\Users\sunke\OneDrive\Desktop\BuildBridge`

2. **Open the Integrated Terminal (`Ctrl + ~`)**
   Ensure you are in the project root directory.

3. **Create & Activate a Virtual Environment (if not already present)**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once, or run `.\.venv\Scripts\python.exe` directly.)*

4. **Install Dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

5. **Run the Application**
   ```powershell
   python app.py
   ```
   - The SQLite database (`buildbridge.db`) is initialized and seeded automatically on first launch.
   - Open your browser and navigate to: **http://127.0.0.1:5000**

6. **Run Automated Tests**
   ```powershell
   pytest -v
   ```

---

## Demo Login Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| **Project Creator (User)** | `alex@buildbridge.io` | `Demo@123` |
| **Resource Provider** | `ceramics.pro@buildbridge.io` | `Provider@123` |
| **Administrator** | `admin@buildbridge.io` | `Admin@123` |

*(You can also click the instant fill buttons on `/login` during your presentation.)*

---

## Project Structure

```text
BuildBridge/
├── app.py                  # Flask application factory & startup
├── config.py               # App configuration & SQLite path
├── requirements.txt        # Python dependencies
├── database/
│   ├── db.py               # SQLite schema & connection helpers
│   └── seed.py             # Automatic sample data seeding
├── services/
│   ├── auth.py             # Session helpers & RBAC decorators
│   ├── matching.py         # Smart Matching scoring & Budget analytics
│   └── templates_data.py   # 6 Project Templates + Custom + Kit blueprints
├── routes/
│   ├── main.py             # Landing page & template API
│   ├── auth.py             # Register, login, logout
│   ├── projects.py         # Dashboard, projects, Smart Kit, Budget Tracker
│   ├── marketplace.py      # Marketplace, resource details, reviews, compare
│   ├── requests.py         # Client request lifecycle
│   ├── provider.py         # Provider dashboard & listing CRUD
│   └── admin.py            # Admin console & moderation
├── static/
│   ├── css/style.css       # BuildBridge SaaS design system
│   └── js/app.js           # Client-side interactivity helpers
├── templates/              # Jinja2 HTML5/Bootstrap 5 templates
└── tests/
    └── test_app.py         # End-to-end pytest suite
```
