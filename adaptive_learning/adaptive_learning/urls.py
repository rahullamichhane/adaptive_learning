
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.accounts.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    path('games/', include('apps.games.urls')),
    path('learning/', include('apps.learning.urls')),
    path('teacher/', include('apps.teacher.urls')),
    path('analytics/', include('apps.analytics.urls')),
    path('curriculum/', include('curriculum.urls')),
]
