from django.urls import path

from payments import views

app_name = "payments"

urlpatterns = [
    path("pay/<str:ticket_code>/", views.PayView.as_view(), name="pay"),
    path("payments/done/", views.PaymentDoneView.as_view(), name="done"),
    path("payments/webhook/", views.StripeWebhookView.as_view(), name="webhook"),
    path("events/<uuid:event_id>/sales/", views.SalesView.as_view(), name="sales"),
]
