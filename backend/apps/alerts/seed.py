"""Datos de prueba de alertas (los ejecuta automáticamente `python manage.py seed`).

Las 4 alertas abiertas son las del maquetado (`initialAlerts` de `data.js`); las 2
resueltas son nuevas, para probar el filtro "Resueltas" y que no salgan en el mapa.
"""

from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.core.management.base import CommandError
from django.utils import timezone

from apps.alerts.models import Alert
from apps.core.seed_images import load_seed_image
from apps.users.models import User

# Fotos reales libres de derechos (Unsplash) guardadas en el repo. Las del maquetado se
# bajaron de images.unsplash.com con el id indicado en cada alerta (sirve para buscar al
# autor y armar los créditos de la Wiki); las de las resueltas son copias de las fotos de
# reserva de `apps/pets/seed_images/` (`extra-perro-1.jpg` y `extra-gato-1.jpg`).
SEED_IMAGES_DIR = Path(__file__).resolve().parent / "seed_images"
SEED_PHOTO_PREFIX = "seed-"

SEED_ALERTS = [
    {
        # Maquetado alt-1 · Unsplash photo-1543466835-00a7907e9de1
        "title": "Perro mestizo extraviado en Plaza Roca",
        "situation": Alert.Situation.LOST,
        "species": Alert.Species.DOG,
        "location_text": "Plaza Roca (Centro)",
        "latitude": Decimal("-33.124"),
        "longitude": Decimal("-64.349"),
        "description": (
            "Mestizo mediano color canela con collar azul. Se asustó con una bocina y "
            "corrió hacia calle Sobremonte."
        ),
        "contact_phone": "358 4123456",
        "photo": "perro-plaza-roca.jpg",
        "publisher_email": "miembro@callejeros.ar",
        "minutes_ago": 18,
    },
    {
        # Maquetado alt-2 · Unsplash photo-1514888286974-6c03e2ca1dba
        "title": "Gatito atigrado encontrado en Banda Norte",
        "situation": Alert.Situation.SIGHTED,
        "species": Alert.Species.CAT,
        "location_text": "Marcelo T. de Alvear al 1400",
        "latitude": Decimal("-33.107"),
        "longitude": Decimal("-64.339"),
        "description": (
            "Gatito manso y limpio. Lo retuvimos en el local de la esquina para que no lo "
            "atropellen."
        ),
        "contact_phone": "358 4987654",
        "photo": "gatito-banda-norte.jpg",
        "publisher_email": "refugio@callejeros.ar",
        "minutes_ago": 115,
    },
    {
        # Maquetado alt-3 · Unsplash photo-1583511655857-d19b40a7a54e
        "title": "Perrita con herida visible en pata trasera",
        "situation": Alert.Situation.EMERGENCY,
        "species": Alert.Species.DOG,
        "location_text": "Av. Colombres y Pasteur (Alberdi)",
        "latitude": Decimal("-33.120"),
        "longitude": Decimal("-64.365"),
        "description": (
            "Hembra mediana, renguea mucho y busca sombra. Le dimos agua fresca. Se necesita "
            "veterinario o tránsito."
        ),
        "contact_phone": "358 4567890",
        "photo": "perrita-alberdi.jpg",
        "publisher_email": "miembro@callejeros.ar",
        "minutes_ago": 230,
    },
    {
        # Maquetado alt-4 · Unsplash photo-1591160690555-5debfba289f0
        "title": "Cachorro solitario visto en Costanera Sur",
        "situation": Alert.Situation.SIGHTED,
        "species": Alert.Species.DOG,
        "location_text": "Costanera Sur cerca del Puente Carretero",
        "latitude": Decimal("-33.114"),
        "longitude": Decimal("-64.352"),
        "description": (
            "Cachorrito negro con mancha blanca en el pecho, de unos 3 meses. Asustado pero dócil."
        ),
        "contact_phone": "358 4112233",
        "photo": "cachorro-costanera.jpg",
        "publisher_email": "refugio@callejeros.ar",
        "minutes_ago": 60 * 22,
    },
    {
        # Resuelta por su autor: la familia encontró a la perra.
        "title": "Perra marrón perdida en barrio Bimaco",
        "situation": Alert.Situation.LOST,
        "species": Alert.Species.DOG,
        "location_text": "Bimaco, cerca de la plaza del barrio",
        "latitude": Decimal("-33.135"),
        "longitude": Decimal("-64.335"),
        "description": (
            "Perra mediana color marrón, cola enrulada y muy sociable. Salió por el portón "
            "abierto y no volvió."
        ),
        "contact_phone": "358 4223344",
        "photo": "perro-resuelto.jpg",
        "publisher_email": "miembro@callejeros.ar",
        "minutes_ago": 60 * 24 * 4,
        "resolved_by_email": "miembro@callejeros.ar",
        "resolved_minutes_ago": 60 * 24 * 3,
    },
    {
        # Resuelta por Staff: el gatito pasó a un hogar de tránsito.
        "title": "Gatito avistado en la Terminal de Ómnibus",
        "situation": Alert.Situation.SIGHTED,
        "species": Alert.Species.CAT,
        "location_text": "Terminal de Ómnibus, junto a las boleterías",
        "latitude": Decimal("-33.126"),
        "longitude": Decimal("-64.351"),
        "description": (
            "Gatito atigrado de unos 2 meses, flaquito pero sano. Se refugia debajo de los "
            "bancos del andén."
        ),
        "contact_phone": "358 4556677",
        "photo": "gato-resuelto.jpg",
        "publisher_email": "refugio@callejeros.ar",
        "minutes_ago": 60 * 24 * 6,
        "resolved_by_email": "staff@callejeros.ar",
        "resolved_minutes_ago": 60 * 24 * 5,
    },
]

# Campos que el seed vuelve a escribir en cada corrida. El estado, la moderación y la
# baja quedan como estén: si alguien resolvió, ocultó o borró una alerta del seed desde
# la app, el seed lo respeta.
CONTENT_FIELDS = (
    "situation",
    "species",
    "location_text",
    "latitude",
    "longitude",
    "description",
    "contact_phone",
)


def _get_user(email: str) -> User:
    user = User.objects.filter(email=email).first()
    if user is None:
        raise CommandError(
            f"No se encontró el usuario de prueba '{email}'. Asegurate de que `apps.users` "
            "esté antes de `apps.alerts` en INSTALLED_APPS."
        )
    return user


def _create_alert(item: dict, publisher: User) -> Alert:
    photo_name = f"{SEED_PHOTO_PREFIX}{item['photo']}"
    alert = Alert(
        title=item["title"],
        published_by=publisher,
        photo=load_seed_image(SEED_IMAGES_DIR / item["photo"], name=photo_name),
        **{field: item[field] for field in CONTENT_FIELDS},
    )
    if "resolved_by_email" in item:
        alert.status = Alert.Status.RESOLVED
        alert.resolved_by = _get_user(item["resolved_by_email"])
        alert.resolved_at = timezone.now() - timedelta(minutes=item["resolved_minutes_ago"])
    alert.save()
    return alert


def run() -> str:
    """Crea o actualiza las alertas de prueba sin duplicarlas y devuelve un resumen."""
    now = timezone.now()
    created_count = 0
    updated_count = 0

    for item in SEED_ALERTS:
        publisher = _get_user(item["publisher_email"])
        alert = Alert.objects.filter(title=item["title"], published_by=publisher).first()

        if alert is None:
            alert = _create_alert(item, publisher)
            created_count += 1
        else:
            for field in CONTENT_FIELDS:
                setattr(alert, field, item[field])
            alert.save(update_fields=[*CONTENT_FIELDS, "updated_at"])
            updated_count += 1

        # "Hace X min" se calcula desde `created_at`: se recalcula en cada corrida para que
        # la demo muestre siempre los tiempos del maquetado (como el seed de notificaciones).
        dates = {"created_at": now - timedelta(minutes=item["minutes_ago"])}
        # La fecha de resolución se mueve junto con la de creación (nunca queda antes),
        # solo si la alerta sigue resuelta por quien dice el seed.
        if (
            "resolved_by_email" in item
            and alert.status == Alert.Status.RESOLVED
            and alert.resolved_by.email == item["resolved_by_email"]
        ):
            dates["resolved_at"] = now - timedelta(minutes=item["resolved_minutes_ago"])
        Alert.objects.filter(pk=alert.pk).update(**dates)

    return f"{created_count} alertas creadas, {updated_count} actualizadas"
