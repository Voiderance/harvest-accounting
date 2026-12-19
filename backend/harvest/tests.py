"""Функциональные тесты JSON API и конкурентной записи в SQLite."""
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from io import StringIO
from threading import Barrier

from django.db import connections
from django.test import Client, TestCase, TransactionTestCase

from .models import Crop, HarvestBatch, Movement, StorageLocation


def write(client, method, url, data, **headers):
    return getattr(client, method)(url, data, content_type="application/json", **headers)


class HarvestApiTests(TestCase):
    def setUp(self):
        self.crop = Crop.objects.create(name="Картофель")
        self.storage = StorageLocation.objects.create(name="Погреб")

    def batch_payload(self, **changes):
        return {
            "crop_id": self.crop.pk, "storage_id": self.storage.pk, "harvest_date": "2026-09-10",
            "initial_quantity": "500.00", "unit_cost": "30.00", **changes,
        }

    def new_batch(self, **changes):
        response = write(self.client, "post", "/api/batches/", self.batch_payload(**changes))
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()["id"]

    def move(self, batch, kind, quantity, **changes):
        fields = {"operation_type": kind, "quantity": quantity, "operation_date": "2026-10-12"}
        if kind == "loss":
            fields["loss_reason"] = "spoilage"
        return write(self.client, "post", f"/api/batches/{batch}/movements/", {**fields, **changes})

    def test_document_example_and_storage_balance(self):
        pk = self.new_batch()
        self.assertEqual(self.move(pk, "sale", "200.00").status_code, 201)
        loss = self.move(pk, "loss", "15.00", comment="Осмотр")
        self.assertEqual(loss.status_code, 201, loss.content)
        details = self.client.get(f"/api/batches/{pk}/").json()
        self.assertTrue(details["has_movements"])
        self.assertEqual(len(details["movements"]), 2)
        self.assertEqual(details["movements"][0]["comment"], "Осмотр")
        for key, value in {
            "initial_quantity": "500.00", "sold_quantity": "200.00", "lost_quantity": "15.00",
            "remaining_quantity": "285.00", "loss_percent": "3.00", "loss_cost": "450.00",
        }.items():
            self.assertEqual(details[key], value)
        locations = self.client.get("/api/storage-locations/").json()["storage_locations"]
        self.assertEqual(locations[0]["remaining_quantity"], "285.00")
        self.assertEqual(self.client.delete(f"/api/movements/{loss.json()['id']}/").status_code, 204)
        details = self.client.get(f"/api/batches/{pk}/").json()
        self.assertEqual((details["remaining_quantity"], details["loss_cost"]), ("300.00", "0.00"))

    def test_reports_sorting_filters_and_csv_share_same_selection(self):
        low = self.new_batch()
        high = self.new_batch(harvest_date="2026-09-15")
        small = self.new_batch(initial_quantity="100", harvest_date="2026-09-30")
        another = StorageLocation.objects.create(name="Склад")
        excluded = self.new_batch(harvest_date="2026-10-01", storage_id=another.pk)
        for pk, quantity in [(low, "15.00"), (high, "40.00"), (small, "8.00"), (excluded, "10.00")]:
            # Все операции октября входят в отчёт по сентябрьскому сбору этих партий.
            self.assertEqual(self.move(pk, "loss", quantity).status_code, 201)
        params = dict(harvest_date_from="2026-09-10", harvest_date_to="2026-09-30",
                      crop_id=self.crop.pk, storage_id=self.storage.pk)
        with self.assertNumQueries(2):  # JOIN справочников + одна выборка операций для всех партий.
            report = self.client.get("/api/report/", params).json()
        dashboard = self.client.get("/api/dashboard/", params).json()
        self.assertEqual(dashboard["totals"], report["totals"])
        self.assertEqual(report["totals"]["loss_percent"], "5.73")  # 63 / 1100, не среднее процентов
        self.assertEqual(report["totals"]["loss_cost"], "1890.00")
        self.assertEqual(dashboard["loss_by_crop"][0]["quantity"], "63.00")
        self.assertEqual(dashboard["loss_by_reason"], report["loss_by_reason"])
        self.assertEqual({r["reason"]: r["quantity"] for r in report["loss_by_reason"]},
                         {"spoilage": "63.00", "damage": "0.00", "other": "0.00"})
        self.assertEqual([r["id"] for r in report["batches"]], [high, small, low])
        response = self.client.get("/api/report/export/", params)
        self.assertTrue(response.content.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("attachment", response["Content-Disposition"])
        rows = list(csv.reader(StringIO(response.content.decode("utf-8-sig")), delimiter=";"))
        self.assertEqual(len(rows[0]), 11)
        self.assertEqual([int(row[0]) for row in rows[1:]], [high, small, low])
        self.assertEqual(rows[1][1:], ["Картофель", "2026-09-15", "Погреб", "500,00", "0,00",
                                      "40,00", "460,00", "8,00", "30,00", "1200,00"])
        self.assertEqual(len(self.client.get("/api/batches/", {"storage_id": another.pk}).json()["batches"]), 1)

    def test_empty_and_invalid_filters(self):
        empty = self.client.get("/api/report/").json()
        self.assertEqual(empty["batches"], [])
        self.assertEqual(set(empty["totals"].values()), {"0.00"})
        raw = self.client.get("/api/report/export/").content
        self.assertEqual(len(list(csv.reader(StringIO(raw.decode("utf-8-sig")), delimiter=";"))), 1)
        for params in [{"crop_id": "abc"}, {"storage_id": "0"}, {"harvest_date_from": "2026-02-31"},
                       {"harvest_date_from": "2026-10-01", "harvest_date_to": "2026-08-01"}]:
            for path in ("/api/batches/", "/api/report/", "/api/report/export/", "/api/dashboard/"):
                with self.subTest(path=path, params=params):
                    self.assertEqual(self.client.get(path, params).status_code, 400)

    def test_decimal_money_precision_and_csv_text(self):
        write(self.client, "patch", f"/api/crops/{self.crop.pk}/", {"name": '=Тест;"А"'})
        write(self.client, "patch", f"/api/storage-locations/{self.storage.pk}/", {"name": "@Склад"})
        for _ in range(2):
            pk = self.new_batch(initial_quantity="0.03", unit_cost="0.50")
            self.assertEqual(self.move(pk, "loss", "0.01", loss_reason="other").status_code, 201)
        report = self.client.get("/api/report/").json()
        self.assertEqual(report["batches"][0]["loss_cost"], "0.01")  # 0.005 ₽ округлено для строки
        self.assertEqual(report["totals"]["loss_cost"], "0.01")    # сумма двух точных значений
        self.assertEqual(report["totals"]["remaining_quantity"], "0.04")
        self.assertEqual(report["totals"]["loss_percent"], "33.33")
        raw = self.client.get("/api/report/export/").content.decode("utf-8-sig")
        row = list(csv.reader(StringIO(raw), delimiter=";"))[1]
        self.assertEqual((row[1], row[3]), ("'=Тест;\"А\"", "'@Склад"))

    def test_batch_crud_and_protection(self):
        pk = self.new_batch()
        path = f"/api/batches/{pk}/"
        self.assertEqual(write(self.client, "patch", path, {"unit_cost": "0"}).json()["unit_cost"], "0.00")
        move = self.move(pk, "loss", "1.20", loss_reason="damage").json()
        self.assertEqual(write(self.client, "patch", path, {"initial_quantity": "1"}).status_code, 409)
        self.assertEqual(write(self.client, "patch", path, {"unit_cost": "90"}).status_code, 409)
        self.assertEqual(self.client.delete(path).status_code, 409)
        self.assertEqual(self.client.delete(f"/api/crops/{self.crop.pk}/").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/storage-locations/{self.storage.pk}/").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/movements/{move['id']}/").status_code, 204)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.delete(f"/api/crops/{self.crop.pk}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/storage-locations/{self.storage.pk}/").status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_dictionary_validation(self):
        for url, name in [("/api/crops/", " КАРТОФЕЛЬ "), ("/api/storage-locations/", " ПОГРЕБ ")]:
            self.assertEqual(write(self.client, "post", url, {"name": name}).status_code, 409)
            self.assertEqual(write(self.client, "post", url, {"name": "  "}).status_code, 400)
            obj = write(self.client, "post", url, {"name": " Новая запись "}).json()
            self.assertEqual(obj["name"], "Новая запись")
            self.assertEqual(write(self.client, "patch", f"{url}{obj['id']}/", {"name": "Другая запись"}).status_code, 200)
        self.assertEqual(write(self.client, "post", "/api/crops/", {"name": "a" * 121}).status_code, 400)
        self.assertEqual(self.client.get("/api/crops/").status_code, 200)

    def test_batch_validation(self):
        for change in [{"crop_id": True}, {"crop_id": 100000}, {"storage_id": 0}, {"storage_id": 100000},
                       {"unit_cost": "-0.01"}, {"unit_cost": "NaN"}, {"initial_quantity": "0"},
                       {"initial_quantity": "-0.01"}, {"initial_quantity": "1.001"},
                       {"initial_quantity": "10000000000.00"}, {"harvest_date": "2026-13-01"},
                       {"initial_quantity": 1.2}]:
            with self.subTest(change=change):
                response = write(self.client, "post", "/api/batches/", self.batch_payload(**change))
                self.assertEqual(response.status_code, 400, response.content)
        self.assertFalse(HarvestBatch.objects.exists())

    def test_rejected_movements_do_not_affect_balance(self):
        pk = self.new_batch(initial_quantity="10")
        self.assertEqual(self.move(pk, "sale", "9.90").status_code, 201)
        for kind, amount, fields, status in [
            ("sale", "0.11", {}, 409), ("loss", "0.11", {}, 409), ("sale", "0", {}, 400),
            ("sale", "0.01", {"operation_date": "2026-09-09"}, 400),
            ("sale", "0.01", {"loss_reason": "damage"}, 400),
            ("loss", "0.01", {"loss_reason": None}, 400), ("loss", "0.01", {"loss_reason": "bad"}, 400),
        ]:
            with self.subTest(kind=kind, amount=amount, fields=fields):
                self.assertEqual(self.move(pk, kind, amount, **fields).status_code, status)
        self.assertEqual(self.move(9987, "sale", "1.00").status_code, 404)
        details = self.client.get(f"/api/batches/{pk}/").json()
        self.assertEqual((details["remaining_quantity"], len(details["movements"])), ("0.10", 1))
        self.assertEqual(self.move(pk, "sale", "0.10").status_code, 201)
        self.assertEqual(self.client.get(f"/api/batches/{pk}/").json()["remaining_quantity"], "0.00")

    def test_csrf_and_input_protocol(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(write(client, "post", "/api/crops/", {"name": "Тыква"}).status_code, 403)
        response = client.get("/api/csrf/")
        self.assertIn("csrftoken", response.cookies)
        headers = {"HTTP_X_CSRFTOKEN": response.json()["csrf_token"], "HTTP_ORIGIN": "http://127.0.0.1:5173"}
        self.assertEqual(write(client, "post", "/api/crops/", {"name": "Тыква"}, **headers).status_code, 201)
        self.assertEqual(self.client.post("/api/crops/", b"{", content_type="application/json").status_code, 400)
        self.assertEqual(self.client.post("/api/crops/", b"a", content_type="text/plain").status_code, 415)
        self.assertEqual(self.client.put("/api/crops/").status_code, 405)


class ConcurrentMovementTest(TransactionTestCase):
    def test_only_one_of_two_writers_can_spend_last_kilogram(self):
        batch = HarvestBatch.objects.create(
            crop=Crop.objects.create(name="Рожь"), storage=StorageLocation.objects.create(name="Склад"),
            harvest_date=date(2026, 9, 10), initial_quantity=Decimal("1"), unit_cost=Decimal("1"),
        )
        barrier = Barrier(2)

        def spend(_):
            try:
                barrier.wait(timeout=5)
                response = write(Client(), "post", f"/api/batches/{batch.pk}/movements/", {
                    "operation_type": "sale", "quantity": "1.00", "operation_date": "2026-09-10",
                })
                return response.status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(spend, range(2))), [201, 409])
        self.assertEqual(Movement.objects.filter(batch=batch).count(), 1)
