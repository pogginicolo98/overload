"""Creating users, which a custom user model has to say how to do."""

from typing import TYPE_CHECKING, Any

from django.contrib.auth.base_user import BaseUserManager

if TYPE_CHECKING:
    # Only for the annotations: models.py imports this module, so importing it
    # back at run time would close the circle.
    from .models import User


class UserManager(BaseUserManager["User"]):
    """The two entry points Django expects on ``User.objects``.

    Neither validates: validation belongs to the form or serializer that
    collected the input, and to the constraints of D22 underneath. What is
    checked here is only what would otherwise produce a nonsensical row.
    """

    use_in_migrations = True

    def _create(self, username: str, password: str | None, **extra: Any) -> User:
        if not username:
            raise ValueError("A user must have a username.")
        # No normalising here: the handle and the addresses are lowercased by
        # their own fields (D48), which also covers the paths that never reach
        # this manager.
        user = self.model(username=username, **extra)
        # A password of None becomes an unusable one rather than an empty hash,
        # which is what an invited account has (D10) until its owner sets one.
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(
        self, username: str, password: str | None = None, **extra: Any
    ) -> User:
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(username, password, **extra)

    def create_superuser(
        self, username: str, password: str | None = None, **extra: Any
    ) -> User:
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        if extra["is_staff"] is not True:
            raise ValueError("A superuser must have is_staff=True.")
        if extra["is_superuser"] is not True:
            raise ValueError("A superuser must have is_superuser=True.")
        return self._create(username, password, **extra)
