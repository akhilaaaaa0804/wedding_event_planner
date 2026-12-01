from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Sum, UniqueConstraint
from django.db.models.functions import Lower


class WeddingBudget(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wedding_budget",
    )
    total_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    current_expenditures = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    @property
    def remaining_balance(self):
        return self.total_budget - self.current_expenditures

    def __str__(self):
        owner = self.user.username if self.user_id else "Unassigned"
        return f"{owner} Budget ({self.remaining_balance})"


class Guest(models.Model):
    STATUS_CHOICES = [
        ("Confirmed", "Confirmed"),
        ("Pending", "Pending"),
        ("Declined", "Declined"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="guests",
    )
    name = models.CharField(max_length=120)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    table_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    diet = models.CharField(max_length=80, blank=True, default="")

    class Meta:
        ordering = ["table_number", "name"]
        constraints = [
            UniqueConstraint(
                Lower("name"),
                "user",
                name="unique_guest_name_per_user_ci",
            )
        ]

    def clean(self):
        if self.table_number is not None and not (1 <= self.table_number <= 10):
            raise ValidationError({"table_number": "Table number must be between 1 and 10."})

    def __str__(self):
        return f"{self.name} (Table {self.table_number})"


class EventPlan(models.Model):
    EVENT_TYPE_CHOICES = [
        ("Save the Date Shoot", "Save the Date Shoot"),
        ("Haldi Party", "Haldi Party"),
        ("Mehendi & Sangeet", "Mehendi & Sangeet / Sundowner"),
        ("Wedding & Reception", "Wedding & Reception"),
        ("3-Day Event", "3-Day Event (Haldi, Wedding & Reception)"),
    ]

    STYLIST_CHOICES = [
        ("None", "No Stylist Required"),
        ("Save the Date Shoot Look", "Save the Date Shoot Look (₹10,000)"),
        ("Haldi Look", "Haldi Look (₹20,000)"),
        ("Mehendi & Sangeet Glam", "Mehendi & Sangeet Glam (₹35,000)"),
        ("Bridal & Reception Package", "Bridal & Reception Package (₹50,000)"),
        ("3-Day Full Stylist Suite", "3-Day Full Stylist Suite (₹1,50,000)"),
    ]

    BENGALURU_ZONES = [
        ("Koramangala ", "Koramangala"),
        ("Indiranagar", "Indiranagar"),
        ("Jayanagar", "Jayanagar"),
        ("MG Road ", "MG Road "),
        ("Whitefield", "Whitefield"),
        ("Malleswaram", "Malleswaram"),
        ("Hebbal", "Hebbal"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="event_plans",
    )
    event_type = models.CharField(
        max_length=40,
        choices=EVENT_TYPE_CHOICES,
        default="Wedding & Reception",
    )
    preferred_zone = models.CharField(
        max_length=50,
        choices=BENGALURU_ZONES,
        default="Koramangala ",
    )
    stylist_package = models.CharField(
        max_length=40,
        choices=STYLIST_CHOICES,
        default="None",
    )
    stylist_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    notes = models.CharField(max_length=255, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.event_type}"


class DecorationPackage(models.Model):
    STYLE_CHOICES = [
        ("Save the Date decor", "Save the Date decor"),
        ("Haldi Marigold", "Haldi Marigold & Drapes"),
        ("Sangeet / Mehendi", "Sangeet / Mehendi"),
        ("Wedding Floral & Mandap", "Wedding Floral & Mandap"),
        ("3-Day Grand Decor", "3-Day Grand Multi-Event Decor"),
        ("Custom", "Custom Decor"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="decoration_packages",
    )
    event_plan = models.ForeignKey(
        EventPlan,
        on_delete=models.CASCADE,
        related_name="decorations",
        null=True,
        blank=True,
    )
    style_name = models.CharField(max_length=40, choices=STYLE_CHOICES, default="Custom")
    custom_theme = models.CharField(max_length=120, blank=True, default="")
    decor_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    def __str__(self):
        return f"{self.style_name} - ₹{self.decor_cost}"


class CabRequest(models.Model):
    EVENT_LEG_CHOICES = [
        ("Save the Date Shoot", "Save the Date Shoot"),
        ("Haldi", "Haldi"),
        ("Mehendi / Sangeet", "Mehendi / Sangeet"),
        ("Wedding", "Wedding"),
        ("Reception", "Reception"),
    ]

    CAB_TYPE_CHOICES = [
        ("Sedan", "Sedan"),
        ("SUV", "SUV "),
        ("Tempo Traveller", "Tempo Traveller"),
    ]

    STATUS_CHOICES = [
        ("Requested", "Requested"),
        ("Assigned", "Assigned"),
        ("Completed", "Completed"),
    ]

    BENGALURU_POINTS = [
        (" Koramangala", " Koramangala"),
        ("Indiranagar", "Indiranagar"),
        ("Jayanagar ", "Jayanagar "),
        ("MG Road ", "MG Road "),
        ("Lalbagh ", "Lalbagh "),
        ("Whitefield", "Whitefield"),
        ("Malleswaram", "Malleswaram"),
        ("Hebbal", "Hebbal"),
        (
            "Kempegowda International Airport Bengaluru",
            "Kempegowda International Airport Bengaluru",
        ),
        (
            "KSR Bengaluru City Railway Station (SBC)",
            "KSR Bengaluru City Railway Station (SBC)",
        ),
        (
            "Nadaprabhu Kempegowda Station (Majestic Metro)",
            "Nadaprabhu Kempegowda Station (Majestic Metro)",
        ),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cab_requests",
    )
    guest = models.ForeignKey(
        Guest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cab_requests",
    )
    event_leg = models.CharField(max_length=30, choices=EVENT_LEG_CHOICES, default="Wedding")
    pickup_point = models.CharField(max_length=60, choices=BENGALURU_POINTS)
    dropoff_point = models.CharField(max_length=60, choices=BENGALURU_POINTS)
    cab_type = models.CharField(max_length=25, choices=CAB_TYPE_CHOICES, default="Sedan")
    estimated_fare = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("500.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Assigned")

    def __str__(self):
        return f"{self.event_leg}: {self.pickup_point} -> {self.dropoff_point}"


class Flower(models.Model):
    name = models.CharField(max_length=100, unique=True)
    unit_label = models.CharField(max_length=30, default="stem")
    price_per_unit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} (₹{self.price_per_unit}/{self.unit_label})"


class EventBouquet(models.Model):
    BOUQUET_REQUIRED_CHOICES = [
        ("No", "No"),
        ("Yes", "Yes"),
    ]

    event_plan = models.OneToOneField(
        EventPlan,
        on_delete=models.CASCADE,
        related_name="bouquet",
    )
    bouquet_required = models.CharField(
        max_length=3,
        choices=BOUQUET_REQUIRED_CHOICES,
        default="No",
    )
    style_notes = models.TextField(blank=True, default="")
    total_bouquet_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    def recalculate_price(self):
        if self.bouquet_required != "Yes":
            total = Decimal("0.00")
        else:
            total = (
                self.items.aggregate(
                    total=Sum(F("quantity") * F("flower__price_per_unit"))
                )["total"]
                or Decimal("0.00")
            )
        self.total_bouquet_cost = total
        self.save(update_fields=["total_bouquet_cost"])
        return total

    def __str__(self):
        return f"{self.event_plan.event_type} Bouquet ({self.bouquet_required} - ₹{self.total_bouquet_cost})"


class BouquetItem(models.Model):
    bouquet = models.ForeignKey(
        EventBouquet,
        on_delete=models.CASCADE,
        related_name="items",
    )
    flower = models.ForeignKey(
        Flower,
        on_delete=models.PROTECT,
        related_name="bouquet_items",
    )
    quantity = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=["bouquet", "flower"],
                name="unique_flower_per_bouquet",
            )
        ]

    @property
    def line_total(self):
        return Decimal(self.quantity) * self.flower.price_per_unit

    def __str__(self):
        return f"{self.quantity} x {self.flower.name}"