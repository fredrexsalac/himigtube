from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap

from . import views
from .sitemaps import StaticViewSitemap

app_name = 'converter'

sitemaps = {'static': StaticViewSitemap}

urlpatterns = [
    path('', views.redirect_to_loading, name='redirect'),
    path('loading/', views.loading_screen, name='loading'),
    path('home/', views.home, name='home'),
    path('result/', views.result, name='result'),
    path('process/', views.process, name='process'),
    path('video-upload/', views.video_upload, name='video_upload'),
    path('api/search-suggestions/', views.search_suggestions, name='search_suggestions'),
    path('api/fyp/', views.fyp_api, name='fyp_feed'),
    path('api/christmas-fyp/', views.fyp_api, name='christmas_fyp'),  # legacy alias for cached pages
    path('music-to-video/', views.music_to_video, name='music_to_video'),
    path('music-video-download/<str:video_id>/', views.music_video_download, name='music_video_download'),
    path('bitrate-changer/', views.bitrate_changer, name='bitrate_changer'),
    path('download/<str:filename>', views.serve_converted_file, name='serve_converted_file'),
    # SEO & site ownership (Google Search Console)
    path('robots.txt', views.robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('googlef7a4e737ec62d8fa.html', views.google_verification, name='google_verification'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
