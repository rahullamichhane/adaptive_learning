from django.urls import path
from . import views

app_name = 'games'

urlpatterns = [
    path('', views.game_list, name='game_list'),
    path('math/', views.math_games, name='math_games'),
    path('grammar/', views.grammar_games, name='grammar_games'),
    path('submit-score/', views.submit_game_score, name='submit_game_score'),
]