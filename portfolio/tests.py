from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import AppointmentRequest


class BookingFlowTests(TestCase):
    def setUp(self):
        tomorrow = timezone.localdate() + timedelta(days=1)
        monday = tomorrow + timedelta(days=(-tomorrow.weekday()) % 7)
        self.details = {
            "full_name": "Test Patient",
            "phone": "0911 234 567",
            "preferred_date": monday.isoformat(),
            "period": AppointmentRequest.Period.MORNING,
            "consent": "on",
        }
        self.book_url = reverse("portfolio:book")
        self.received_url = reverse("portfolio:received")

    def test_request_is_saved_and_receipt_is_private_to_session(self):
        response = self.client.post(self.book_url, self.details, follow=True)
        appointment = AppointmentRequest.objects.get()
        self.assertEqual(appointment.phone, "+251911234567")
        self.assertEqual(appointment.status, AppointmentRequest.Status.PENDING)
        self.assertRedirects(response, self.received_url)
        self.assertContains(response, str(appointment.reference))
        self.assertNotContains(response, appointment.phone)
        self.assertRedirects(Client().get(self.received_url), self.book_url)

    def test_duplicate_does_not_create_a_second_request(self):
        self.client.post(self.book_url, self.details)
        response = self.client.post(self.book_url, {**self.details, "phone": "+251-911-234-567"})
        self.assertContains(response, "A request already exists")
        self.assertEqual(AppointmentRequest.objects.count(), 1)

    def test_booking_rules_are_validated_on_the_server(self):
        monday = self.details["preferred_date"]
        saturday = date.fromisoformat(monday) + timedelta(days=5)
        invalid_cases = [
            ({"preferred_date": (timezone.localdate() - timedelta(days=1)).isoformat()}, "within the next 60 days"),
            ({"preferred_date": (saturday + timedelta(days=1)).isoformat()}, "Monday to Saturday"),
            ({"preferred_date": saturday.isoformat(), "period": "afternoon"}, "Choose Morning for Saturdays"),
            ({"phone": "abc"}, "Enter a valid local number"),
            ({"consent": ""}, "This field is required"),
            ({"website": "bot"}, "couldn’t submit"),
        ]
        for changes, message in invalid_cases:
            with self.subTest(changes=changes):
                response = self.client.post(self.book_url, {**self.details, **changes})
                self.assertContains(response, message)
        self.assertFalse(AppointmentRequest.objects.exists())

    def test_staff_can_confirm_a_request_and_cannot_reuse_its_time(self):
        self.client.post(self.book_url, self.details)
        self.client.post(self.book_url, {**self.details, "phone": "0911 234 568"})
        first, second = AppointmentRequest.objects.order_by("pk")
        staff_user = get_user_model().objects.create_superuser(
            "test-staff", password="only-used-in-this-test",
        )
        self.client.force_login(staff_user)
        confirmation = {
            "status": AppointmentRequest.Status.CONFIRMED,
            "confirmed_for_0": self.details["preferred_date"],
            "confirmed_for_1": "09:30:00",
            "_save": "Save",
        }
        first_url = reverse("admin:portfolio_appointmentrequest_change", args=[first.pk])
        second_url = reverse("admin:portfolio_appointmentrequest_change", args=[second.pk])
        response = self.client.post(first_url, confirmation)
        self.assertEqual(response.status_code, 302)
        first.refresh_from_db()
        self.assertEqual(first.status, AppointmentRequest.Status.CONFIRMED)
        response = self.client.post(second_url, confirmation)
        self.assertContains(response, "appt_distinct_confirmed_time")
        second.refresh_from_db()
        self.assertEqual(second.status, AppointmentRequest.Status.PENDING)

    def test_csrf_and_staff_protection(self):
        strict_client = Client(enforce_csrf_checks=True)
        response = strict_client.post(self.book_url, self.details)
        self.assertEqual(response.status_code, 403)
        response = strict_client.get(reverse("admin:portfolio_appointmentrequest_changelist"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)
