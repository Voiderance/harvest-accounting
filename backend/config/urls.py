from django.urls import include, path

urlpatterns = [path("api/", include("harvest.urls"))]
handler404 = "harvest.views.not_found"
handler500 = "harvest.views.server_error"
