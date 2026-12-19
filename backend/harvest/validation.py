"""Проверки входного JSON и фильтров; пользователю возвращаются сообщения на русском."""
import json
import re
from datetime import date
from decimal import Decimal

from django.core.exceptions import RequestDataTooBig

MAX_ID = 2**63 - 1
QUANTITY_FORMAT = re.compile(r"-?[0-9]{1,10}(?:\.[0-9]{1,2})?")
DATE_FORMAT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
FIELD_LABELS = {
    "name": "Название", "note": "Примечание", "crop_id": "Культура",
    "storage_id": "Место хранения", "harvest_date": "Дата сбора",
    "initial_quantity": "Первоначальная масса", "unit_cost": "Учётная стоимость",
    "operation_type": "Тип операции", "quantity": "Масса операции",
    "operation_date": "Дата операции", "loss_reason": "Причина потери", "comment": "Комментарий",
}


class InputError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def payload(request, allowed, required=()):
    if request.content_type != "application/json":
        raise InputError("Ожидается запрос в формате JSON.", 415)
    try:
        data = json.loads(request.body.decode("utf-8"))
    except RequestDataTooBig as exc:
        raise InputError("Запрос слишком большой.", 413) from exc
    except (ValueError, RecursionError) as exc:
        raise InputError("Не удалось прочитать JSON.") from exc
    if not isinstance(data, dict):
        raise InputError("Тело запроса должно быть объектом JSON.")
    if data.keys() - set(allowed):
        raise InputError("Запрос содержит неизвестные поля.")
    for key in required:
        if key not in data:
            raise InputError(f"Заполните поле «{FIELD_LABELS[key]}».")
    if not data:
        raise InputError("Не указаны поля для изменения.")
    return data


def text_value(value, label, max_length, required=False):
    if not isinstance(value, str):
        raise InputError(f"Поле «{label}» должно быть текстом.")
    value = value.strip()
    if required and not value:
        raise InputError(f"Заполните поле «{label}».")
    if len(value) > max_length:
        raise InputError(f"Поле «{label}»: не больше {max_length} символов.")
    if any(ord(c) < 32 and c not in "\r\n\t" or 0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise InputError(f"Поле «{label}» содержит недопустимые символы.")
    return value


def decimal_value(value, label, *, allow_zero=False):
    if not isinstance(value, str) or not QUANTITY_FORMAT.fullmatch(value):
        raise InputError(f"Поле «{label}»: введите число, до 10 цифр до точки и до 2 после.")
    number = Decimal(value)
    if number < 0 or (number == 0 and not allow_zero):
        rule = "неотрицательным" if allow_zero else "больше нуля"
        raise InputError(f"Поле «{label}» должно быть {rule}.")
    return number.copy_abs()  # В том числе нормализует запись «-0.00».


def date_value(value, label):
    if isinstance(value, str) and DATE_FORMAT.fullmatch(value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise InputError(f"Поле «{label}»: укажите дату в формате ГГГГ-ММ-ДД.")


def related_id(value, label):
    if type(value) is not int or not 1 <= value <= MAX_ID:
        raise InputError(f"Выберите значение поля «{label}».")
    return value


def batch_filters(params):
    allowed = {"crop_id", "storage_id", "harvest_date_from", "harvest_date_to"}
    if set(params) - allowed:
        raise InputError("Неизвестный параметр фильтра.")
    filters = {}
    for key in ("crop_id", "storage_id"):
        raw = params.get(key)
        if raw:
            if not re.fullmatch(r"[0-9]{1,19}", raw):
                raise InputError(f"Неверный фильтр «{FIELD_LABELS[key]}».")
            filters[key] = related_id(int(raw), FIELD_LABELS[key])
    for key, lookup, label in [
        ("harvest_date_from", "harvest_date__gte", "Дата сбора с"),
        ("harvest_date_to", "harvest_date__lte", "Дата сбора по"),
    ]:
        if params.get(key):
            filters[lookup] = date_value(params[key], label)
    if filters.get("harvest_date__gte", date.min) > filters.get("harvest_date__lte", date.max):
        raise InputError("Начало периода не может быть позже его окончания.")
    return filters
