"""Учёт в килограммах. Остатки вычисляются из журнала, а не хранятся отдельно."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from .models import Crop, HarvestBatch, Movement, StorageLocation
from .validation import FIELD_LABELS, MAX_ID, InputError, date_value, decimal_value, related_id, text_value

ZERO = Decimal("0")
CENT = Decimal("0.01")
REASONS = ("spoilage", "damage", "other")


def number(value):
    """JSON и CSV получают десятичное значение с двумя знаками, без float."""
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def fetch(model, pk, label, status=404):
    obj = model.objects.filter(pk=pk).first() if 1 <= pk <= MAX_ID else None
    if obj is None:
        raise InputError(f"{label}: запись не найдена.", status)
    return obj


def movement_data(obj):
    return {
        "id": obj.pk, "batch_id": obj.batch_id, "operation_type": obj.operation_type,
        "quantity": number(obj.quantity), "operation_date": obj.operation_date.isoformat(),
        "loss_reason": obj.loss_reason, "comment": obj.comment,
    }


def batch_query(filters=None):
    return (HarvestBatch.objects.filter(**(filters or {}))
            .select_related("crop", "storage").prefetch_related("movements")
            .order_by("-harvest_date", "-pk"))


def amounts(batch):
    """Один проход по движениям даёт показатели и распределение потерь по причинам."""
    sold, lost = ZERO, ZERO
    reasons = defaultdict(lambda: ZERO)
    for move in batch.movements.all():
        if move.operation_type == "sale":
            sold += move.quantity
        else:
            lost += move.quantity
            reasons[move.loss_reason] += move.quantity
    return {
        "initial_quantity": batch.initial_quantity,
        "sold_quantity": sold, "lost_quantity": lost,
        "remaining_quantity": batch.initial_quantity - sold - lost,
        "loss_cost": lost * batch.unit_cost,
    }, reasons


def with_percent(values):
    initial = values["initial_quantity"]
    percent = 100 * values["lost_quantity"] / initial if initial else ZERO
    return {**{k: number(v) for k, v in values.items()}, "loss_percent": number(percent)}


def batch_data(batch, values=None, detail=False):
    if values is None:
        values, _ = amounts(batch)
    result = {
        "id": batch.pk, "crop_id": batch.crop_id, "crop_name": batch.crop.name,
        "storage_id": batch.storage_id, "storage_name": batch.storage.name,
        "harvest_date": batch.harvest_date.isoformat(), "unit_cost": number(batch.unit_cost),
        "has_movements": bool(values["sold_quantity"] or values["lost_quantity"]),
        **with_percent(values),
    }
    if detail:
        history = sorted(batch.movements.all(), key=lambda m: (m.operation_date, m.pk), reverse=True)
        result["movements"] = [movement_data(m) for m in history]
    return result


def detail_data(pk):
    batch = batch_query().filter(pk=pk).first() if 1 <= pk <= MAX_ID else None
    if batch is None:
        raise InputError("Партия не найдена.", 404)
    return batch_data(batch, detail=True)


def summarize(filters):
    """Общая выборка для главной, отчёта и CSV: период относится к дате сбора."""
    keys = ("initial_quantity", "sold_quantity", "lost_quantity", "remaining_quantity", "loss_cost")
    totals = dict.fromkeys(keys, ZERO)
    by_crop = defaultdict(lambda: ZERO)
    by_reason = dict.fromkeys(REASONS, ZERO)
    ranked = []
    for batch in batch_query(filters):
        values, reasons = amounts(batch)
        for key in totals:
            totals[key] += values[key]
        for reason, quantity in reasons.items():
            by_reason[reason] += quantity
        by_crop[(batch.crop_id, batch.crop.name)] += values["lost_quantity"]
        # Сортируем по точной доле, а не по проценту, округлённому для показа.
        rate = Fraction(values["lost_quantity"]) / Fraction(values["initial_quantity"])
        ranked.append((-rate, batch.pk, batch_data(batch, values)))
    ranked.sort(key=lambda item: (item[0], item[1]))
    crops = sorted(by_crop, key=lambda key: (key[1].casefold(), key[0]))
    return {
        "totals": with_percent(totals), "batches": [item[2] for item in ranked],
        "loss_by_crop": [
            {"crop_id": key[0], "crop_name": key[1], "quantity": number(by_crop[key])} for key in crops
        ],
        "loss_by_reason": [{"reason": k, "quantity": number(v)} for k, v in by_reason.items()],
    }


def location_data(location, remaining):
    return {"id": location.pk, "name": location.name, "note": location.note,
            "remaining_quantity": number(remaining)}


def location_balances(filters=None):
    balances = defaultdict(lambda: ZERO)
    for batch in batch_query(filters):
        values, _ = amounts(batch)
        balances[batch.storage_id] += values["remaining_quantity"]
    return balances


def directory_write(model, data, obj=None):
    """Названия сравниваются и для кириллицы: SQLite NOCASE этого не делает."""
    obj = obj or model()
    if "name" in data:
        name = text_value(data["name"], "Название", model._meta.get_field("name").max_length, required=True)
        others = model.objects.exclude(pk=obj.pk).values_list("name", flat=True)
        if any(other.casefold() == name.casefold() for other in others):
            raise InputError("Такое название уже существует.", 409)
        obj.name = name
    if "note" in data:
        obj.note = text_value(data["note"], "Примечание", model._meta.get_field("note").max_length)
    obj.save()
    if model is Crop:
        return {"id": obj.pk, "name": obj.name}
    return location_data(obj, location_balances({"storage_id": obj.pk})[obj.pk])


def write_batch(data, batch=None):
    batch = batch or HarvestBatch()
    if batch.pk and batch.movements.exists():
        raise InputError("У партии есть операции. Изменять её нельзя.", 409)
    if "crop_id" in data:
        batch.crop = fetch(Crop, related_id(data["crop_id"], "Культура"), "Культура", 400)
    if "storage_id" in data:
        batch.storage = fetch(StorageLocation, related_id(data["storage_id"], "Место хранения"), "Место хранения", 400)
    if "harvest_date" in data:
        batch.harvest_date = date_value(data["harvest_date"], "Дата сбора")
    for field in ("initial_quantity", "unit_cost"):
        if field in data:
            setattr(batch, field, decimal_value(data[field], FIELD_LABELS[field], allow_zero=field == "unit_cost"))
    batch.save()
    return batch_data(batch)


def add_movement(batch, data):
    """Вызывается внутри той же транзакции IMMEDIATE, что и выборка партии."""
    kind = data["operation_type"]
    if kind not in ("sale", "loss"):
        raise InputError("Выберите продажу или потерю.")
    reason = data.get("loss_reason")
    if kind == "sale" and reason not in (None, ""):
        raise InputError("При продаже причина потери не указывается.")
    if kind == "loss" and reason not in REASONS:
        raise InputError("Выберите причину потери: порча, повреждение или другая.")
    when = date_value(data["operation_date"], "Дата операции")
    if when < batch.harvest_date:
        raise InputError("Дата операции не может быть раньше даты сбора.")
    quantity = decimal_value(data["quantity"], "Масса операции")
    used = sum(batch.movements.values_list("quantity", flat=True), ZERO)
    remaining = batch.initial_quantity - used
    if quantity > remaining:
        raise InputError(f"Недостаточно продукции. Остаток партии: {number(remaining)} кг.", 409)
    comment = text_value(data.get("comment", ""), "Комментарий", Movement._meta.get_field("comment").max_length)
    return movement_data(Movement.objects.create(
        batch=batch, operation_type=kind, quantity=quantity, operation_date=when,
        loss_reason=reason if kind == "loss" else None, comment=comment,
    ))
