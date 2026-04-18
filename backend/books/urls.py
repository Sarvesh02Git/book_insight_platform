from django.urls import path
from . import views

urlpatterns = [
    # NOTE: specific paths like upload/ and scrape/ and ask/
    # must come BEFORE the <int:pk>/ pattern
    path('books/upload/', views.book_upload, name='book-upload'),
    path('books/scrape/', views.book_scrape, name='book-scrape'),
    path('books/ask/', views.rag_ask, name='rag-ask'),
    path('books/', views.book_list, name='book-list'),
    path('books/<int:pk>/', views.book_detail, name='book-detail'),
    path('books/<int:pk>/recommend/', views.book_recommendations, name='book-recommend'),
    path('chat-history/', views.chat_history, name='chat-history'),
]