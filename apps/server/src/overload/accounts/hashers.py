"""The password hasher, sized for the machine that has to run it."""

from django.contrib.auth.hashers import (
    Argon2PasswordHasher as DjangoArgon2PasswordHasher,
)


class Argon2PasswordHasher(DjangoArgon2PasswordHasher):
    """Argon2id with the cost parameters of D51 instead of Django's.

    Django asks for 100 MiB per hash and eight lanes of parallelism. The number
    that matters is not what a successful sign-in costs but what a **failed**
    one does: a verification costs the same either way, so anyone who can reach
    the sign-in endpoint can spend that memory without knowing a credential, and
    D17 puts this on a machine with one or two gigabytes. Eight lanes also
    cannot do anything useful on one or two vCPUs.

    These are one of the pairs OWASP publishes for Argon2id — a documented
    configuration rather than one invented here — and measured at about the same
    time as Django's for less than half the memory.

    ``algorithm`` is deliberately inherited unchanged: the encoded hash stays
    ``argon2$argon2id$…``, so every password already stored keeps verifying, and
    Django rehashes it on the next successful sign-in because the parameters
    differ. That is what makes these numbers cheap to revise once they can be
    measured on the machine that will actually run them.
    """

    memory_cost = 47104  # KiB, 46 MiB
    time_cost = 1
    parallelism = 1
