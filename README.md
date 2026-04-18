# 📚 BookInsight — AI-Powered Book Intelligence Platform

A full-stack web application with RAG (Retrieval-Augmented Generation) integration that scrapes book data, generates AI insights, and enables intelligent question-answering over your book library.

> **Assignment Submission** — Ergosphere Solutions Internship  
> Deadline: 18 April 2026

---

## 📸 Screenshots

> _Run the app and replace these placeholders with actual screenshots_

| Dashboard | Book Detail |
|-----------|------------|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Detail](docs/screenshots/detail.png) |

| Q&A Interface | AI Insights |
|--------------|-------------|
| ![QA](docs/screenshots/qa.png) | ![Insights](docs/screenshots/insights.png) |

---

## ✨ Features

- **Selenium Scraper** — Multi-page book scraping from books.toscrape.com
- **RAG Pipeline** — ChromaDB vector store + sentence-transformers + Claude API
- **AI Insights** — Auto-generates Summary, Genre Classification, Sentiment Analysis, and Recommendations for every book
- **Smart Chunking** — Overlapping word-window chunking for better context retrieval
- **Response Caching** — MD5-hashed prompt cache to avoid redundant API calls
- **Chat History** — All Q&A sessions persisted to MySQL
- **Background Processing** — Scraping + AI generation run in background threads
- **Responsive UI** — EditorialDark aesthetic with Playfair Display typography

---

## 🏗️ Architecture

```
book_insight_platform/
├── backend/                    # Django REST Framework
│   ├── book_insight_platform/  # Django project config
│   │   ├── settings.py
│   │   └── urls.py
│   ├── books/                  # Main app
│   │   ├── models.py           # Book, BookInsight, ChatHistory, BookChunk
│   │   ├── views.py            # All REST API endpoints
│   │   ├── serializers.py      # DRF serializers
│   │   ├── urls.py             # URL routing
│   │   └── ai_service.py       # RAG pipeline + AI insight generation
│   └── manage.py
├── frontend/                   # React + Vite
│   └── src/
│       ├── App.jsx             # Root with nav + routing
│       ├── api.js              # API client
│       ├── index.css           # Global styles
│       └── pages/
│           ├── Dashboard.jsx   # Book grid + scrape trigger
│           ├── BookDetail.jsx  # Full book page + insights
│           └── QAInterface.jsx # Chat UI + history sidebar
├── scraper/
│   └── scraper.py              # Selenium multi-page scraper
├── requirements.txt
└── .env.example
```

---

## 🚀 Setup & Installation

### Prerequisites

- Python 3.10+
- Node.js 18+
- MySQL 8.0+
- Google Chrome (for Selenium)
- An [Anthropic API key](https://console.anthropic.com/)

---

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/book-insight-platform.git
cd book-insight-platform
```

### 2. Backend Setup

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your MySQL credentials and Anthropic API key
```

### 3. MySQL Database Setup

```sql
-- Run in MySQL shell
CREATE DATABASE book_insight_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. Run Django Migrations

```bash
cd backend
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin
```

### 5. Start the Backend

```bash
# From backend/ directory
python manage.py runserver
# API available at http://localhost:8000/api/
```

### 6. Frontend Setup

```bash
cd ../frontend
npm install
npm run dev
# UI available at http://localhost:3000
```

### 7. Run the Scraper (Optional — standalone)

```bash
cd scraper
python scraper.py --pages 10
```

Or trigger via the UI "Scrape 5 Pages" button, or via API:

```bash
curl -X POST http://localhost:8000/api/books/scrape/ \
  -H "Content-Type: application/json" \
  -d '{"pages": 5}'
```

---

## 📡 API Documentation

Base URL: `http://localhost:8000/api`

### GET `/books/`
List all books with pagination and search.

**Query params:**
| Param | Type | Description |
|-------|------|-------------|
| `search` | string | Filter by title or author |
| `genre` | string | Filter by genre |
| `page` | int | Page number (20 per page) |

**Response:**
```json
{
  "count": 100,
  "page": 1,
  "total_pages": 5,
  "results": [
    {
      "id": 1,
      "title": "A Light in the Attic",
      "author": "Shel Silverstein",
      "rating": 3.0,
      "reviews_count": 0,
      "description": "...",
      "book_url": "https://books.toscrape.com/...",
      "cover_image_url": "https://...",
      "genre": "Poetry",
      "price": "£51.77",
      "availability": "In stock"
    }
  ]
}
```

---

### GET `/books/<id>/`
Full book details including all AI-generated insights.

**Response:**
```json
{
  "id": 1,
  "title": "A Light in the Attic",
  "insights": [
    { "insight_type": "summary", "content": "..." },
    { "insight_type": "genre_classification", "content": "Primary Genre: Poetry\nSub-genres: Children's, Humor" },
    { "insight_type": "sentiment", "content": "..." },
    { "insight_type": "recommendation_basis", "content": "..." }
  ]
}
```

---

### GET `/books/<id>/recommend/`
Returns up to 5 semantically similar books using ChromaDB vector search.

**Response:**
```json
{
  "book_id": 1,
  "recommendations": [ { "id": 5, "title": "...", ... } ]
}
```

---

### POST `/books/upload/`
Manually create a book. Triggers background AI processing.

**Body:**
```json
{
  "title": "1984",
  "author": "George Orwell",
  "description": "A dystopian novel...",
  "rating": 4.5,
  "book_url": "https://example.com/1984"
}
```

---

### POST `/books/scrape/`
Trigger the Selenium scraper in the background.

**Body:**
```json
{ "pages": 5 }
```

**Response:**
```json
{ "message": "Scraping started for 5 page(s). Books will appear shortly." }
```

---

### POST `/books/ask/`
RAG question-answering endpoint.

**Body:**
```json
{
  "question": "What mystery books do you have?",
  "top_k": 5
}
```

**Response:**
```json
{
  "chat_id": 42,
  "question": "What mystery books do you have?",
  "answer": "Based on the library, here are mystery books: [Source 1: 'Sharp Objects']...",
  "sources": [
    { "id": 3, "title": "Sharp Objects", "author": "Gillian Flynn" }
  ]
}
```

---

### GET `/chat-history/`
Retrieve the last 50 Q&A sessions.

---

## 💬 Sample Questions & Answers

**Q: Which books have the highest ratings in the library?**
> Based on the book database, several books stand out with 5-star ratings. [Source 1: 'It's Only the Himalayas'] and [Source 2: 'Full Moon over Noah's Ark'] both received perfect ratings. These are travel memoirs praised for their adventurous spirit and vivid storytelling.

**Q: Recommend a good mystery novel**
> For mystery fans, I'd recommend [Source 1: 'The Mysterious Affair at Styles' by Agatha Christie] — a classic whodunit featuring Hercule Poirot. It set the standard for detective fiction and remains highly engaging. [Source 2: 'In a Dark Dark Wood' by Ruth Ware] offers a more modern psychological thriller experience.

**Q: What science fiction books are available?**
> The library contains several sci-fi titles. [Source 1: 'The Hitchhiker's Guide to the Galaxy' by Douglas Adams] blends humor with space adventure. [Source 2: 'Starving Hearts'] explores dystopian themes. Both are rated highly and available in stock.

**Q: Tell me about books with dark or suspenseful themes**
> Several titles feature dark, suspenseful atmospheres. [Source 1: '1984'] presents an oppressive totalitarian world, while [Source 2: 'Dark Notes'] dives into psychological tension. The sentiment analysis for these books consistently shows brooding, intense emotional tones.

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Django 4.2 + Django REST Framework |
| Database | MySQL 8 (metadata) + ChromaDB (vectors) |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` |
| AI/LLM | Anthropic Claude API (`claude-opus-4-5`) |
| Scraping | Selenium + Chrome headless |
| Frontend | React 18 + Vite |
| Styling | Custom CSS (Playfair Display + DM Sans) |
| Caching | Django in-memory cache (MD5-keyed) |

---

## 🏆 Bonus Features Implemented

- ✅ **Caching** — AI responses cached by MD5 hash of prompt (1-hour TTL)
- ✅ **Overlapping chunking** — 300-word windows with 50-word overlap
- ✅ **Embedding-based similarity** — ChromaDB cosine similarity for recommendations
- ✅ **Background processing** — Threads for scraping + AI generation (non-blocking APIs)
- ✅ **Multi-page scraping** — Configurable page count, auto-detects last page
- ✅ **Loading states** — Spinners on all async operations
- ✅ **Chat history** — Persisted to MySQL, displayed in sidebar
- ✅ **Source citations** — Every RAG answer cites source books with clickable chips

---

## 📄 License

MIT — feel free to use for learning purposes.
