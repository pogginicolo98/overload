"""WSGI entry point.

D35 runs the application under Gunicorn with WSGI: nothing here uses websockets
or asynchronous views, and ASGI would add a way to be wrong for no benefit.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "overload.settings.production")

application = get_wsgi_application()
