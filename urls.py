from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from core.views import api
urlpatterns=[path('api/login/',obtain_auth_token),path('api/<str:action>/',api)]
