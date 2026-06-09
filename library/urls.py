from django.urls import path
from . import views

app_name = 'library'

urlpatterns = [
    path('', views.home_view, name='home'),  # Home page
    path('books/', views.book_list, name='book_list'),  # All books page
    path('book/<int:pk>/', views.book_detail, name='book_detail'),
    path('book/<int:pk>/read/', views.book_read, name='book_read'),
    path('book/<int:pk>/download/', views.book_download, name='book_download'),
    path('book/<int:pk>/save-toggle/', views.save_toggle, name='save_toggle'),
    path('saved/', views.saved_books, name='saved_books'),
]
