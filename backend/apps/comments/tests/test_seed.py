"""Tests del seed idempotente de comentarios (`apps/comments/seed.py`)."""

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.alerts.models import Alert
from apps.comments import seed as comments_seed
from apps.comments.models import Comment
from apps.comments.services import get_author_display_name, get_visible_comments_queryset
from apps.news.models import News
from apps.notifications.models import Notification
from apps.users.models import RoleCode, User

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def seed_settings(settings):
    settings.DEBUG = True
    settings.SEED_USER_PASSWORD = "clave-seed-test-123"


def test_creates_the_mockup_comments_in_order_and_one_hidden():
    call_command("seed")

    assert Comment.objects.filter(is_hidden=False).count() == 17
    hidden = Comment.objects.get(is_hidden=True)
    assert hidden.hidden_by.role.code == RoleCode.STAFF
    assert hidden.hidden_reason == comments_seed.HIDDEN_REASON
    assert hidden.hidden_at > hidden.created_at
    alert = Alert.objects.get(title="Perro mestizo extraviado en Plaza Roca")
    names = [
        get_author_display_name(comment.author)
        for comment in get_visible_comments_queryset(alert=alert)
    ]
    assert names == ["Carla M.", "Diego R.", "Sofía L."]
    news = News.objects.get(title="Gran Feria de Adopción en Plaza Olmos")
    assert get_visible_comments_queryset(news=news).count() == 4


def test_comments_are_valid_and_newer_than_their_target():
    call_command("seed")

    for comment in Comment.objects.all():
        comment.full_clean()
        assert comment.created_at > (comment.alert or comment.news).created_at


def test_fictional_people_are_members_with_the_seed_password(settings):
    call_command("seed")

    people = User.objects.filter(email__endswith=f"@{comments_seed.COMMENTER_EMAIL_DOMAIN}")
    assert people.count() == 14
    assert {person.role.code for person in people} == {RoleCode.MEMBER}
    assert all(person.check_password(settings.SEED_USER_PASSWORD) for person in people)


def test_run_again_restores_the_seed_password(settings):
    call_command("seed")
    person = User.objects.get(email=f"carla@{comments_seed.COMMENTER_EMAIL_DOMAIN}")
    person.set_unusable_password()
    person.save()

    call_command("seed")

    person.refresh_from_db()
    assert person.check_password(settings.SEED_USER_PASSWORD)


def test_run_twice_does_not_duplicate_and_respects_changes():
    call_command("seed")
    users_count = User.objects.count()
    notifications_count = Notification.objects.count()
    deleted, hidden = Comment.objects.filter(is_hidden=False)[:2]
    deleted.deactivate()
    hidden.is_hidden = True
    hidden.save()

    call_command("seed")

    assert Comment.objects.count() == 18
    assert User.objects.count() == users_count
    assert Notification.objects.count() == notifications_count
    deleted.refresh_from_db()
    hidden.refresh_from_db()
    assert deleted.is_active is False
    assert hidden.is_hidden is True


def test_raises_clear_error_without_users():
    with pytest.raises(CommandError, match="No se encontró el usuario de prueba"):
        comments_seed.run()
