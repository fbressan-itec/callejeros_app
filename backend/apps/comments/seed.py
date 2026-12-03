"""Datos de prueba de comentarios (los ejecuta automáticamente `python manage.py seed`).

Son los 17 comentarios del maquetado (`sampleAlertComments` y `sampleNews` de `data.js`) y
uno nuevo, oculto por Staff, para probar la moderación. No generan notificaciones.
"""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import CommandError
from django.utils import timezone

from apps.alerts.models import Alert
from apps.comments.models import Comment
from apps.news.models import News
from apps.users.models import Role, RoleCode, User, UserPreferences

STAFF_EMAIL = "staff@callejeros.ar"

# Personas ficticias del maquetado: cuentas de Miembro con la contraseña de
# prueba (`SEED_USER_PASSWORD`), que se vuelve a poner en cada corrida.
# "Callejeros R4" es el usuario de prueba de Staff.
COMMENTER_EMAIL_DOMAIN = "vecinos.callejeros.ar"
SEED_COMMENTERS = {
    "carla": ("Carla", "M"),
    "diego": ("Diego", "R"),
    "sofia": ("Sofía", "L"),
    "marcelo": ("Marcelo", "P"),
    "lucia": ("Lucía", "G"),
    "veterinaria": ("Veterinaria Pasteur", ""),
    "javier": ("Javier", "T"),
    "ana": ("Ana", "B"),
    "rocio": ("Rocío", "F"),
    "martin": ("Martín", "S"),
    "florencia": ("Florencia", "D"),
    "gustavo": ("Gustavo", "A"),
    "mariana": ("Mariana", "C"),
    "raul": ("Raúl", "V"),
}

HOUR = 60
DAY = 24 * HOUR

# Título de la alerta → (autor, hace cuántos minutos, texto).
SEED_ALERT_COMMENTS = {
    "Perro mestizo extraviado en Plaza Roca": [
        (
            "carla",
            10,
            "Lo vi hace un rato cruzando por Sobremonte y Constitución, iba hacia el Concejo.",
        ),
        ("diego", 6, "Comparto en el grupo del barrio. ¿Tiene chapita con nombre?"),
        (
            "sofia",
            2,
            "Estoy cerca de la plaza, salgo a buscarlo con mi hijo. Les aviso cualquier cosa.",
        ),
    ],
    "Gatito atigrado encontrado en Banda Norte": [
        (
            "marcelo",
            HOUR,
            "Hola, a mi vecina se le perdió un gatito atigrado la semana pasada en Banda Norte. "
            "Le paso el contacto.",
        ),
        (
            "lucia",
            40,
            "Si nadie lo reclama puedo darle tránsito por unos días, tengo transportadora.",
        ),
    ],
    "Perrita con herida visible en pata trasera": [
        (
            "veterinaria",
            3 * HOUR,
            "Estamos a dos cuadras. Si alguien puede acercarla, la revisamos sin costo.",
        ),
        (
            "javier",
            2 * HOUR,
            "Pasé con el auto y ya no estaba en la esquina, creo que se fue para el lado de la "
            "plaza.",
        ),
        (
            "ana",
            HOUR,
            "La encontré en la plaza Alberdi. Le dejé comida y agua, me quedo con ella hasta "
            "que alguien pueda llevarla.",
        ),
    ],
    "Cachorro solitario visto en Costanera Sur": [
        (
            "rocio",
            20 * HOUR,
            "Pobrecito, hacía mucho frío anoche. ¿Alguien sabe si sigue por la costanera?",
        ),
        ("martin", 5 * HOUR, "Hoy temprano estaba debajo del puente. Le llevé una manta."),
    ],
}

# Título de la noticia → (autor, hace cuántos minutos, texto).
SEED_NEWS_COMMENTS = {
    "Gran Feria de Adopción en Plaza Olmos": [
        (
            "florencia",
            2 * DAY + 3 * HOUR,
            "¿Van a llevar gatitos también? Estamos buscando uno para el departamento.",
        ),
        (
            "staff",
            2 * DAY + 2 * HOUR,
            "¡Hola Flor! Sí, vamos a tener 5 gatitos y 2 gatas adultas, todos acostumbrados a "
            "piedritas.",
        ),
        (
            "gustavo",
            DAY + 3 * HOUR,
            "Yo no puedo adoptar pero voy a llevar una bolsa de alimento. ¿Hasta qué hora "
            "reciben donaciones?",
        ),
        (
            "staff",
            DAY + 2 * HOUR,
            "Gracias Gustavo, recibimos donaciones hasta las 19:00 hs en la mesa de entrada.",
        ),
    ],
    "Jornada de Castración Gratuita en Alberdi": [
        (
            "mariana",
            3 * DAY + 3 * HOUR,
            "Mi perra tiene 5 meses y medio, ¿la puedo llevar igual?",
        ),
        (
            "staff",
            3 * DAY + 2 * HOUR,
            "Hola Mariana, tiene que tener 6 meses cumplidos. ¡Te esperamos en la próxima jornada!",
        ),
        (
            "raul",
            DAY,
            "Llevé a mi gato en la jornada anterior y la atención fue excelente. Muy recomendable.",
        ),
    ],
}

# No está en el maquetado: sirve para probar la moderación.
HIDDEN_ALERT_TITLE = "Cachorro solitario visto en Costanera Sur"
HIDDEN_COMMENT = ("diego", 4 * HOUR, "Vendo cachorros de raza, escribime y te paso precios.")
HIDDEN_REASON = "En Callejeros no se permite la venta de animales."
HIDDEN_AFTER = timedelta(minutes=30)


def _get_staff() -> User:
    staff = User.objects.filter(email=STAFF_EMAIL).first()
    if staff is None:
        raise CommandError(
            f"No se encontró el usuario de prueba '{STAFF_EMAIL}'. Asegurate de que "
            "`apps.users` esté antes de `apps.comments` en INSTALLED_APPS."
        )
    return staff


def _get_target(model: type[Alert] | type[News], title: str) -> Alert | News:
    target = model.objects.filter(title=title).order_by("id").first()
    if target is None:
        raise CommandError(
            f"No se encontró «{title}». Asegurate de que `apps.alerts` y `apps.news` estén "
            "antes de `apps.comments` en INSTALLED_APPS."
        )
    return target


def _get_commenters(staff: User) -> dict[str, User]:
    """Crea las personas ficticias que falten; a las que ya están solo les pone la contraseña."""
    commenters = {"staff": staff}
    role = Role.objects.get(code=RoleCode.MEMBER)
    # Un solo hash para todas: calcularlo 14 veces hace lento el seed.
    password_hash = make_password(settings.SEED_USER_PASSWORD)
    for key, (first_name, last_name) in SEED_COMMENTERS.items():
        email = f"{key}@{COMMENTER_EMAIL_DOMAIN}"
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User(email=email, first_name=first_name, last_name=last_name, role=role)
        user.password = password_hash
        user.save()
        UserPreferences.objects.get_or_create(user=user)
        commenters[key] = user
    return commenters


def _get_items() -> list[tuple[dict, tuple[str, int, str]]]:
    """Todos los comentarios visibles del seed, con su alerta o su noticia."""
    items = []
    for title, comments in SEED_ALERT_COMMENTS.items():
        alert = _get_target(Alert, title)
        items += [({"alert": alert}, comment) for comment in comments]
    for title, comments in SEED_NEWS_COMMENTS.items():
        news = _get_target(News, title)
        items += [({"news": news}, comment) for comment in comments]
    return items


def run() -> str:
    """Crea los comentarios de prueba sin duplicarlos y devuelve un resumen.

    Los que ya existen solo actualizan la fecha: si alguien los borró u ocultó, quedan así.
    """
    now = timezone.now()
    staff = _get_staff()
    commenters = _get_commenters(staff)
    hidden_data = {"is_hidden": True, "hidden_by": staff, "hidden_reason": HIDDEN_REASON}
    hidden_target = {"alert": _get_target(Alert, HIDDEN_ALERT_TITLE)}
    items = [(target, item, {}) for target, item in _get_items()]
    items.append((hidden_target, HIDDEN_COMMENT, hidden_data))
    created_count = 0

    for target, (author_key, minutes_ago, text), initial_data in items:
        comment, created = Comment.objects.get_or_create(
            author=commenters[author_key],
            text=text,
            **target,
            defaults=initial_data,
        )
        created_count += created

        # "Hace X min" se calcula desde `created_at`: se recalcula en cada corrida, junto con
        # las fechas de las alertas y las noticias.
        created_at = now - timedelta(minutes=minutes_ago)
        dates = {"created_at": created_at}
        if initial_data:
            dates["hidden_at"] = created_at + HIDDEN_AFTER
        Comment.objects.filter(pk=comment.pk).update(**dates)

    return f"{created_count} comentarios creados, {len(items) - created_count} actualizados"
