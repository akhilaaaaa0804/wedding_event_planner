from django.urls import path
from . import views

urlpatterns = [
    path("", views.home_view, name="home"),
    path("login/", views.login_view, name="login"),
    path("accounts/login/", views.login_view),
    path("logout/", views.logout_view, name="logout"),
    path("accounts/logout/", views.logout_view),
    path("signup/", views.signup_view, name="signup"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/", views.user_dashboard, name="user_dashboard"),

    # Three separate optional Event Management webpages with synchronous budget
    path("planner/", views.event_planner_view, name="event_planner"),
    path("planner/cabs/", views.cab_logistics_view, name="cab_logistics"),
    path("planner/bouquets/", views.bouquet_selection_view, name="bouquet_selection"),

    path("planner/cab/<int:pk>/delete/", views.delete_cab_request, name="delete_cab_request"),
    path("planner/bouquet/<int:pk>/delete/", views.delete_event_bouquet, name="delete_event_bouquet"),
    path("planner/plan/<int:pk>/delete/", views.delete_event_plan, name="delete_event_plan"),
    path("event-planner/reset/", views.reset_event_plan, name="reset_event_plan"),

    path("guests/", views.guest_list, name="guest_list"),
    path("api/guests/search/", views.guest_search_api, name="guest_search_api"),
    path("guests/add/", views.add_guest, name="add_guest"),
    path("guests/<int:pk>/edit/", views.update_guest, name="update_guest"),
    path("guests/<int:pk>/delete/", views.delete_guest, name="delete_guest"),
    path("budget/update/", views.update_budget, name="update_budget"),
    path("contact/", views.contact_view, name="contact"),
]