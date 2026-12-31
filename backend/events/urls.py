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
    path("events/<uuid:event_id>/guests/", views.GuestListView.as_view(), name="guests"),
    path("events/<uuid:event_id>/check-in/", views.CheckInView.as_view(), name="check-in"),
    # Guest
    path("e/<slug:slug>/", views.PublicEventView.as_view(), name="public"),
    path("e/<slug:slug>/join/", views.JoinView.as_view(), name="join"),
    path("tickets/<str:ticket_code>/", views.TicketView.as_view(), name="ticket"),
    path("tickets/<str:ticket_code>/cancel/", views.CancelTicketView.as_view(), name="cancel-ticket"),
]
