"""Settings for the deployed application.

What is here is the hardening that belongs to the application itself. How it is
served — Gunicorn, WhiteNoise, the Caddy in front of it — is D35, and arrives
with the deployment rather than being written blind here.
"""

from .base import *  # noqa: F403

# D35 puts Caddy in front, terminating TLS and proxying plain HTTP inwards, so
# the application has to be told the scheme the client actually used. This is
# only safe because the proxy always sets the header: exposing this process
# directly to the internet would let anyone claim their request was HTTPS.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True

SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

X_FRAME_OPTIONS = "DENY"

# D52: Caddy is the only thing that talks to this process, so the address on the
# socket is always the proxy's and a per-address rate limit would put every
# client in one bucket. One hop back is the client. Safe only because the proxy
# rewrites X-Forwarded-For on every request — the same caveat as the header
# above, and the same consequence if this process is ever exposed directly.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "NUM_PROXIES": 1,
}
