from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .models import Crop, HarvestBatch, Movement, StorageLocation
from .services import amounts, batch_query, summarize


class SeedDemoTests(TestCase):
    def seed(self):
        call_command("seed_demo", stdout=StringIO())

    def test_seed_is_repeatable_and_keeps_user_records(self):
        crop = Crop.objects.create(name="Гречиха")
        storage = StorageLocation.objects.create(name="Мой склад", note="Моё примечание")
        batch = HarvestBatch.objects.create(
            crop=crop, storage=storage, harvest_date="2026-06-01",
            initial_quantity="100", unit_cost="20",
        )
        self.seed()
        counts = (Crop.objects.count(), StorageLocation.objects.count(), HarvestBatch.objects.count(), Movement.objects.count())
        self.seed()
        self.assertEqual(counts, (7, 5, 13, 21))
        self.assertEqual(counts, (Crop.objects.count(), StorageLocation.objects.count(), HarvestBatch.objects.count(), Movement.objects.count()))
        batch.refresh_from_db()
        storage.refresh_from_db()
        self.assertEqual(batch.initial_quantity, 100)
        self.assertEqual(storage.note, "Моё примечание")

    def test_demo_covers_loss_reasons_and_valid_balances(self):
        self.seed()
        self.assertEqual(set(Movement.objects.filter(operation_type="loss").values_list("loss_reason", flat=True)), {"spoilage", "damage", "other"})
        self.assertEqual(HarvestBatch.objects.filter(movements__isnull=True).count(), 2)
        for batch in batch_query():
            values, _ = amounts(batch)
            self.assertGreaterEqual(values["remaining_quantity"], 0)
            self.assertTrue(all(m.operation_date >= batch.harvest_date for m in batch.movements.all()))
        totals = summarize({})["totals"]
        self.assertEqual(totals["initial_quantity"], "77900.00")
        self.assertEqual(totals["lost_quantity"], "1256.00")
