from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

if not settings.ENABLE_DEV_TOOLS or settings.SETTINGS_MODULE != "config.settings.local":
    raise ImproperlyConfigured("Se requiere el entorno de ensayo local.")
if settings.DATABASES["default"]["NAME"] != "padelid_rehearsal":
    raise ImproperlyConfigured("La medición requiere la base descartable padelid_rehearsal.")
from apps.accounts.models import Player, User, CatalogValue
from django.utils import timezone
from datetime import date
from concurrent.futures import ThreadPoolExecutor
import time, urllib.request
gender = CatalogValue.objects.filter(kind="gender",active=True).first()
missing = 500 - Player.objects.count()
users = User.objects.bulk_create([User(email=f"carga-{i}@local.example.invalid",password="!",verified_at=timezone.now()) for i in range(missing)])
Player.objects.bulk_create([Player(user=u, first_name="Prueba",last_name="Carga",birth_date=date(1990,1,1),gender=gender) for u in users])
print("Jugadores", Player.objects.count())
def read(_):
    start = time.perf_counter()
    with urllib.request.urlopen("http://localhost:8000/api/v1/tournaments",timeout=30) as r: r.read()
    return 1000*(time.perf_counter()-start)
for workers in (1,8,30):
    with ThreadPoolExecutor(workers) as executor: samples=sorted(executor.map(read,range(120)))
    print("clientes",workers,"solicitudes",len(samples),"p50",round(samples[59],1),"p95",round(samples[113],1),"ms")
