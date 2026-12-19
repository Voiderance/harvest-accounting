"""Проверки схемы: обращаемся к ORM напрямую, без HTTP-валидации."""

from datetime import date
from decimal import Decimal

from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from .models import Crop, HarvestBatch, Movement, StorageLocation


class SchemaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.crop = Crop.objects.create(name="Картофель")
        cls.storage = StorageLocation.objects.create(name="Погреб")
        cls.batch = HarvestBatch.objects.create(
            crop=cls.crop,
            storage=cls.storage,
            harvest_date=date(2026, 9, 15),
            initial_quantity=Decimal("500.00"),
            unit_cost=Decimal("30.00"),
        )

    def movement(self, **changes):
        data = {
            "batch": self.batch,
            "operation_type": "sale",
            "operation_date": self.batch.harvest_date,
            "quantity": Decimal("0.01"),
        }
        return Movement.objects.create(**(data | changes))

    def test_directory_names_are_nonempty_and_unique(self):
        for model, existing in [(Crop, self.crop), (StorageLocation, self.storage)]:
            for name in ["", "   ", existing.name, " " + existing.name, existing.name + " "]:
                with self.subTest(model=model.__name__, name=name):
                    with self.assertRaises(IntegrityError), transaction.atomic():
                        model.objects.create(name=name)

    def test_cost_can_be_zero_but_mass_must_be_positive(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            HarvestBatch.objects.filter(pk=self.batch.pk).update(initial_quantity=0)
        with self.assertRaises(IntegrityError), transaction.atomic():
            HarvestBatch.objects.filter(pk=self.batch.pk).update(unit_cost=Decimal("-0.01"))
        HarvestBatch.objects.filter(pk=self.batch.pk).update(
            unit_cost=0, initial_quantity=Decimal("125.50")
        )
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.unit_cost, Decimal("0.00"))
        self.assertEqual(self.batch.initial_quantity, Decimal("125.50"))

    def test_operation_types_and_loss_reasons(self):
        invalid = [("loss", None), ("loss", ""), ("loss", "bad"), ("sale", "damage"), ("bad", None)]
        for kind, reason in invalid:
            with self.subTest(kind=kind, reason=reason):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.movement(operation_type=kind, loss_reason=reason)
        for reason in ["spoilage", "damage", "other"]:
            self.movement(operation_type="loss", loss_reason=reason)
        self.movement(operation_type="sale")
        self.assertEqual(self.batch.movements.count(), 4)

    def test_movement_quantity_must_be_positive(self):
        for quantity in [Decimal("0.00"), Decimal("-1.00")]:
            with self.subTest(quantity=quantity):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.movement(quantity=quantity)

    def test_referenced_records_do_not_cascade_away(self):
        movement = self.movement()
        for parent in (self.crop, self.storage, self.batch):
            with self.subTest(model=type(parent).__name__):
                with self.assertRaises(ProtectedError):
                    parent.delete()
        self.assertEqual(self.crop.batches.get(), self.batch)
        self.assertEqual(self.storage.batches.get(), self.batch)
        self.assertEqual(self.batch.movements.get(), movement)
        movement.delete()
        self.batch.delete()
        self.crop.delete()
        self.storage.delete()
        self.assertFalse(HarvestBatch.objects.exists())

    def test_sqlite_foreign_key_is_enforced(self):
        # SQLite откладывает проверку FK: check_constraints() запускает её до
        # завершения внешней транзакции TestCase. Не оставляем строку в тестовой БД.
        with self.assertRaises(IntegrityError), transaction.atomic():
            HarvestBatch.objects.filter(pk=self.batch.pk).update(storage_id=self.storage.pk + 100)
            connection.check_constraints()
