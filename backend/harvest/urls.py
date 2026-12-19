from django.urls import path

from . import views
from .models import Crop, StorageLocation

urlpatterns = [
    path("csrf/", views.csrf),
    path("crops/", views.crops),
    path("crops/<int:pk>/", views.directory_detail, {"model": Crop}),
    path("storage-locations/", views.locations),
    path("storage-locations/<int:pk>/", views.directory_detail, {"model": StorageLocation}),
    path("batches/", views.batches),
    path("batches/<int:pk>/", views.batch_detail),
    path("batches/<int:pk>/movements/", views.movement_add),
    path("movements/<int:pk>/", views.movement_delete),
    path("dashboard/", views.report, {"kind": "dashboard"}),
    path("report/", views.report, {"kind": "report"}),
    path("report/export/", views.report, {"kind": "export"}),
]
