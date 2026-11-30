"""Tests de integración de notificaciones automáticas por eventos (BK-08b)."""

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.adoptions.models import AdoptionRequest
from apps.adoptions.services import (
    approve_adoption_request,
    create_adoption_request,
    reject_adoption_request,
)
from apps.adoptions.tests.factories import AdoptionRequestFactory
from apps.core.review import DEFAULT_REJECT_NOTE
from apps.notifications.models import Notification
from apps.pets.models import Pet
from apps.pets.services import approve_pet, reject_pet
from apps.pets.tests.factories import PetFactory, PetHealthFactory, PetPhotoFactory
from apps.users.models import RoleCode
from apps.users.tests.factories import RoleFactory, UserFactory

pytestmark = pytest.mark.django_db


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _valid_questionnaire_payload(*, pet_id: int | None = None) -> dict:
    payload = {
        "full_name": "Tomás Gómez",
        "age": 29,
        "phone": "+54 9 358 4111111",
        "email": "tomas@callejeros.ar",
        "address": "Belgrano 640",
        "city": "Río Cuarto",
        "housing_type": "Casa con patio cerrado",
        "home_ownership": AdoptionRequest.HomeOwnership.OWNED,
        "rental_allows_pets": "",
        "outdoor_space": "Patio cerrado con tapia de 2 metros",
        "household_members": "Mi pareja y yo",
        "household_agreement": AdoptionRequest.HouseholdAgreement.YES,
        "other_pets": "Sin otros animales",
        "previous_pets": "Tuve un perro mestizo durante 12 años",
        "hours_alone": AdoptionRequest.HoursAlone.LESS_THAN_4,
        "living_space": "Adentro de la casa y patio de día",
        "vacation_care": "Mis padres en el mismo barrio",
        "contingency_plan": "Se muda con nosotros; nunca lo daría sin avisar",
        "adoption_reason": "Buscamos un compañero tranquilo",
        "accepts_commitment": True,
        "accepts_follow_up": True,
        "accepts_return_notice": True,
        "declares_truthful": True,
    }
    if pet_id is not None:
        payload["pet"] = pet_id
    return payload


class TestPetReviewNotifications:
    def test_approving_male_and_female_pets_notifies_author_with_pet_link(self):
        author = UserFactory()
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))
        male_pet = PetFactory(name="Loki", sex=Pet.Sex.MALE, published_by=author)
        female_pet = PetFactory(name="Lola", sex=Pet.Sex.FEMALE, published_by=author)

        approve_pet(pet=male_pet, actor=staff)
        approve_pet(pet=female_pet, actor=staff)

        notifications = list(Notification.objects.filter(recipient=author).order_by("id"))
        assert len(notifications) == 2

        assert notifications[0].title == "¡Loki ya está publicado!"
        assert "catálogo" in notifications[0].text
        assert notifications[0].tag == Notification.Tag.POST
        assert notifications[0].link == f"/mascotas/{male_pet.id}"
        assert notifications[0].is_read is False

        assert notifications[1].title == "¡Lola ya está publicada!"
        assert notifications[1].tag == Notification.Tag.POST
        assert notifications[1].link == f"/mascotas/{female_pet.id}"

    def test_rejecting_pet_includes_custom_reason_and_reupload_hint(self):
        author = UserFactory()
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))
        pet = PetFactory(name="Lola", published_by=author)
        PetHealthFactory(pet=pet)
        PetPhotoFactory(pet=pet)

        client = _auth_client(staff)
        response = client.post(
            reverse("pets:pet-reject", args=[pet.id]),
            {"note": "Faltan fotos nítidas de la mascota."},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK

        notification = Notification.objects.get(recipient=author)
        assert notification.title == "Tu publicación de Lola no fue aprobada"
        assert notification.text == (
            "Motivo: Faltan fotos nítidas de la mascota. "
            "Para volver a publicarla, cargala de nuevo."
        )
        assert notification.tag == Notification.Tag.POST
        assert notification.link == "/mis-publicaciones"

    def test_rejecting_pet_without_note_uses_default_generic_reason(self):
        author = UserFactory()
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))
        pet = PetFactory(name="Rocco", published_by=author)

        reject_pet(pet=pet, actor=staff, note="")

        notification = Notification.objects.get(recipient=author)
        expected_reason = DEFAULT_REJECT_NOTE.rstrip(".")
        assert notification.text == (
            f"Motivo: {expected_reason}. Para volver a publicarla, cargala de nuevo."
        )
        # El motivo genérico ya dice "no fue aprobada": la frase no se repite en el texto.
        assert notification.text.count("no fue aprobada") == 1
        assert ".." not in notification.text

    def test_pet_review_respects_disabled_requests_and_posts_preference(self):
        author = UserFactory()
        author.preferences.notify_requests_and_posts = False
        author.preferences.save(update_fields=["notify_requests_and_posts", "updated_at"])
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))

        approved_pet = PetFactory(name="Loki", published_by=author)
        rejected_pet = PetFactory(name="Lola", published_by=author)

        approve_pet(pet=approved_pet, actor=staff)
        reject_pet(pet=rejected_pet, actor=staff, note="Datos incompletos")

        assert Notification.objects.filter(recipient=author).count() == 0


class TestAdoptionRequestNotifications:
    def test_creating_adoption_request_notifies_applicant_via_api(self):
        applicant = UserFactory()
        pet = PetFactory(name="Loki", status=Pet.Status.PUBLISHED, is_neutered=True)
        PetHealthFactory(pet=pet)
        PetPhotoFactory(pet=pet)

        client = _auth_client(applicant)
        response = client.post(
            reverse("adoptions:adoption-request-create"),
            _valid_questionnaire_payload(pet_id=pet.id),
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        request_id = response.data["id"]

        notification = Notification.objects.get(recipient=applicant)
        assert notification.title == "Recibimos tu solicitud para adoptar a Loki"
        assert notification.text == (
            "Un voluntario está revisando tu cuestionario. Te avisamos acá cuando haya respuesta."
        )
        assert notification.tag == Notification.Tag.ADOPTION
        assert notification.link == f"/solicitudes/{request_id}"

    def test_approving_adoption_request_notifies_applicant(self):
        applicant = UserFactory()
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))
        pet = PetFactory(name="Bora", status=Pet.Status.PUBLISHED)
        adoption_request = AdoptionRequestFactory(pet=pet, applicant=applicant)

        approve_adoption_request(adoption_request=adoption_request, actor=staff)

        notification = Notification.objects.get(recipient=applicant)
        assert notification.title == "¡Tu solicitud para adoptar a Bora fue aprobada!"
        assert "contacto" in notification.text
        assert notification.tag == Notification.Tag.ADOPTION
        assert notification.link == f"/solicitudes/{adoption_request.id}"

    def test_rejecting_adoption_request_notifies_applicant_with_reason(self):
        applicant = UserFactory()
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))
        pet = PetFactory(name="Rocco", status=Pet.Status.PUBLISHED)
        adoption_request = AdoptionRequestFactory(pet=pet, applicant=applicant)

        reject_adoption_request(
            adoption_request=adoption_request,
            actor=staff,
            rejection_reason="Rocco necesita un hogar sin otros animales.",
        )

        notification = Notification.objects.get(recipient=applicant)
        assert notification.title == "Respuesta a tu solicitud para Rocco"
        assert notification.text == (
            "Esta vez no pudimos aprobarla: Rocco necesita un hogar sin otros animales. "
            "Te contamos cómo seguir en el detalle de tu solicitud."
        )
        assert notification.tag == Notification.Tag.ADOPTION
        assert notification.link == f"/solicitudes/{adoption_request.id}"

    def test_adoption_events_respect_disabled_requests_and_posts_preference(self):
        applicant = UserFactory()
        applicant.preferences.notify_requests_and_posts = False
        applicant.preferences.save(update_fields=["notify_requests_and_posts", "updated_at"])
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))

        pet_approve = PetFactory(name="Loki", status=Pet.Status.PUBLISHED, is_neutered=True)
        pet_reject = PetFactory(name="Rocco", status=Pet.Status.PUBLISHED, is_neutered=True)

        req_approve = create_adoption_request(
            applicant=applicant,
            pet_id=pet_approve.id,
            data=_valid_questionnaire_payload(),
        )
        req_reject = create_adoption_request(
            applicant=applicant,
            pet_id=pet_reject.id,
            data=_valid_questionnaire_payload(),
        )
        approve_adoption_request(adoption_request=req_approve, actor=staff)
        reject_adoption_request(
            adoption_request=req_reject,
            actor=staff,
            rejection_reason="Patio sin cerramiento",
        )

        assert Notification.objects.filter(recipient=applicant).count() == 0

    def test_rejecting_request_of_inactive_applicant_succeeds_without_notification(self):
        applicant = UserFactory(is_active=False)
        staff = UserFactory(role=RoleFactory(code=RoleCode.STAFF))
        pet = PetFactory(name="Loki", status=Pet.Status.PUBLISHED)
        adoption_request = AdoptionRequestFactory(pet=pet, applicant=applicant)

        reviewed = reject_adoption_request(
            adoption_request=adoption_request,
            actor=staff,
            rejection_reason="Cuenta desactivada",
        )

        assert reviewed.status == AdoptionRequest.Status.REJECTED
        assert Notification.objects.filter(recipient=applicant).count() == 0
