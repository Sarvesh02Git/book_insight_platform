from rest_framework import serializers
from .models import Book, BookInsight, ChatHistory


class BookInsightSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookInsight
        fields = ['id', 'insight_type', 'content', 'created_at']


class BookListSerializer(serializers.ModelSerializer):
    """Lightweight serializer used in list/grid views."""

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'rating', 'reviews_count',
            'description', 'book_url', 'cover_image_url',
            'genre', 'price', 'availability', 'created_at',
        ]


class BookDetailSerializer(serializers.ModelSerializer):
    """Full serializer with nested AI insights."""

    insights = BookInsightSerializer(many=True, read_only=True)

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'rating', 'reviews_count',
            'description', 'book_url', 'cover_image_url',
            'genre', 'price', 'availability',
            'insights', 'created_at', 'updated_at',
        ]


class BookUploadSerializer(serializers.ModelSerializer):
    """Used when manually creating a book via POST /api/books/upload/"""

    class Meta:
        model = Book
        fields = [
            'title', 'author', 'rating', 'reviews_count',
            'description', 'book_url', 'cover_image_url',
            'genre', 'price', 'availability',
        ]


class ChatHistorySerializer(serializers.ModelSerializer):
    source_books = serializers.SerializerMethodField()

    class Meta:
        model = ChatHistory
        fields = ['id', 'question', 'answer', 'sources', 'source_books', 'created_at']

    def get_source_books(self, obj):
        if not obj.sources:
            return []
        books = Book.objects.filter(id__in=obj.sources).values('id', 'title', 'author')
        return list(books)


class RAGQuerySerializer(serializers.Serializer):
    """Input validation for the RAG ask endpoint."""

    question = serializers.CharField(max_length=1000)
    top_k = serializers.IntegerField(default=5, min_value=1, max_value=20)