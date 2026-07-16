from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views

app_name = 'converter'

urlpatterns = [
    path('', views.redirect_to_loading, name='redirect'),
    path('loading/', views.loading_screen, name='loading'),
    path('home/', views.home, name='home'),
    path('result/', views.result, name='result'),
    path('process/', views.process, name='process'),
    path('video-upload/', views.video_upload, name='video_upload'),
    path('api/search-suggestions/', views.search_suggestions, name='search_suggestions'),
    path('music-to-video/', views.music_to_video, name='music_to_video'),
    path('music-video-download/<str:video_id>/', views.music_video_download, name='music_video_download'),  # ← was missing
    path('bitrate-changer/', views.bitrate_changer, name='bitrate_changer'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
