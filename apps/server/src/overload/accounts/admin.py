"""The user in the Django admin.

Django's own ``UserAdmin`` describes ``AbstractUser`` — it asks for
``first_name``, ``last_name`` and ``date_joined``, none of which this model has
(D19) — so the layout is declared here. What is kept from it is the part worth
keeping: the password is never an editable text field, and creating a user goes
through the form that hashes one.
"""

from typing import Any

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.http import HttpRequest

from .models import Invitation, User


@admin.register(User)
# django-stubs types ModelAdmin as generic, but Django's own class defines no
# __class_getitem__, so DjangoUserAdmin[User] is a TypeError at import time and
# only the unparameterised base can be written here. Every ModelAdmin in this
# project will need this line.
class UserAdmin(DjangoUserAdmin):  # type: ignore[type-arg]
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Profile", {"fields": ("display_name", "email", "pending_email")}),
        (
            "Preferences",
            {
                "fields": (
                    "locale",
                    "units",
                    "default_rest_seconds",
                    "show_rir",
                    "body_weight",
                    "body_weight_follows_weigh_ins",
                )
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Record", {"fields": ("last_login", "created_at", "updated_at", "version")}),
    )
    list_display = ("username", "display_name", "email", "is_active", "is_staff")
    list_filter = ("is_active", "is_staff", "is_superuser", "locale", "units")
    search_fields = ("username", "display_name", "email")
    ordering = ("username",)
    readonly_fields = ("last_login", "created_at", "updated_at", "version")

    def get_readonly_fields(
        self, request: HttpRequest, obj: Any = None
    ) -> tuple[str, ...]:
        """Keep a non-superuser from granting themselves the admin.

        A staff account that can edit users can otherwise tick is_superuser on
        its own row, which turns "can look at the data" into "can do anything".
        """
        readonly = tuple(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            readonly += ("is_superuser", "is_staff", "user_permissions", "groups")
        return readonly


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Invitations, read-only.

    Nothing here can be edited: an invitation is issued through the API, which is
    the only thing that knows the token, and consumed by whoever holds it. What
    the admin is for is looking — and for deleting one, which is how a link is
    revoked from here.

    `token_hash` is not listed. It is not a secret worth protecting on its own,
    since a hash cannot be used as a link, but it is noise on a screen whose
    purpose is to answer "who did I invite, and did they arrive".
    """

    list_display = (
        "created_at",
        "issued_by",
        "expires_at",
        "consumed_at",
        "consumed_by",
    )
    list_filter = ("issued_by",)
    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "version",
        "issued_by",
        "expires_at",
        "consumed_at",
        "consumed_by",
    )
    fields = readonly_fields
    ordering = ("-created_at",)

    def has_add_permission(self, request: HttpRequest) -> bool:
        """No. Issuing one has to go through the API, which is the only place
        that generates a token and hands it over exactly once."""
        return False
