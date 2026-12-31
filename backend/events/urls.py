from django.urls import path
from events import services, views
app_name = "events"
urlpatterns = [
    # Organizer
    path("events/", views.EventListView.as_view(), name="list"),
    path("events/<uuid:event_id>/", views.EventDetailView.as_view(), name="detail"),
    path(
        "events/<uuid:event_id>/publish/",
        views.EventActionView.as_view(service=services.publish),
        name="publish",
    ),
    path(
        "events/<uuid:event_id>/cancel/",
        views.EventActionView.as_view(service=services.cancel_event),
        name="cancel",
    ),
    path("events/<uuid:event_id>/helpers/", views.HelperListView.as_view(), name="helpers"),
    path(
        "events/<uuid:event_id>/helpers/<uuid:helper_id>/",
        views.HelperDetailView.as_view(),
        name="helper",
    ),
    path(
        "events/<uuid:event_id>/guests/export/",
        views.GuestExportView.as_view(),
        name="guests-export",
    ),
    # Organizer and helpers
    path("events/helping/", views.HelpedEventsView.as_view(), name="helping"),
    path("events/<uuid:event_id>/guests/", views.GuestListView.as_view(), name="guests"),
    path("events/<uuid:event_id>/check-in/", views.CheckInView.as_view(), name="check-in"),
    # Guest
    path("e/<slug:slug>/", views.PublicEventView.as_view(), name="public"),
    path("e/<slug:slug>/join/", views.JoinView.as_view(), name="join"),
    path("e/<slug:slug>/waitlist/", views.WaitlistView.as_view(), name="waitlist"),
    path("tickets/<str:ticket_code>/", views.TicketView.as_view(), name="ticket"),
    path("tickets/<str:ticket_code>/cancel/", views.CancelTicketView.as_view(), name="cancel-ticket"),
]
