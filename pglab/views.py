from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .models import (
    BouquetItem,
    CabRequest,
    DecorationPackage,
    EventBouquet,
    EventPlan,
    Flower,
    Guest,
    WeddingBudget,
)

DEFAULT_DECOR_BY_EVENT = {
    "Save the Date Shoot": ("Minimal / Prop", Decimal("25000.00")),
    "Haldi Party": ("Haldi Marigold", Decimal("45000.00")),
    "Mehendi & Sangeet": ("Sangeet & Sundowner", Decimal("75000.00")),
    "Wedding & Reception": ("Wedding Floral & Mandap", Decimal("150000.00")),
    "3-Day Event": ("3-Day Grand Decor", Decimal("295000.00")),
}

DECOR_COST_CHOICES = [
    ("25000.00", "Save the Date Shoot (₹25,000)"),
    ("45000.00", "Haldi Party (₹45,000)"),
    ("75000.00", "Mehendi & Sangeet (₹75,000)"),
    ("150000.00", "Wedding & Reception (₹1,50,000)"),
    ("295000.00", "3-Day Event (₹2,95,000)"),
]

STYLIST_PRICES = {
    "None": Decimal("0.00"),
    "Save the Date Shoot Look": Decimal("10000.00"),
    "Haldi Look": Decimal("20000.00"),
    "Mehendi & Sangeet Glam": Decimal("35000.00"),
    "Bridal & Reception Package": Decimal("50000.00"),
    "3-Day Full Stylist Suite": Decimal("150000.00"),
}

STYLIST_CHOICES = [
    ("None", "No Stylist Required"),
    ("Save the Date Shoot Look", "Save the Date Shoot Look (₹10,000)"),
    ("Haldi Look", "Haldi Look (₹20,000)"),
    ("Mehendi & Sangeet Glam", "Mehendi & Sangeet Glam (₹35,000)"),
    ("Bridal & Reception Package", "Bridal & Reception Package (₹50,000)"),
    ("3-Day Full Stylist Suite", "3-Day Full Stylist Suite (₹1,50,000)"),
]

CAB_BASE_FARES = {
    "Sedan": Decimal("1000.00"),
    "SUV": Decimal("2500.00"),
    "Tempo Traveller": Decimal("6000.00"),
}

FLOWER_THUMBNAILS = {
    "Dutch Roses (Blush Pink)": "pglab/dutch-roses.jpg",
    "White Carnations": "pglab/white-carnations.jpg",
    "Baby’s Breath (Gypsophila)": "pglab/babys-breath.jpg",
    "Baby's Breath (Gypsophila)": "pglab/babys-breath.jpg",
    "Orchid Sprays (White/Purple)": "pglab/orchid-sprays.jpg",
    "Jasmine / Mallige Strings": "pglab/jasmine-strings.jpg",
    "Marigold Garland / Blooms": "pglab/marigold-garland.jpg",
    "Eucalyptus Foliage": "pglab/eucalyptus-foliage.jpg",
}


def _parse_decimal(value, fallback=Decimal("0.00")):
    try:
        cleaned = str(value).replace(",", "").strip()
        parsed = Decimal(cleaned)
        return parsed if parsed >= Decimal("0.00") else fallback
    except (InvalidOperation, ValueError, TypeError):
        return fallback


def _get_user_plan_entries(user):
    """Return only explicitly saved (EventPlan, DecorationPackage) pairs without auto-creating paid defaults."""
    plans = list(EventPlan.objects.filter(user=user).order_by("-id"))
    entries = []
    for p in plans:
        decor = p.decorations.first()
        if decor:
            entries.append((p, decor))
    return entries


def _sync_expenditures(user):
    """Synchronously recalculate current_expenditures across all 3 optional Event Management pages."""
    budget, _ = WeddingBudget.objects.get_or_create(user=user)
    entries = _get_user_plan_entries(user)

    plans_and_decor_total = sum(
        (p.stylist_cost + d.decor_cost for p, d in entries), Decimal("0.00")
    )
    cab_total = sum(
        (c.estimated_fare for c in CabRequest.objects.filter(user=user)), Decimal("0.00")
    )
    bouquet_total = sum(
        (b.total_bouquet_cost for b in EventBouquet.objects.filter(event_plan__user=user)),
        Decimal("0.00"),
    )
    total = plans_and_decor_total + cab_total + bouquet_total
    if budget.current_expenditures != total:
        budget.current_expenditures = total
        budget.save(update_fields=["current_expenditures"])
    return budget


def _handle_budget_post(request, redirect_name):
    budget, _ = WeddingBudget.objects.get_or_create(user=request.user)
    new_total = _parse_decimal(request.POST.get("total_budget"), budget.total_budget)
    budget.total_budget = new_total
    budget.save(update_fields=["total_budget"])
    _sync_expenditures(request.user)
    messages.success(request, f"Total budget updated to ₹{budget.total_budget:,.2f}.")
    return redirect(redirect_name)


def _get_shared_planner_context(user, active_tab):
    """Build identical budget breakdown context so all 3 Event Management pages stay in sync."""
    budget = _sync_expenditures(user)
    event_entries = _get_user_plan_entries(user)
    cab_requests = CabRequest.objects.filter(user=user).select_related("guest").order_by("-id")
    event_bouquets = (
        EventBouquet.objects.filter(event_plan__user=user)
        .select_related("event_plan")
        .prefetch_related("items__flower")
        .order_by("-id")
    )

    total_decor_cost = sum((d.decor_cost for _, d in event_entries), Decimal("0.00"))
    total_stylist_cost = sum((p.stylist_cost for p, _ in event_entries), Decimal("0.00"))
    total_cab_fare = sum((c.estimated_fare for c in cab_requests), Decimal("0.00"))
    total_bouquet_cost = sum((b.total_bouquet_cost for b in event_bouquets), Decimal("0.00"))
    estimated_plan_total = total_decor_cost + total_stylist_cost + total_cab_fare + total_bouquet_cost
    projected_remaining = budget.total_budget - budget.current_expenditures

    return {
        "active_planner_tab": active_tab,
        "budget": budget,
        "event_entries": event_entries,
        "cab_requests": cab_requests,
        "event_bouquets": event_bouquets,
        "total_decor_cost": total_decor_cost,
        "total_stylist_cost": total_stylist_cost,
        "total_cab_fare": total_cab_fare,
        "total_bouquet_cost": total_bouquet_cost,
        "estimated_plan_total": estimated_plan_total,
        "projected_remaining": projected_remaining,
    }


def _filter_guests_queryset(user, q="", status_filter="", table_filter=""):
    qs = Guest.objects.filter(user=user)
    q = (q or "").strip()
    status_filter = (status_filter or "").strip()
    table_filter = (str(table_filter) if table_filter is not None else "").strip()

    if q:
        qs = qs.filter(name__icontains=q)
    if status_filter:
        qs = qs.filter(status=status_filter)
    if table_filter:
        try:
            qs = qs.filter(table_number=int(table_filter))
        except ValueError:
            pass
    return qs


def home_view(request):
    if not request.user.is_authenticated:
        return render(request, "pglab/home.html")

    services = [
        {"title": "Full Wedding Planning", "description": "End-to-end coordination from venue to vows."},
        {"title": "Decor & Styling", "description": "Bespoke floral, stage, and lighting concepts."},
        {"title": "Guest & RSVP Management", "description": "Seamless invitations, seating, and hospitality."},
    ]
    gallery_images = [
        {"url": "pglab/floral.jpg", "caption": "Floral & Mandap Styling"},
        {"url": "pglab/food.jpg", "caption": "Exquisite Buffet"},
        {"url": "pglab/wedding.jpg", "caption": "Elegant Decor"},
    ]
    return render(request, "pglab/index.html", {"services": services, "gallery_images": gallery_images})


def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_staff or request.user.is_superuser:
            return redirect("admin_dashboard")
        return redirect("user_dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.GET.get("next") or request.POST.get("next")
            if next_url:
                return redirect(next_url)
            if user.is_staff or user.is_superuser:
                return redirect("admin_dashboard")
            return redirect("user_dashboard")
        messages.error(request, "Invalid username or password.")

    return render(request, "pglab/login.html", {"next": request.GET.get("next", "")})


def logout_view(request):
    logout(request)
    messages.success(request, "You have been signed out.")
    return redirect("login")


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("user_dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not password:
            messages.error(request, "Username and password are required.")
        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, "That username is already taken.")
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            WeddingBudget.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("user_dashboard")

    return render(request, "pglab/signup.html")


@login_required
def admin_dashboard(request):
    if not (request.user.is_staff or request.user.is_superuser):
        return HttpResponseForbidden("You do not have permission to access the admin dashboard.")

    context = {
        "total_users": User.objects.count(),
        "total_guests": Guest.objects.count(),
        "total_plans": EventPlan.objects.count(),
        "total_cabs": CabRequest.objects.count(),
        "budgets": WeddingBudget.objects.select_related("user").all(),
    }
    return render(request, "pglab/admin_dashboard.html", context)


@login_required
def user_dashboard(request):
    WeddingBudget.objects.get_or_create(user=request.user)
    return redirect("home")


@login_required
def guest_list(request):
    q = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    table_filter = request.GET.get("table", "").strip()

    guests = _filter_guests_queryset(request.user, q=q, status_filter=status_filter, table_filter=table_filter)
    budget = _sync_expenditures(request.user)

    context = {
        "guests": guests,
        "q": q,
        "status_filter": status_filter,
        "table_filter": table_filter,
        "total_budget": budget.total_budget,
        "current_expenditures": budget.current_expenditures,
        "remaining_balance": budget.remaining_balance,
    }
    return render(request, "pglab/guest.html", context)


@login_required
def guest_search_api(request):
    q = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    table_filter = request.GET.get("table", "").strip()

    guests = _filter_guests_queryset(request.user, q=q, status_filter=status_filter, table_filter=table_filter)
    payload = [
        {
            "id": g.id,
            "name": g.name,
            "status": g.status,
            "table_number": g.table_number,
            "diet": g.diet,
        }
        for g in guests
    ]
    return JsonResponse({"guests": payload})


@login_required
def add_guest(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        status = request.POST.get("status", "Pending").strip()
        diet = request.POST.get("diet", "").strip()
        table_raw = request.POST.get("table_number", "").strip()

        try:
            table_number = int(table_raw)
        except ValueError:
            table_number = 0

        if not name:
            messages.error(request, "Guest name is required.")
        elif not (1 <= table_number <= 10):
            messages.error(request, "Table number must be between 1 and 10.")
        elif Guest.objects.filter(user=request.user, name__iexact=name).exists():
            messages.error(request, "A guest with this name already exists in your list.")
        else:
            try:
                Guest.objects.create(
                    user=request.user,
                    name=name,
                    status=status if status in dict(Guest.STATUS_CHOICES) else "Pending",
                    table_number=table_number,
                    diet=diet,
                )
                messages.success(request, f"Added guest '{name}'.")
                return redirect("guest_list")
            except IntegrityError:
                messages.error(request, "Could not add duplicate guest.")

    return render(
        request,
        "pglab/add_guest.html",
        {"status_choices": Guest.STATUS_CHOICES, "mode": "add"},
    )


@login_required
def update_guest(request, pk):
    guest = get_object_or_404(Guest, pk=pk, user=request.user)

    if request.method == "POST":
        name = request.POST.get("name", guest.name).strip()
        status = request.POST.get("status", guest.status).strip()
        diet = request.POST.get("diet", guest.diet).strip()
        table_raw = request.POST.get("table_number", str(guest.table_number)).strip()

        try:
            table_number = int(table_raw)
        except ValueError:
            table_number = 0

        if not name:
            messages.error(request, "Guest name is required.")
        elif not (1 <= table_number <= 10):
            messages.error(request, "Table number must be between 1 and 10.")
        elif Guest.objects.filter(user=request.user, name__iexact=name).exclude(pk=guest.pk).exists():
            messages.error(request, "Another guest with this name already exists.")
        else:
            guest.name = name
            guest.status = status if status in dict(Guest.STATUS_CHOICES) else guest.status
            guest.table_number = table_number
            guest.diet = diet
            guest.save()
            messages.success(request, f"Updated guest '{guest.name}'.")
            return redirect("guest_list")

    return render(
        request,
        "pglab/update_guest.html",
        {"guest": guest, "status_choices": Guest.STATUS_CHOICES, "mode": "edit"},
    )


@login_required
def delete_guest(request, pk):
    guest = get_object_or_404(Guest, pk=pk, user=request.user)
    if request.method == "POST":
        guest_name = guest.name
        guest.delete()
        messages.success(request, f"Removed guest '{guest_name}'.")
        return redirect("guest_list")
    return render(request, "pglab/delete_guest.html", {"guest": guest})


@login_required
def update_budget(request):
    if request.method == "POST":
        budget, _ = WeddingBudget.objects.get_or_create(user=request.user)
        budget.total_budget = _parse_decimal(request.POST.get("total_budget"), budget.total_budget)
        budget.save()
        _sync_expenditures(request.user)
        messages.success(request, "Wedding budget updated.")
    return redirect("guest_list")


def contact_view(request):
    if request.method == "POST":
        name = (request.POST.get("fullname") or request.POST.get("name", "")).strip()
        message_text = (request.POST.get("comments") or request.POST.get("message", "")).strip()
        if name or message_text:
            messages.success(request, "Thank you for reaching out to Ever After & Co.")
        else:
            messages.error(request, "Please fill in your name and message.")
        return redirect("contact")
    return render(request, "pglab/contact.html")


# ---------------------------------------------------------------------------
# PAGE 1 OF 3 (OPTIONAL): Event & Decor Planning
# ---------------------------------------------------------------------------
@login_required
def event_planner_view(request):
    latest_plan = EventPlan.objects.filter(user=request.user).order_by("-id").first()

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "save_budget":
            return _handle_budget_post(request, "event_planner")

        if action == "save_plan":
            event_type = request.POST.get(
                "event_type", latest_plan.event_type if latest_plan else "Wedding & Reception"
            )
            preferred_zone = request.POST.get(
                "preferred_zone",
                latest_plan.preferred_zone if latest_plan else "Koramangala ",
            )
            stylist_package = request.POST.get("stylist_package", "None")
            stylist_cost = STYLIST_PRICES.get(stylist_package, Decimal("0.00"))
            notes = request.POST.get("notes", "").strip()

            default_style, default_cost = DEFAULT_DECOR_BY_EVENT.get(
                event_type, ("Custom", Decimal("25000.00"))
            )
            style_name = request.POST.get("style_name", default_style)
            custom_theme = request.POST.get("custom_theme", "").strip()
            decor_cost_raw = request.POST.get("decor_cost", "").strip()
            decor_cost = (
                _parse_decimal(decor_cost_raw, default_cost)
                if decor_cost_raw
                else default_cost
            )

            existing_empty_plan = (
                EventPlan.objects.filter(user=request.user, event_type=event_type, decorations__isnull=True)
                .order_by("-id")
                .first()
            )
            if existing_empty_plan:
                existing_empty_plan.preferred_zone = preferred_zone
                existing_empty_plan.stylist_package = stylist_package
                existing_empty_plan.stylist_cost = stylist_cost
                existing_empty_plan.notes = notes
                existing_empty_plan.save()
                target_plan = existing_empty_plan
            else:
                target_plan = EventPlan.objects.create(
                    user=request.user,
                    event_type=event_type,
                    preferred_zone=preferred_zone,
                    stylist_package=stylist_package,
                    stylist_cost=stylist_cost,
                    notes=notes,
                )

            DecorationPackage.objects.create(
                user=request.user,
                event_plan=target_plan,
                style_name=style_name,
                custom_theme=custom_theme,
                decor_cost=decor_cost,
            )

            _sync_expenditures(request.user)
            messages.success(request, "Event & decor plan added.")
            return redirect("event_planner")

    context = _get_shared_planner_context(request.user, active_tab="decor")
    context.update(
        {
            "event_choices": EventPlan.EVENT_TYPE_CHOICES,
            "zone_choices": EventPlan.BENGALURU_ZONES,
            "stylist_choices": STYLIST_CHOICES,
            "decor_styles": DecorationPackage.STYLE_CHOICES,
            "decor_cost_choices": DECOR_COST_CHOICES,
        }
    )
    return render(request, "pglab/event_planner.html", context)


# ---------------------------------------------------------------------------
# PAGE 2 OF 3 (OPTIONAL): Guest Cab & Transfer Logistics
# ---------------------------------------------------------------------------
@login_required
def cab_logistics_view(request):
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "save_budget":
            return _handle_budget_post(request, "cab_logistics")

        if action == "add_cab":
            event_leg = request.POST.get("event_leg", "Wedding")
            pickup_point = request.POST.get("pickup_point", "Indiranagar")
            dropoff_point = request.POST.get("dropoff_point", "Indiranagar")
            cab_type = request.POST.get("cab_type", "Sedan")
            guest_id = request.POST.get("guest_id")
            fare_raw = request.POST.get("estimated_fare", "").strip()

            estimated_fare = (
                _parse_decimal(fare_raw, CAB_BASE_FARES.get(cab_type, Decimal("1000.00")))
                if fare_raw
                else CAB_BASE_FARES.get(cab_type, Decimal("1000.00"))
            )

            guest_obj = None
            if guest_id:
                guest_obj = Guest.objects.filter(pk=guest_id, user=request.user).first()

            CabRequest.objects.create(
                user=request.user,
                guest=guest_obj,
                event_leg=event_leg,
                pickup_point=pickup_point,
                dropoff_point=dropoff_point,
                cab_type=cab_type,
                estimated_fare=estimated_fare,
                status="Assigned",
            )
            _sync_expenditures(request.user)
            messages.success(request, f"Cab assigned ({pickup_point} -> {dropoff_point}).")
            return redirect("cab_logistics")

    context = _get_shared_planner_context(request.user, active_tab="cabs")
    context.update(
        {
            "guests": Guest.objects.filter(user=request.user),
            "leg_choices": CabRequest.EVENT_LEG_CHOICES,
            "cab_types": CabRequest.CAB_TYPE_CHOICES,
            "bengaluru_points": CabRequest.BENGALURU_POINTS,
        }
    )
    return render(request, "pglab/cab_logistics.html", context)


# ---------------------------------------------------------------------------
# PAGE 3 OF 3 (OPTIONAL): Custom Bouquet Selection
# ---------------------------------------------------------------------------
@login_required
def bouquet_selection_view(request):
    available_flowers_qs = Flower.objects.filter(is_available=True)
    available_flowers = []
    for flower in available_flowers_qs:
        rel_path = FLOWER_THUMBNAILS.get(flower.name, "pglab/floral.jpg")
        flower.thumbnail_url = f"/static/{rel_path}"
        available_flowers.append(flower)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "save_budget":
            return _handle_budget_post(request, "bouquet_selection")

        if action == "save_bouquet":
            selected_event_type = request.POST.get("event_type", "").strip()
            if not selected_event_type:
                messages.error(request, "Please select an event first.")
                return redirect("bouquet_selection")

            target_plan = (
                EventPlan.objects.filter(user=request.user, event_type=selected_event_type)
                .order_by("-id")
                .first()
            )
            if not target_plan:
                target_plan = EventPlan.objects.create(
                    user=request.user,
                    event_type=selected_event_type,
                    stylist_package="None",
                    stylist_cost=Decimal("0.00"),
                )

            bouquet_required = request.POST.get("bouquet_required", "No").strip()
            bouquet_required = "Yes" if bouquet_required == "Yes" else "No"
            style_notes = request.POST.get("style_notes", "").strip()

            bouquet, _ = EventBouquet.objects.get_or_create(event_plan=target_plan)
            bouquet.bouquet_required = bouquet_required
            bouquet.style_notes = style_notes if bouquet_required == "Yes" else ""
            bouquet.items.all().delete()

            calculated_total = Decimal("0.00")
            has_positive_qty = False
            for flower in available_flowers:
                qty_raw = (request.POST.get(f"flower_qty_{flower.id}") or "0").strip()
                try:
                    qty = int(qty_raw)
                except ValueError:
                    qty = 0
                if qty > 0:
                    has_positive_qty = True
                    if bouquet_required == "Yes":
                        BouquetItem.objects.create(
                            bouquet=bouquet,
                            flower=flower,
                            quantity=qty,
                        )
                        calculated_total += Decimal(qty) * flower.price_per_unit

            # If quantities were entered, treat bouquet as Yes so selected flowers are saved and priced
            if has_positive_qty and bouquet_required != "Yes":
                bouquet_required = "Yes"
                bouquet.bouquet_required = "Yes"
                bouquet.style_notes = style_notes
                calculated_total = Decimal("0.00")
                for flower in available_flowers:
                    qty_raw = (request.POST.get(f"flower_qty_{flower.id}") or "0").strip()
                    try:
                        qty = int(qty_raw)
                    except ValueError:
                        qty = 0
                    if qty > 0:
                        BouquetItem.objects.create(
                            bouquet=bouquet,
                            flower=flower,
                            quantity=qty,
                        )
                        calculated_total += Decimal(qty) * flower.price_per_unit

            bouquet.total_bouquet_cost = calculated_total
            bouquet.save(update_fields=["bouquet_required", "style_notes", "total_bouquet_cost"])
            _sync_expenditures(request.user)
            messages.success(
                request,
                f"Bouquet saved for {target_plan.get_event_type_display()} (₹{bouquet.total_bouquet_cost:,.2f}).",
            )
            return redirect("bouquet_selection")

    context = _get_shared_planner_context(request.user, active_tab="bouquet")
    context.update(
        {
            "available_flowers": available_flowers,
            "event_choices": EventPlan.EVENT_TYPE_CHOICES,
        }
    )
    return render(request, "pglab/bouquet_selection.html", context)


@login_required
def delete_event_plan(request, pk):
    plan = get_object_or_404(EventPlan, pk=pk, user=request.user)
    if hasattr(plan, "bouquet"):
        plan.decorations.all().delete()
        plan.stylist_package = "None"
        plan.stylist_cost = Decimal("0.00")
        plan.save(update_fields=["stylist_package", "stylist_cost"])
    else:
        plan.delete()
    _sync_expenditures(request.user)
    messages.success(request, "Event & decor plan removed.")
    return redirect("event_planner")


@login_required
def reset_event_plan(request):
    EventPlan.objects.filter(user=request.user).delete()
    _sync_expenditures(request.user)
    messages.success(request, "Event & decor selection removed.")
    return redirect("event_planner")


@login_required
def delete_cab_request(request, pk):
    cab = get_object_or_404(CabRequest, pk=pk, user=request.user)
    cab.delete()
    _sync_expenditures(request.user)
    messages.success(request, "Cab request removed.")
    return redirect("cab_logistics")


@login_required
def delete_event_bouquet(request, pk):
    bouquet = get_object_or_404(EventBouquet, pk=pk, event_plan__user=request.user)
    plan = bouquet.event_plan
    bouquet.delete()
    if not plan.decorations.exists() and plan.stylist_cost == Decimal("0.00"):
        plan.delete()
    _sync_expenditures(request.user)
    messages.success(request, "Bouquet selection removed.")
    return redirect("bouquet_selection")