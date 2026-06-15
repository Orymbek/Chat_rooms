from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('create_room/', views.create_room, name='create_room'),
    path('room_list/', views.room_list, name='room_list'),
    path('room/<int:room_id>/', views.room_detail, name='room_detail'),
    path('room/<int:room_id>/delete/', views.delete_room, name='delete_room'),
]