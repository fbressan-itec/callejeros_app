"""Datos de prueba de noticias (los ejecuta automáticamente `python manage.py seed`).

Son las 2 noticias del maquetado (`sampleNews` de `data.js`).
"""

from datetime import timedelta
from pathlib import Path

from django.core.management.base import CommandError
from django.utils import timezone

from apps.core.seed_images import load_seed_image
from apps.news.models import News
from apps.users.models import User

# Fotos reales libres de derechos (Unsplash) guardadas en el repo. Se bajaron de
# images.unsplash.com con el id indicado en cada noticia (sirve para buscar al autor y
# armar los créditos de la Wiki).
SEED_IMAGES_DIR = Path(__file__).resolve().parent / "seed_images"
SEED_PHOTO_PREFIX = "seed-"

SEED_NEWS = [
    {
        # Maquetado feria-plaza-olmos · Unsplash photo-1587300003388-59208cc962cb
        "title": "Gran Feria de Adopción en Plaza Olmos",
        "summary": (
            "Traé a tu familia a conocer más de 15 cachorros y adultos listos para adopción "
            "responsable. Habrá asesoramiento veterinario gratuito y recepción de donaciones "
            "de alimento."
        ),
        "body": "\n\n".join(
            [
                "Este sábado a partir de las 16:00 hs vamos a estar en Plaza Olmos con más de "
                "15 perros y gatos rescatados que buscan una familia. Hay cachorros, adultos y "
                "algunos abuelitos que esperan su segunda oportunidad.",
                "Todos los animales se entregan vacunados, desparasitados y con compromiso de "
                "castración. Los voluntarios van a estar para contarte la historia de cada uno "
                "y ayudarte a elegir el compañero que mejor se adapte a tu casa y a tu rutina.",
                "También vamos a tener una mesa de asesoramiento veterinario gratuito y un "
                "punto de recepción de donaciones: alimento balanceado, mantas, correas y "
                "piedritas sanitarias.",
                "Si querés adoptar, acordate de traer tu DNI. La adopción se completa con el "
                "cuestionario de adopción responsable y una visita de seguimiento.",
            ]
        ),
        "tag_label": "Próximo Sábado • 16:00 hs",
        "tag_color": News.TagColor.EMERALD,
        "place": "Plaza Olmos de la Juventud (Frente al Palacio Municipal)",
        "photo": "feria-plaza-olmos.jpg",
        "author_email": "staff@callejeros.ar",
        "days_ago": 3,
    },
    {
        # Maquetado castracion-alberdi · Unsplash photo-1537151625747-768eb6cf92b2
        "title": "Jornada de Castración Gratuita en Alberdi",
        "summary": (
            "Organizada junto a la Vecinal Alberdi. Cupos limitados por orden de llegada para "
            "perros y gatos mayores a 6 meses con 12 hs de ayuno previo."
        ),
        "body": "\n\n".join(
            [
                "Junto a la Vecinal Alberdi organizamos una nueva jornada de castración "
                "gratuita para perros y gatos del barrio y alrededores. La castración es la "
                "única forma ética de controlar la población de animales en la calle.",
                "Los cupos son limitados y se otorgan por orden de llegada desde las 09:00 hs. "
                "Pueden castrarse perros y gatos mayores de 6 meses, en buen estado de salud.",
                "Requisitos: 12 horas de ayuno previo (sin comida ni agua), traer una manta, y "
                "los gatos en transportadora o bolso cerrado. Los perros, con correa y collar.",
                "Después de la cirugía, el equipo veterinario te va a explicar los cuidados "
                "para la recuperación en casa.",
            ]
        ),
        "tag_label": "Campaña Barrial",
        "tag_color": News.TagColor.BLUE,
        "place": "Centro Vecinal Alberdi • 09:00 hs",
        "photo": "castracion-alberdi.jpg",
        "author_email": "refugio@callejeros.ar",
        "days_ago": 4,
    },
]

# Campos que el seed vuelve a escribir en cada corrida. La foto y la baja quedan como
# estén: si alguien las cambió desde la app, el seed lo respeta.
CONTENT_FIELDS = ("summary", "body", "tag_label", "tag_color", "place")


def _get_user(email: str) -> User:
    user = User.objects.filter(email=email).first()
    if user is None:
        raise CommandError(
            f"No se encontró el usuario de prueba '{email}'. Asegurate de que `apps.users` "
            "esté antes de `apps.news` en INSTALLED_APPS."
        )
    return user


def run() -> str:
    """Crea o actualiza las noticias de prueba sin duplicarlas y devuelve un resumen."""
    now = timezone.now()
    created_count = 0
    updated_count = 0

    for item in SEED_NEWS:
        author = _get_user(item["author_email"])
        content = {field: item[field] for field in CONTENT_FIELDS}
        news = News.objects.filter(title=item["title"], author=author).first()

        if news is None:
            photo_name = f"{SEED_PHOTO_PREFIX}{item['photo']}"
            news = News.objects.create(
                title=item["title"],
                author=author,
                photo=load_seed_image(SEED_IMAGES_DIR / item["photo"], name=photo_name),
                **content,
            )
            created_count += 1
        else:
            for field, value in content.items():
                setattr(news, field, value)
            news.save(update_fields=[*CONTENT_FIELDS, "updated_at"])
            updated_count += 1

        # Se recalcula en cada corrida: mantiene el orden del maquetado y deja la noticia
        # más vieja que sus comentarios de ejemplo.
        News.objects.filter(pk=news.pk).update(created_at=now - timedelta(days=item["days_ago"]))

    return f"{created_count} noticias creadas, {updated_count} actualizadas"
