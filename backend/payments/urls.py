from django.urls import path

from payments import views

app_name = "payments"

urlpatterns = [
    path("payments/webhook/", views.StripeWebhookView.as_view(), name="webhook"),
    path("events/<uuid:event_id>/sales/", views.SalesView.as_view(), name="sales"),
]
