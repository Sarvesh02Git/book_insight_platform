"""
AI Service — OpenAI GPT-4o + ChromaDB 0.4.x RAG pipeline.

Uses OpenAI text-embedding-3-small for embeddings (no local C++ libs needed).
Uses GPT-4o for all text generation.
Caches every API response by MD5 hash to avoid duplicate charges.
"""

import hashlib
import logging
from typing import List, Dict, Tuple

import chromadb
from openai import OpenAI
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

# ── ChromaDB singleton (v0.4.x API) ───────────────────────────────────────────

_chroma_client = None
_collection = None


def get_chroma_collection():
    """Lazily initialise and return the ChromaDB collection."""
    global _chroma_client, _collection
    if _collection is None:
        _chroma_client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
        _collection = _chroma_client.get_or_create_collection(
            name="books",
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def _get_client() -> OpenAI:
    key = settings.OPENAI_API_KEY
    if not key:
        raise ValueError("OPENAI_API_KEY is not set. Add it to your .env file.")
    return OpenAI(api_key=key)


# ── OpenAI Embeddings (replaces sentence-transformers) ────────────────────────

def get_embedding(text: str) -> List[float]:
    """
    Embed text using OpenAI text-embedding-3-small.
    Cached for 24 hours to avoid re-charging for identical content.
    """
    cache_key = "emb_" + hashlib.md5(text.encode()).hexdigest()
    cached = cache.get(cache_key)
    if cached:
        return cached
    client = _get_client()
    response = client.embeddings.create(model="text-embedding-3-small", input=text)
    vector = response.data[0].embedding
    cache.set(cache_key, vector, timeout=86400)
    return vector


# ── Chunking ───────────────────────────────────────────────────────────────────

def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        chunk = " ".join(words[start: start + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


# ── Embed book into ChromaDB ───────────────────────────────────────────────────

def embed_book(book) -> List[str]:
    from .models import BookChunk

    full_text = f"Title: {book.title}\n"
    if book.author:      full_text += f"Author: {book.author}\n"
    if book.genre:       full_text += f"Genre: {book.genre}\n"
    if book.description: full_text += f"Description: {book.description}\n"
    if book.rating:      full_text += f"Rating: {book.rating}/5\n"

    chunks = chunk_text(full_text)
    collection = get_chroma_collection()
    chroma_ids = []

    for i, chunk in enumerate(chunks):
        chroma_id = f"book_{book.id}_chunk_{i}"
        vector = get_embedding(chunk)
        collection.upsert(
            ids=[chroma_id],
            embeddings=[vector],
            documents=[chunk],
            metadatas=[{"book_id": book.id, "title": book.title, "author": book.author}],
        )
        BookChunk.objects.update_or_create(
            chroma_id=chroma_id,
            defaults={"book": book, "chunk_text": chunk, "chunk_index": i},
        )
        chroma_ids.append(chroma_id)

    logger.info(f"Embedded {len(chunks)} chunks for '{book.title}'")
    return chroma_ids


# ── Similarity search ──────────────────────────────────────────────────────────

def similarity_search(query: str, top_k: int = 5) -> List[Dict]:
    collection = get_chroma_collection()
    count = collection.count()
    if count == 0:
        return []
    query_vector = get_embedding(query)
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=min(top_k, count),
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        hits.append({
            "chunk": doc, "book_id": meta.get("book_id"),
            "title": meta.get("title", ""), "author": meta.get("author", ""),
            "distance": dist,
        })
    return hits


# ── GPT-4o with caching ────────────────────────────────────────────────────────

def _gpt(prompt: str, system: str = "", max_tokens: int = 800) -> str:
    cache_key = "gpt_" + hashlib.md5((system + prompt).encode()).hexdigest()
    cached = cache.get(cache_key)
    if cached:
        logger.debug("Cache HIT")
        return cached
    client = _get_client()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    resp = client.chat.completions.create(
        model="gpt-4o", messages=messages,
        max_tokens=max_tokens, temperature=0.7,
    )
    text = resp.choices[0].message.content.strip()
    cache.set(cache_key, text, timeout=3600)
    return text


# ── AI Insight generators ──────────────────────────────────────────────────────

def generate_summary(book) -> str:
    return _gpt(
        f"Write a concise 3-5 sentence summary of this book:\n"
        f"Title: {book.title}\nAuthor: {book.author or 'Unknown'}\n"
        f"Description: {book.description or 'Not available'}\n\n"
        f"Focus on themes, content, and what readers can expect.",
        system="You are a professional book summarizer. Be concise and informative.",
    )

def classify_genre(book) -> str:
    return _gpt(
        f"Classify the genre of this book.\n"
        f"Title: {book.title}\nAuthor: {book.author or 'Unknown'}\n"
        f"Description: {book.description or 'Not available'}\n\n"
        f"Respond exactly:\nPrimary Genre: <genre>\nSub-genres: <sub1>, <sub2>",
        system="You are a book genre classification expert.",
    )

def analyze_sentiment(book) -> str:
    return _gpt(
        f"Analyze the tone and sentiment of this book.\n"
        f"Title: {book.title}\nDescription: {book.description or 'Not available'}\n\n"
        f"Describe tone, emotional themes, and likely reading experience in 2-3 sentences.",
        system="You are a literary analyst specializing in book tone and sentiment.",
    )

def generate_recommendation_basis(book) -> str:
    return _gpt(
        f"Suggest 2-3 similar books a reader might enjoy.\n"
        f"Title: {book.title}\nAuthor: {book.author or 'Unknown'}\n"
        f"Genre: {book.genre or 'Unknown'}\n"
        f"Description: {book.description or 'Not available'}\n\n"
        f"Format:\nIf you enjoyed '{book.title}', you might also like:\n"
        f"1. [Title] by [Author] — [reason]\n2. [Title] by [Author] — [reason]",
        system="You are a book recommendation expert.",
    )

def generate_all_insights(book):
    from .models import BookInsight
    for insight_type, fn in [
        ("summary", generate_summary),
        ("genre_classification", classify_genre),
        ("sentiment", analyze_sentiment),
        ("recommendation_basis", generate_recommendation_basis),
    ]:
        try:
            content = fn(book)
            BookInsight.objects.update_or_create(
                book=book, insight_type=insight_type,
                defaults={"content": content},
            )
            logger.info(f"Saved {insight_type} for '{book.title}'")
        except Exception as e:
            logger.error(f"Failed {insight_type} for '{book.title}': {e}")


# ── RAG Pipeline ───────────────────────────────────────────────────────────────

def rag_query(question: str, top_k: int = 5) -> Tuple[str, List[int]]:
    hits = similarity_search(question, top_k=top_k)
    if not hits:
        return (
            "No book data found. Click '▶ Scrape 5 Pages' on the Dashboard first.",
            [],
        )
    context_parts = []
    seen: Dict[int, str] = {}
    for i, hit in enumerate(hits):
        bid = hit["book_id"]
        if bid not in seen:
            seen[bid] = hit["title"]
        context_parts.append(
            f"[Source {i+1}: '{hit['title']}' by {hit['author']}]\n{hit['chunk']}"
        )
    answer = _gpt(
        f"Context:\n{chr(10).join(context_parts)}\n\nQuestion: {question}\n\n"
        f"Answer with [Source N] citations.",
        system=(
            "You are a knowledgeable book assistant. Answer ONLY from context. "
            "Cite sources using [Source N]. Say so if context is insufficient."
        ),
        max_tokens=1000,
    )
    return answer, list(seen.keys())


# ── Recommendations ────────────────────────────────────────────────────────────

def get_recommendations(book, top_k: int = 5):
    from .models import Book as BookModel
    query = f"{book.title} {book.author} {book.genre} {book.description[:200]}"
    hits = similarity_search(query, top_k=top_k + 10)
    seen = set()
    rec_ids = []
    for hit in hits:
        bid = hit["book_id"]
        if bid and bid != book.id and bid not in seen:
            seen.add(bid)
            rec_ids.append(bid)
        if len(rec_ids) >= top_k:
            break
    return BookModel.objects.filter(id__in=rec_ids)