"""Небольшой воспроизводимый набор данных для знакомства с приложением."""
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from harvest.models import Crop, HarvestBatch, StorageLocation
from harvest.services import add_movement


# Культура, склад, дата сбора, масса, стоимость и операции: дни после сбора,
# тип, масса и причина потери. Есть свежие, частично и полностью выбывшие партии.
BATCHES = (
    ("Пшеница", 0, "07-18", "12500", "18.50", ((3, "sale", "8000", None), (6, "loss", "125", "damage"))),
    ("Пшеница", 0, "08-03", "9800", "19.00", ((5, "sale", "4500", None), (12, "loss", "98", "other"))),
    ("Ячмень", 1, "07-25", "7600", "16.80", ((4, "sale", "7500", None), (7, "loss", "100", "damage"))),
    ("Ячмень", 1, "08-12", "8400", "17.20", ((8, "sale", "3200", None), (14, "loss", "84", "spoilage"))),
    ("Картофель", 2, "09-05", "6500", "28.00", ((3, "sale", "2500", None), (18, "loss", "195", "spoilage"), (20, "loss", "65", "damage"))),
    ("Картофель", 2, "09-22", "7200", "29.50", ((4, "sale", "1800", None), (16, "loss", "144", "spoilage"))),
    ("Морковь", 3, "09-10", "3200", "34.00", ((2, "sale", "1400", None), (11, "loss", "96", "damage"))),
    ("Морковь", 3, "10-02", "2800", "35.00", ()),
    ("Капуста", 3, "09-15", "4800", "22.00", ((4, "sale", "2100", None), (13, "loss", "240", "spoilage"), (18, "loss", "48", "other"))),
    ("Капуста", 3, "10-08", "3600", "23.50", ()),
    ("Подсолнечник", 1, "09-28", "5400", "42.00", ((6, "sale", "5400", None),)),
    ("Подсолнечник", 1, "10-14", "6100", "43.00", ((5, "sale", "2000", None), (9, "loss", "61", "other"))),
)
STORAGES = (
    ("Зерносклад № 1", "Тестовые данные. Сухое хранение зерна пшеницы."),
    ("Зерносклад № 2", "Тестовые данные. Ячмень и подсолнечник хранятся в отдельных секциях."),
    ("Картофелехранилище", "Тестовые данные. Вентилируемое хранение картофеля."),
    ("Овощехранилище", "Тестовые данные. Отдельные секции для моркови и капусты."),
)


class Command(BaseCommand):
    help = "Добавить тестовый урожай сезона 2026 года без очистки БД и дублей."

    @transaction.atomic
    def handle(self, *args, **options):
        crops = {}
        for name in dict.fromkeys(row[0] for row in BATCHES):
            crops[name] = next((c for c in Crop.objects.all() if c.name.casefold() == name.casefold()), None)
            if crops[name] is None:
                crops[name] = Crop.objects.create(name=name)
        storages = []
        for name, note in STORAGES:
            location = next((s for s in StorageLocation.objects.all() if s.name.casefold() == name.casefold()), None)
            storages.append(location or StorageLocation.objects.create(name=name, note=note))

        created_batches = created_movements = 0
        for crop, storage, day, quantity, cost, movements in BATCHES:
            batch, created = HarvestBatch.objects.get_or_create(
                crop=crops[crop], storage=storages[storage],
                harvest_date=date.fromisoformat("2026-" + day),
                initial_quantity=Decimal(quantity), unit_cost=Decimal(cost),
            )
            # Не восстанавливаем удалённые операции и не меняем существующие партии.
            if not created:
                continue
            created_batches += 1
            for offset, kind, mass, reason in movements:
                add_movement(batch, {
                    "operation_type": kind, "quantity": mass, "loss_reason": reason,
                    "operation_date": (batch.harvest_date + timedelta(days=offset)).isoformat(),
                    "comment": "Тестовые данные: " + ("отгрузка покупателю" if kind == "sale" else "списание при хранении и сортировке"),
                })
                created_movements += 1
        self.stdout.write(self.style.SUCCESS(
            f"Добавлено партий: {created_batches}; операций: {created_movements}. "
            "Существующие записи сохранены."
        ))
