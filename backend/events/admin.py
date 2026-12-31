from django.contrib import admin
from events.models import Event, EventHelper, Registration


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "status", "starts_at")
    list_filter = ("status",)
    search_fields = ("title", "slug", "owner__email")
    raw_id_fields = ("owner",)


@admin.register(EventHelper)
class EventHelperAdmin(admin.ModelAdmin):
    list_display = ("email", "event", "created_at")
    search_fields = ("email", "event__title")
    raw_id_fields = ("event",)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "event", "status", "checked_in_at")
    list_filter = ("status",)
    search_fields = ("name", "email", "event__title")
    raw_id_fields = ("event",)
