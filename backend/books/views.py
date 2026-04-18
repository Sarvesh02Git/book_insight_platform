"""
REST API views for Book Insight Platform.

Endpoints:
  GET  /api/books/                 - List all books (search + pagination)
  GET  /api/books/<id>/            - Single book with AI insights
  GET  /api/books/<id>/recommend/  - Similar books via vector search
  POST /api/books/upload/          - Manually create a book
  POST /api/books/scrape/          - Trigger Selenium scraper
  POST /api/books/ask/             - RAG question-answering
  GET  /api/chat-history/          - Past Q&A sessions
"""

import logging
import threading

from django.core.cache import cache
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Book, ChatHistory
from .serializers import (
    BookDetailSerializer,
    BookListSerializer,
    BookUploadSerializer,
    ChatHistorySerializer,
    RAGQuerySerializer,
)
from . import ai_service

logger = logging.getLogger(__name__)


# ── GET /api/books/ ────────────────────────────────────────────────────────────

@api_view(['GET'])
def book_list(request):
    """
    List books with optional search and pagination.
    Query params: search, page (20 per page)
    """
    qs = Book.objects.all()

    search = request.query_params.get('search', '').strip()
    if search:
        qs = qs.filter(title__icontains=search) | qs.filter(author__icontains=search)

    # Pagination
    page_size = 20
    try:
        page = max(1, int(request.query_params.get('page', 1)))
    except ValueError:
        page = 1

    total = qs.count()
    start = (page - 1) * page_size
    books = qs[start: start + page_size]

    return Response({
        'count': total,
        'page': page,
        'page_size': page_size,
        'total_pages': max(1, (total + page_size - 1) // page_size),
        'results': BookListSerializer(books, many=True).data,
    })


# ── GET /api/books/<id>/ ───────────────────────────────────────────────────────

@api_view(['GET'])
def book_detail(request, pk):
    """Return full book details including all AI insights."""
    try:
        book = Book.objects.prefetch_related('insights').get(pk=pk)
    except Book.DoesNotExist:
        return Response({'error': 'Book not found.'}, status=status.HTTP_404_NOT_FOUND)

    return Response(BookDetailSerializer(book).data)


# ── GET /api/books/<id>/recommend/ ────────────────────────────────────────────

@api_view(['GET'])
def book_recommendations(request, pk):
    """Return up to 5 similar books using ChromaDB vector search."""
    try:
        book = Book.objects.get(pk=pk)
    except Book.DoesNotExist:
        return Response({'error': 'Book not found.'}, status=status.HTTP_404_NOT_FOUND)

    cache_key = f"recs_{pk}"
    cached = cache.get(cache_key)
    if cached:
        return Response({'book_id': pk, 'recommendations': cached})

    try:
        recs = ai_service.get_recommendations(book, top_k=5)
        data = BookListSerializer(recs, many=True).data
        cache.set(cache_key, data, timeout=3600)
        return Response({'book_id': pk, 'recommendations': data})
    except Exception as e:
        logger.error(f"Recommendation error for book {pk}: {e}")
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ── POST /api/books/upload/ ───────────────────────────────────────────────────

@api_view(['POST'])
def book_upload(request):
    """
    Manually create a book entry.
    Embedding + AI insight generation runs in a background thread.
    """
    serializer = BookUploadSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    book = serializer.save()

    def process(b):
        try:
            ai_service.embed_book(b)
            ai_service.generate_all_insights(b)
        except Exception as e:
            logger.error(f"Background processing error for book {b.id}: {e}")

    threading.Thread(target=process, args=(book,), daemon=True).start()

    return Response(BookDetailSerializer(book).data, status=status.HTTP_201_CREATED)


# ── POST /api/books/scrape/ ───────────────────────────────────────────────────

@api_view(['POST'])
def book_scrape(request):
    """
    Trigger the Selenium scraper in a background thread.
    Body: { "pages": 5 }
    """
    pages = int(request.data.get('pages', 5))

    def run():
        try:
            import sys
            import os
            scraper_dir = os.path.join(
                os.path.dirname(__file__), '..', '..', '..', 'scraper'
            )
            sys.path.insert(0, os.path.abspath(scraper_dir))
            from scraper import scrape_books
            scrape_books(max_pages=pages)
        except Exception as e:
            logger.error(f"Scraper thread error: {e}")

    threading.Thread(target=run, daemon=True).start()
    return Response({
        'message': f'Scraping started for {pages} page(s). Books will appear shortly.'
    })


# ── POST /api/books/ask/ ──────────────────────────────────────────────────────

@api_view(['POST'])
def rag_ask(request):
    """
    RAG question-answering endpoint.
    Body: { "question": "...", "top_k": 5 }
    """
    serializer = RAGQuerySerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    question = serializer.validated_data['question']
    top_k = serializer.validated_data['top_k']

    try:
        answer, cited_ids = ai_service.rag_query(question, top_k=top_k)

        chat = ChatHistory.objects.create(
            question=question,
            answer=answer,
            sources=cited_ids,
        )

        source_books = list(
            Book.objects.filter(id__in=cited_ids).values('id', 'title', 'author')
        )

        return Response({
            'chat_id': chat.id,
            'question': question,
            'answer': answer,
            'sources': source_books,
        })

    except ValueError as e:
        # Missing API key etc.
        return Response({'error': str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception as e:
        logger.error(f"RAG query error: {e}")
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ── GET /api/chat-history/ ────────────────────────────────────────────────────

@api_view(['GET'])
def chat_history(request):
    """Return the 50 most recent Q&A sessions."""
    history = ChatHistory.objects.all()[:50]
    return Response({
        'count': history.count(),
        'results': ChatHistorySerializer(history, many=True).data,
    })