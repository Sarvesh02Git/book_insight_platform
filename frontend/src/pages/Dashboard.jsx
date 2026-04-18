import { useState, useEffect, useCallback } from "react";
import { api } from "../api";

const STARS = (rating) => {
  if (!rating) return "—";
  const full = Math.round(rating);
  return "★".repeat(full) + "☆".repeat(5 - full);
};

export default function Dashboard({ onSelectBook }) {
  const [books, setBooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [scraping, setScraping] = useState(false);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [scrapeMsg, setScrapeMsg] = useState("");

  // Debounce search input
  useEffect(() => {
    const t = setTimeout(() => { setDebouncedSearch(search); setPage(1); }, 400);
    return () => clearTimeout(t);
  }, [search]);

  const fetchBooks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listBooks({ search: debouncedSearch, page });
      setBooks(data.results);
      setTotalPages(data.total_pages);
      setTotalCount(data.count);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, page]);

  useEffect(() => { fetchBooks(); }, [fetchBooks]);

  const handleScrape = async () => {
    setScraping(true);
    setScrapeMsg("");
    try {
      const res = await api.scrapeBooks(5);
      setScrapeMsg(res.message || "Scraping started!");
      // Poll for new books after a delay
      setTimeout(fetchBooks, 5000);
    } catch (e) {
      setScrapeMsg("Error: " + e.message);
    } finally {
      setScraping(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1>Book Library</h1>
        <p>Discover, explore and query your AI-powered book collection.</p>
      </div>

      {/* Stats bar */}
      <div className="stats-bar">
        <div className="stat">
          <span className="stat-value">{totalCount}</span>
          <span className="stat-label">Total Books</span>
        </div>
        <div className="stat">
          <span className="stat-value">{totalPages}</span>
          <span className="stat-label">Pages</span>
        </div>
      </div>

      {/* Scrape Panel */}
      <div className="scrape-panel">
        <p>
          <strong>📥 Load Books:</strong> Scrape books.toscrape.com — auto-generates AI summaries, genre tags, and embeddings.
        </p>
        <button className="btn btn-primary" onClick={handleScrape} disabled={scraping}>
          {scraping ? <><span className="spinner spinner-sm" /> Scraping…</> : "▶ Scrape 5 Pages"}
        </button>
        {scrapeMsg && <span style={{ fontSize: "0.82rem", color: "var(--green)" }}>{scrapeMsg}</span>}
      </div>

      {/* Controls */}
      <div className="controls-bar">
        <input
          className="search-input"
          placeholder="Search by title or author…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button className="btn btn-secondary" onClick={fetchBooks}>Refresh</button>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="loading-state">
          <span className="spinner" />
          <p>Loading books…</p>
        </div>
      ) : error ? (
        <div className="error-state">
          <h3>Connection error</h3>
          <p>{error}</p>
          <p style={{ marginTop: "0.5rem", fontSize: "0.85rem" }}>Make sure the Django backend is running on port 8000.</p>
        </div>
      ) : books.length === 0 ? (
        <div className="empty-state">
          <h3>No books yet</h3>
          <p>Click "Scrape 5 Pages" above to populate the library, or upload books manually via the API.</p>
        </div>
      ) : (
        <>
          <div className="book-grid">
            {books.map((book) => (
              <div key={book.id} className="book-card" onClick={() => onSelectBook(book.id)}>
                <div className="book-cover">
                  {book.cover_image_url ? (
                    <img src={book.cover_image_url} alt={book.title} loading="lazy" />
                  ) : (
                    <div className="book-cover-placeholder">📖</div>
                  )}
                </div>
                <div className="book-info">
                  <div className="book-title">{book.title}</div>
                  {book.author && <div className="book-author">by {book.author}</div>}
                  <div className="book-meta">
                    <span className="book-rating stars">{STARS(book.rating)}</span>
                    {book.price && <span className="book-price">{book.price}</span>}
                  </div>
                  {book.genre && <div className="book-genre">{book.genre}</div>}
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="pagination">
              <button className="page-btn" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}>‹</button>
              {Array.from({ length: Math.min(7, totalPages) }, (_, i) => {
                const p = i + 1;
                return (
                  <button key={p} className={`page-btn ${page === p ? "active" : ""}`} onClick={() => setPage(p)}>{p}</button>
                );
              })}
              <button className="page-btn" onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page === totalPages}>›</button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
