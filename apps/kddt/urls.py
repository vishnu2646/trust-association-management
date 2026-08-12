from django.urls import path
from . import views as KDDTViews

urlpatterns = [
    path('trust/dashboard', KDDTViews.KddtDashboard.as_view(), name="trust-dashboard")
]
