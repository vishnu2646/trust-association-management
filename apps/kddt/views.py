from django.shortcuts import render
from rest_framework.views import APIView

# Create your views here.
class KddtDashboard(APIView):
    template_name = "kddt/dashboard.html"
