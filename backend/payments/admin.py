from django.contrib import admin

from payments.models import Payment, Refund


class ReadOnlyAdmin(admin.ModelAdmin):
    """Changing a row here would not move any money."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(ReadOnlyAdmin):
    list_display = ("id", "order", "amount", "currency", "status", "paid_at")
    list_filter = ("status", "currency")
    search_fields = ("id", "payment_intent", "order__email")


@admin.register(Refund)
class RefundAdmin(ReadOnlyAdmin):
    list_display = ("id", "payment", "amount", "status", "created_at", "done_at")
    list_filter = ("status",)
    search_fields = ("id", "payment__payment_intent", "payment__order__email")
