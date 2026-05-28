from django.urls import path
from .views import *

urlpatterns = [
    path('register/',register,name='register'),
    path('',login,name="login"),
    path('dash/',dashboard,name='dashboard'),
    path("pdf/<int:pk>/",view_pdf, name="view_pdf"),
    path('list_form/',list_form,name='list_form'),
    path("add/",personal_info_view, name="personal_info_add"),
     path("edit/<int:pk>/",personal_info_edit, name="personal_info_edit"),
     path("delete/<int:pk>/",personal_info_delete, name="personal_info_delete"),
    path('pdfsign/',pdfsign,name='pdfsign')
]
