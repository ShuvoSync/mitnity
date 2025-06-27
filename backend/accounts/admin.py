from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserProfile, EventQuota


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False


class EventQuotaInline(admin.TabularInline):
    model = EventQuota
    can_delete = False


class CustomUserAdmin(UserAdmin):
    ordering = ("-date_joined",)
    list_display = ("email", "phone", "country", "is_verified", "is_staff")
    list_filter = ("country", "is_verified", "is_staff")
    search_fields = ("email", "phone", "profile__first_name")
    inlines = (UserProfileInline, EventQuotaInline)


admin.site.register(User, CustomUserAdmin)
