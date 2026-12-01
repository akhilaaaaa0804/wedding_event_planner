# Ever After & Co. — Wedding Event Management System

A full-stack Django web application designed for planning and managing weddings in Bengaluru. Couples and event coordinators can manage guest lists, track RSVP statuses and seating tables, configure event decor and stylist packages, assign guest cab transfers across Bengaluru hubs, customize event bouquets, and monitor live wedding budgets in real time.

---

## Features

### 1. Authentication & Role-Based Portals
- **User Signup, Login & Logout:** Dedicated authentication flow with session flash alerts and password validation.
- **Role-Based Access Control:** Separate dashboards for standard wedding planning accounts and staff/superuser administrators (`admin_dashboard`).

### 2. Guest & RSVP Management
- **Full Guest CRUD:** Add, update, and remove wedding guests with per-user duplicate name protection.
- **Seating & Dietary Tracking:** Assign guests to tables (`1–10`), track RSVP statuses (`Confirmed`, `Pending`, `Declined`), and log dietary notes.
- **Live Filtering & JSON Search API:** Filter guests by name, RSVP status, or table number via standard views or the `/api/guests/` JSON endpoint.

### 3. Synchronized Budget Overview
- **Real-Time Expenditure Tracking:** Automatically recalculates `current_expenditures` and `remaining_balance` whenever decor plans, stylist packages, cab requests, or bouquets are added, updated, or deleted.
- **Dynamic Cost Breakdown:** Displays Total Budget, Current Expenditures, Remaining Balance, Event Cost, Cab Fares, and Bouquet Totals across all planning modules.

### 4. Event & Decor Planning (Optional Module 1)
- **Event Packages:** Plan celebrations including *Save the Date Shoot*, *Haldi Party*, *Mehendi & Sangeet*, *Wedding & Reception*, and *3-Day Event*.
- **Bengaluru Venue Zones & Styling:** Select preferred Bengaluru zones, decor themes, custom theme notes, and bridal/event stylist packages with automatic cost calculation.

### 5. Guest Cab & Transfer Logistics (Optional Module 2)
- **Bengaluru Hub Transfers:** Assign `Sedan`, `SUV`, or `Tempo Traveller` cabs across Bengaluru pickup and drop-off points (such as Indiranagar, Koramangala, Whitefield, and airport/station hubs) linked to specific guests and event legs.

### 6. Custom Bouquet Selection (Optional Module 3)
- **Per-Stem Bouquet Builder:** Select flowers (Dutch Roses, White Carnations, Baby's Breath, Orchid Sprays, Jasmine/Mallige Strings, Marigold Garlands, Eucalyptus Foliage), specify stem quantities, add style notes, and compute total bouquet costs per event.

---

## Tech Stack

- **Backend:** Python 3, Django
- **Database:** SQLite (`db.sqlite3`)
- **Frontend:** HTML5, CSS3, Django Templates (`django.contrib.humanize`), Vanilla JavaScript
- **Version Control:** Git & GitHub

---

## Project Structure

```text
djangosite/
├── djangosite/             # Core Django project settings, root URLs, WSGI/ASGI
├── pglab/                  # Main wedding planner app
│   ├── migrations/         # Database schema migrations
│   ├── templates/pglab/    # HTML templates (home, login, signup, guest, planner pages)
│   ├── admin.py            # Django admin model registrations
│   ├── models.py           # WeddingBudget, Guest, EventPlan, DecorationPackage, CabRequest, Flower, EventBouquet, BouquetItem
│   ├── urls.py             # App-level URL routes
│   └── views.py            # Views, budget sync logic, and JSON search API
├── static/pglab/           # Static assets, stylesheets, and flower/gallery images
├── manage.py               # Django management utility
├── .gitignore              # Git ignore rules
└── README.md               # Project documentation
