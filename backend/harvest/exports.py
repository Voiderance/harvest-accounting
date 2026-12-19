"""Выгрузка тех же строк и в том же порядке, что и в отчёте."""
import csv

from django.http import HttpResponse

COLUMNS = [
    ("id", "Номер партии"), ("crop_name", "Культура"), ("harvest_date", "Дата сбора"),
    ("storage_name", "Место хранения"), ("initial_quantity", "Собрано (кг)"),
    ("sold_quantity", "Продано (кг)"), ("lost_quantity", "Потеряно (кг)"),
    ("remaining_quantity", "Остаток (кг)"), ("loss_percent", "Потери (%)"),
    ("unit_cost", "Учётная стоимость (₽/кг)"), ("loss_cost", "Стоимость потерь (₽)"),
]


def safe_text(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def report_csv(rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="harvest-report.csv"'
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    writer.writerow([title for _, title in COLUMNS])
    for row in rows:
        values = [row["id"], safe_text(row["crop_name"]), row["harvest_date"], safe_text(row["storage_name"])]
        values.extend(row[key].replace(".", ",") for key, _ in COLUMNS[4:])
        writer.writerow(values)
    return response
