from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'viewer'

urlpatterns = [
    # Authentication
    path('register/', views.register, name='register'),
    path('login/', views.custom_login_view, name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    
    # Main viewer with integrated comparison
    path('', views.index, name='index'),
    path('api/random-anatomy/', views.get_random_anatomy, name='get_random_anatomy'),
    path('api/session/<int:session_id>/images/', views.get_anatomy_images, name='get_anatomy_images'),
    path('api/session/<int:session_id>/image/<int:folder_num>/<str:filename>/', views.get_image, name='get_image'),
    path('api/session/<int:session_id>/stats/<int:folder_num>/<str:filename>/', views.get_image_stats, name='get_image_stats'),
    path('api/session/<int:session_id>/pixel/<int:folder_num>/<str:filename>/', views.get_pixel_value, name='get_pixel_value'),
    
    # Comparison system API endpoints
    path('api/comparison-session/start/', views.start_comparison_session, name='start_comparison_session'),
    path('api/submit-comparison/', views.submit_comparison, name='submit_comparison'),
    path('api/finish-session/', views.finish_comparison_session, name='finish_comparison_session'),
    
    # Results and export (if needed separately)
    path('results/', views.comparison_results, name='comparison_results'),
    path('export/', views.export_comparison_data, name='export_comparison_data'),
]