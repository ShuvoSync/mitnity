from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm

from .models import EventQuota, User, UserProfile


class UserCreationForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "phone")
        field_classes = {"email": forms.EmailField}


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False


class EventQuotaInline(admin.TabularInline):
    model = EventQuota
    can_delete = False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = UserCreationForm
    ordering = ("-date_joined",)
    list_display = ("email", "phone", "country", "is_verified", "is_staff")
    list_filter = ("country", "is_verified", "is_staff")
    search_fields = ("email", "phone", "profile__first_name")
    readonly_fields = ("date_joined", "last_login")
    # Django's defaults use a username field, which this user model does not have.
    fieldsets = (
        (None, {"fields": ("email", "phone", "country", "password")}),
        ("Status", {"fields": ("is_active", "is_verified", "has_agency", "is_pro")}),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "phone", "usable_password", "password1", "password2")}),
    )

    def get_inlines(self, request, obj):
        return (UserProfileInline, EventQuotaInline) if obj else ()
