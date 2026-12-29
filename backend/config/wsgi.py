import os

from django.core.wsgi import get_wsgi_application

# Esta entrada es exclusiva del servicio de producción.
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.prod"
application = get_wsgi_application()
