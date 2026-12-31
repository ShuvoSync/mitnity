from django.contrib import admin

from payments.models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Read-only: changing a row here would not move any money."""

    list_display = ("id", "registration", "amount", "currency", "status", "paid_at")
    list_filter = ("status", "currency")
    search_fields = ("id", "payment_intent", "registration__email")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
