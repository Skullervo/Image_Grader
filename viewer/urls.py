from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from . import smart_views
from . import elo_views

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
    path('elo-results/', views.elo_results, name='elo_results'),
    path('export/', views.export_comparison_data, name='export_comparison_data'),
    
    # Smart comparison system
    path('smart/', smart_views.smart_comparison_view, name='smart_comparison'),
    path('smart/next-pair/', smart_views.get_next_comparison_pair, name='get_next_comparison_pair'),
    path('smart/record-comparison/', smart_views.record_smart_comparison, name='record_smart_comparison'),
    path('smart/ranking/', smart_views.get_smart_ranking, name='get_smart_ranking'),
    
    # Elo rating system
    path('elo/get-pair/', elo_views.get_elo_comparison_pair, name='get_elo_comparison_pair'),
    path('elo/record-comparison/', elo_views.record_elo_comparison, name='record_elo_comparison'),
    path('elo/reset-session/', elo_views.reset_elo_session, name='reset_elo_session'),
    path('elo/leaderboard/', elo_views.get_elo_leaderboard, name='get_elo_leaderboard'),
    path('elo/folder/<path:folder_key>/image/<str:filename>/', elo_views.get_elo_image, name='get_elo_image'),
    path('elo/folder/<path:folder_key>/pixel/<str:filename>/', elo_views.get_elo_pixel, name='get_elo_pixel'),
]