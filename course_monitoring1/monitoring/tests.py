from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from .models import Device

@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class DeviceTests(TestCase):
    def setUp(self):
        self.device = Device.objects.create(name="Принтер стіл", serial="V18-A")
        Device.objects.create(name="Принтер шафа", serial="V18-B")
        Device.objects.create(name="Офіс", serial="V18-C")

    def test_pages_and_methods(self):
        self.assertEqual(self.client.get(reverse("monitoring:index")).status_code, 200)
        detail = reverse("monitoring:detail", args=[self.device.pk])
        self.assertContains(self.client.get(detail), "V18-A")
        self.assertEqual(self.client.get(reverse("monitoring:detail", args=[999999])).status_code, 404)
        self.assertEqual(self.client.post(detail).status_code, 405)
        self.assertEqual(self.client.post(reverse("monitoring:index")).status_code, 405)

    def test_search(self):
        for q, expected in [("Принтер", ["V18-A", "V18-B"]), ("", ["V18-A", "V18-B", "V18-C"]), ("неіснуючий-зразок", [])]:
            response = self.client.get(reverse("monitoring:index"), {"q": q})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(list(response.context["devices"].values_list("serial", flat=True)), expected)
        self.assertEqual(Device.objects.count(), 3)

    def test_empty(self):
        Device.objects.all().delete()
        self.assertContains(self.client.get(reverse("monitoring:index")), "Пристроїв немає")

    def test_unique_serial(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Device.objects.create(name="Дублікат", serial="V18-A")
        self.assertEqual(Device.objects.count(), 3)

    def test_admin_access(self):
        user = get_user_model().objects.create_user(username="viewer")
        self.client.force_login(user)
        self.assertRedirects(self.client.get(reverse("admin:index")), "/admin/login/?next=/admin/")
        admin = get_user_model().objects.create_superuser(username="labadmin")
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("admin:monitoring_device_changelist")).status_code, 200)

from decimal import Decimal
from datetime import datetime, timezone
from django.test import Client, SimpleTestCase
from django.db.models import Avg, Count
from django.db.models.deletion import ProtectedError
from .models import Measurement

class MeanExample(SimpleTestCase):
    def test_expected_mean(self):
        values = [Decimal("20.00"), Decimal("30.00")]
        self.assertEqual(sum(values) / len(values), Decimal("25.00"))

class MeasurementTests(TestCase):
    def setUp(self):
        self.a = get_user_model().objects.create_user(username="a", is_staff=True)
        self.b = get_user_model().objects.create_user(username="b", is_staff=True)
        self.device = Device.objects.create(name="Принтер стіл", serial="V18-A", owner=self.a)
        self.other = Device.objects.create(name="Принтер шафа", serial="V18-B", owner=self.b)
        self.empty = Device.objects.create(name="Офіс", serial="V18-C")
        self.url = reverse("monitoring:measurement_create")
        self.detail = reverse("monitoring:detail", args=[self.device.pk])
        self.data = {"device": self.device.pk, "temperature": "43.00", "measured_at": "2026-10-18T12:00"}
        self.client.force_login(self.a)

    def reject(self, response, count, field="device"):
        self.assertEqual(response.status_code, 200)
        self.assertIn(field, response.context["form"].errors)
        self.assertEqual(Measurement.objects.count(), count)

    def test_owner_and_other_user(self):
        count = Measurement.objects.count()
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, self.detail)
        self.assertEqual(Measurement.objects.count(), count + 1)
        self.assertEqual(self.device.measurements.count(), 1)
        self.client.force_login(self.b)
        self.reject(self.client.post(self.url, self.data), count + 1)
        self.assertEqual(self.device.measurements.count(), 1)

    def test_unowned_and_unknown(self):
        for pk in [self.empty.pk, 999999]:
            self.reject(self.client.post(self.url, dict(self.data, device=pk)), 0)

    def test_get_only_owned(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["form"].fields["device"].queryset), [self.device])
        self.assertEqual(Measurement.objects.count(), 0)

    def test_empty_post(self):
        response = self.client.post(self.url, {})
        self.reject(response, 0)
        self.assertTrue(response.context["form"].is_bound)
        self.assertEqual(set(response.context["form"].errors), {"device", "temperature", "measured_at"})

    def test_anonymous(self):
        self.client.logout()
        for response in [self.client.get(self.url), self.client.post(self.url, self.data)]:
            self.assertEqual(response.status_code, 302)
            self.assertIn("/admin/login/", response.url)
        self.assertEqual(Measurement.objects.count(), 0)

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.a)
        self.assertEqual(client.post(self.url, self.data).status_code, 403)
        self.assertEqual(Measurement.objects.count(), 0)
        client.get(self.url)
        token = client.cookies["csrftoken"].value
        response = client.post(self.url, self.data, HTTP_X_CSRFTOKEN=token)
        self.assertRedirects(response, self.detail)
        self.assertEqual(Measurement.objects.count(), 1)
        self.reject(client.post(self.url, dict(self.data, device=self.other.pk), HTTP_X_CSRFTOKEN=token), 1)

    def test_invalid_temperature(self):
        self.reject(self.client.post(self.url, dict(self.data, temperature="151")), 0, "temperature")

    def test_boundaries(self):
        for value in ["-80", "150"]:
            self.assertRedirects(self.client.post(self.url, dict(self.data, temperature=value)), self.detail)
        self.assertEqual(set(self.device.measurements.values_list("temperature", flat=True)), {Decimal("-80"), Decimal("150")})

    def test_put(self):
        self.assertEqual(self.client.put(self.url).status_code, 405)
        self.assertEqual(Measurement.objects.count(), 0)

    def make_measurement(self, value, hour=8):
        return Measurement.objects.create(device=self.device, temperature=Decimal(value), measured_at=datetime(2026, 10, 18, hour, tzinfo=timezone.utc))

    def test_sorting(self):
        first = self.make_measurement("32", 8)
        second = self.make_measurement("43", 9)
        response = self.client.get(self.detail)
        self.assertEqual(list(response.context["measurements"]), [second, first])

    def test_threshold_positive(self):
        self.make_measurement("43")
        self.assertContains(self.client.get(self.detail), "Перевищення порога")

    def test_threshold_negative(self):
        self.make_measurement("42")
        self.make_measurement("41")
        self.assertNotContains(self.client.get(self.detail), "Перевищення порога")

    def test_aggregation_and_protection(self):
        for value in ["32", "34", "33", "43", "35"]:
            self.make_measurement(value)
        rows = {d.serial: d for d in Device.objects.annotate(n=Count("measurements"), mean=Avg("measurements__temperature"))}
        self.assertEqual(rows["V18-A"].n, 5)
        self.assertEqual(rows["V18-A"].mean, Decimal("35.4"))
        self.assertEqual(rows["V18-C"].n, 0)
        self.assertIsNone(rows["V18-C"].mean)
        self.assertContains(self.client.get(reverse("monitoring:detail", args=[self.empty.pk])), "немає даних")
        with self.assertRaises(ProtectedError):
            self.device.delete()
        self.assertEqual(Measurement.objects.count(), 5)
        with self.assertRaises(ProtectedError):
            self.a.delete()

    def test_database_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_measurement("151")
        self.assertEqual(Measurement.objects.count(), 0)

    def test_profile_aggregates(self):
        import json
        from pathlib import Path
        from django.conf import settings
        profile = json.loads((Path(settings.BASE_DIR) / "profile18.json").read_text(encoding="utf-8"))
        for row in profile["measurements"]:
            Measurement.objects.create(device=Device.objects.get(serial=row["serial"]), temperature=Decimal(row["temperature"]), measured_at=datetime.fromisoformat(row["measured_at"]))
        self.assertEqual(Measurement.objects.count(), 10)
        self.assertEqual(Measurement.objects.aggregate(mean=Avg("temperature"))["mean"], Decimal("37.5"))
        self.assertEqual(Measurement.objects.filter(temperature__gt=42).count(), 2)
