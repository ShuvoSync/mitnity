from django.contrib import admin
from events.models import (
    Event,
    EventHelper,
    Order,
    OrderItem,
    Registration,
    TicketType,
)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "status", "starts_at")
    list_filter = ("status",)
    search_fields = ("title", "slug", "owner__email")
    raw_id_fields = ("owner",)


@admin.register(TicketType)
class TicketTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "event", "price", "places")
    search_fields = ("name", "event__title")
    raw_id_fields = ("event",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    raw_id_fields = ("ticket_type",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "event", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "email", "event__title")
    raw_id_fields = ("event",)
    inlines = (OrderItemInline,)


@admin.register(EventHelper)
class EventHelperAdmin(admin.ModelAdmin):
    list_display = ("email", "event", "created_at")
    search_fields = ("email", "event__title")
    raw_id_fields = ("event",)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "event", "ticket_type", "status", "checked_in_at")
    list_filter = ("status",)
    search_fields = ("name", "email", "event__title")
    raw_id_fields = ("event", "order", "ticket_type")
