from django.db import models


class Book(models.Model):
    """Stores book metadata scraped from the web."""

    title = models.CharField(max_length=500)
    author = models.CharField(max_length=300, blank=True, default='')
    rating = models.FloatField(null=True, blank=True)
    reviews_count = models.IntegerField(default=0)
    description = models.TextField(blank=True, default='')
    book_url = models.URLField(max_length=1000, blank=True, default='')
    cover_image_url = models.URLField(max_length=1000, blank=True, default='')
    genre = models.CharField(max_length=200, blank=True, default='')
    price = models.CharField(max_length=50, blank=True, default='')
    availability = models.CharField(max_length=100, blank=True, default='Unknown')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} by {self.author}"


class BookInsight(models.Model):
    """AI-generated insights for a book (summary, genre, sentiment, recommendations)."""

    INSIGHT_TYPES = [
        ('summary', 'Summary'),
        ('genre_classification', 'Genre Classification'),
        ('sentiment', 'Sentiment Analysis'),
        ('recommendation_basis', 'Recommendation Basis'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='insights')
    insight_type = models.CharField(max_length=50, choices=INSIGHT_TYPES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('book', 'insight_type')

    def __str__(self):
        return f"{self.insight_type} for {self.book.title}"


class ChatHistory(models.Model):
    """Stores every Q&A session with source book citations."""

    question = models.TextField()
    answer = models.TextField()
    sources = models.JSONField(default=list)   # list of book IDs cited
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Q: {self.question[:60]}"


class BookChunk(models.Model):
    """Text chunks from book data used for ChromaDB vector embeddings."""

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='chunks')
    chunk_text = models.TextField()
    chunk_index = models.IntegerField(default=0)
    chroma_id = models.CharField(max_length=200, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['book', 'chunk_index']

    def __str__(self):
        return f"Chunk {self.chunk_index} of {self.book.title}"