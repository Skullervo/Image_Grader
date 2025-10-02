from django.urls import path
from . import views

app_name = 'viewer'

urlpatterns = [
    path('', views.index, name='index'),
    path('api/random-anatomy/', views.get_random_anatomy, name='get_random_anatomy'),
    path('api/session/<int:session_id>/images/', views.get_anatomy_images, name='get_anatomy_images'),
    path('api/session/<int:session_id>/image/<int:folder_num>/<str:filename>/', views.get_image, name='get_image'),
    path('api/session/<int:session_id>/stats/<int:folder_num>/<str:filename>/', views.get_image_stats, name='get_image_stats'),
    path('api/session/<int:session_id>/pixel/<int:folder_num>/<str:filename>/', views.get_pixel_value, name='get_pixel_value'),
]