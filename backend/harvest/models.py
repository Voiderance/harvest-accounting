from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.db.models.functions import Trim


# Максимум для DecimalField(max_digits=12, decimal_places=2).
MAX_VALUE = Decimal("9999999999.99")


class OperationType(models.TextChoices):
    SALE = "sale", "Продажа"
    LOSS = "loss", "Потеря"


class LossReason(models.TextChoices):
    SPOILAGE = "spoilage", "Порча"
    DAMAGE = "damage", "Повреждение"
    OTHER = "other", "Другая причина"


class Crop(models.Model):
    name = models.CharField("Название культуры", max_length=120, unique=True)

    class Meta:
        ordering = ["name", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(name="") & Q(name=Trim("name")),
                name="harvest_crop_name_not_blank",
            )
        ]

    def __str__(self):
        return self.name


class StorageLocation(models.Model):
    name = models.CharField("Место хранения", max_length=120, unique=True)
    note = models.TextField("Примечание", max_length=800, blank=True, default="")

    class Meta:
        ordering = ["name", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(name="") & Q(name=Trim("name")),
                name="harvest_storage_name_not_blank",
            )
        ]

    def __str__(self):
        return self.name


class HarvestBatch(models.Model):
    crop = models.ForeignKey(Crop, on_delete=models.PROTECT, related_name="batches")
    storage = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="batches"
    )
    harvest_date = models.DateField("Дата сбора", db_index=True)
    initial_quantity = models.DecimalField("Собрано, кг", max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField("Учётная стоимость, руб./кг", max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["-harvest_date", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(initial_quantity__gt=0, initial_quantity__lte=MAX_VALUE),
                name="harvest_batch_mass_in_range",
            ),
            models.CheckConstraint(
                condition=Q(unit_cost__gte=0, unit_cost__lte=MAX_VALUE),
                name="harvest_batch_cost_in_range",
            ),
        ]

    def __str__(self):
        return f"Партия №{self.pk} от {self.harvest_date}"


class Movement(models.Model):
    batch = models.ForeignKey(HarvestBatch, on_delete=models.PROTECT, related_name="movements")
    operation_type = models.CharField("Вид операции", max_length=4, choices=OperationType)
    quantity = models.DecimalField("Масса, кг", max_digits=12, decimal_places=2)
    operation_date = models.DateField("Дата операции")
    loss_reason = models.CharField(
        "Причина потери", max_length=8, choices=LossReason, null=True, blank=True
    )
    comment = models.TextField("Комментарий", max_length=800, blank=True, default="")

    class Meta:
        ordering = ["-operation_date", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0, quantity__lte=MAX_VALUE),
                name="harvest_movement_mass_in_range",
            ),
            # Явная проверка IS NOT NULL: SQL CHECK не отклоняет результат UNKNOWN.
            models.CheckConstraint(
                condition=(
                    Q(operation_type=OperationType.SALE, loss_reason__isnull=True)
                    | Q(
                        operation_type=OperationType.LOSS,
                        loss_reason__isnull=False,
                        loss_reason__in=LossReason.values,
                    )
                ),
                name="harvest_movement_kind_reason_match",
            ),
        ]

    def __str__(self):
        return f"{self.get_operation_type_display()}: {self.quantity} кг"
