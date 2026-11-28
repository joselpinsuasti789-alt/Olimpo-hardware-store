
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, CustomerProfile, EmployeeProfile


@admin.register(User)
class OlimpoUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        ("Información OLIMPO", {
            "fields": ("account_type", "employee_role")
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Información OLIMPO", {
            "fields": ("email", "account_type", "employee_role")
        }),
    )

    list_display = (
        "username",
        "email",
        "account_type",
        "employee_role",
        "is_staff",
        "is_active",
    )

    list_filter = UserAdmin.list_filter + (
        "account_type",
        "employee_role",
    )


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "address")
    search_fields = ("user__username", "phone")


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "employee_code", "hire_date")
    search_fields = ("user__username", "employee_code")
