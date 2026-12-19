"""JSON API. Каждая запись, включая проверку зависимостей, выполняется атомарно."""
from functools import wraps

from django.db import IntegrityError, OperationalError, transaction
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache

from . import services
from .exports import report_csv
from .models import Crop, HarvestBatch, Movement, StorageLocation
from .validation import InputError, batch_filters, payload


def reply(data, status=200):
    return JsonResponse(data, status=status, json_dumps_params={"ensure_ascii": False})


def failure(message, status):
    return reply({"error": message}, status)


def not_found(request, exception):
    return failure("Страница не найдена.", 404)


def server_error(request):
    return failure("Внутренняя ошибка сервера.", 500)


def csrf_failure(request, reason=""):
    return failure("Проверка запроса не пройдена. Обновите страницу и повторите действие.", 403)


def endpoint(*methods):
    def decorate(view):
        @never_cache
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method not in methods:
                response = failure("Метод запроса не поддерживается.", 405)
                response["Allow"] = ", ".join(methods)
                return response
            try:
                if request.method == "GET":
                    return view(request, *args, **kwargs)
                with transaction.atomic():
                    return view(request, *args, **kwargs)
            except InputError as exc:
                return failure(str(exc), exc.status)
            except ProtectedError:
                return failure("Запись уже используется. Сначала удалите связанные записи.", 409)
            except IntegrityError:
                return failure("Данные противоречат ограничениям учёта. Проверьте поля.", 409)
            except OperationalError:
                return failure("База данных недоступна или занята. Повторите позже.", 503)
        return wrapper
    return decorate


@endpoint("GET")
def csrf(request):
    return reply({"csrf_token": get_token(request)})


@endpoint("GET", "POST")
def crops(request):
    if request.method == "GET":
        return reply({"crops": list(Crop.objects.order_by("name", "pk").values("id", "name"))})
    data = payload(request, ("name",), required=("name",))
    return reply(services.directory_write(Crop, data), 201)


@endpoint("GET", "POST")
def locations(request):
    if request.method == "GET":
        balances = services.location_balances()
        return reply({"storage_locations": [
            services.location_data(obj, balances[obj.pk])
            for obj in StorageLocation.objects.order_by("name", "pk")
        ]})
    data = payload(request, ("name", "note"), required=("name",))
    return reply(services.directory_write(StorageLocation, data), 201)


@endpoint("PATCH", "DELETE")
def directory_detail(request, pk, model):
    label = "Культура" if model is Crop else "Место хранения"
    obj = services.fetch(model, pk, label)
    if request.method == "DELETE":
        if obj.batches.exists():
            raise InputError(f"{label} используется в партиях. Удаление невозможно.", 409)
        obj.delete()
        return HttpResponse(status=204)
    fields = ("name",) if model is Crop else ("name", "note")
    return reply(services.directory_write(model, payload(request, fields), obj))


BATCH_FIELDS = ("crop_id", "storage_id", "harvest_date", "initial_quantity", "unit_cost")


@endpoint("GET", "POST")
def batches(request):
    if request.method == "GET":
        result = services.batch_query(batch_filters(request.GET))
        return reply({"batches": [services.batch_data(obj) for obj in result]})
    return reply(services.write_batch(payload(request, BATCH_FIELDS, BATCH_FIELDS)), 201)


@endpoint("GET", "PATCH", "DELETE")
def batch_detail(request, pk):
    if request.method == "GET":
        return reply(services.detail_data(pk))
    obj = services.fetch(HarvestBatch, pk, "Партия")
    if request.method == "DELETE":
        if obj.movements.exists():
            raise InputError("У партии есть операции. Удалять её нельзя.", 409)
        obj.delete()
        return HttpResponse(status=204)
    return reply(services.write_batch(payload(request, BATCH_FIELDS), obj))


@endpoint("POST")
def movement_add(request, pk):
    fields = ("operation_type", "quantity", "operation_date")
    batch = services.fetch(HarvestBatch, pk, "Партия")
    data = payload(request, (*fields, "loss_reason", "comment"), fields)
    return reply(services.add_movement(batch, data), 201)


@endpoint("DELETE")
def movement_delete(request, pk):
    services.fetch(Movement, pk, "Операция").delete()
    return HttpResponse(status=204)


@endpoint("GET")
def report(request, kind):
    result = services.summarize(batch_filters(request.GET))
    if kind == "export":
        return report_csv(result["batches"])
    fields = ("totals", "loss_by_reason", "batches" if kind == "report" else "loss_by_crop")
    return reply({key: result[key] for key in fields})
