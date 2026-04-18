import { useState, useEffect } from "react";
import { api } from "../api";

const INSIGHT_META = {
  summary: { icon: "📝", label: "AI Summary" },
  genre_classification: { icon: "🏷️", label: "Genre Classification" },
  sentiment: { icon: "🎭", label: "Sentiment Analysis" },
  recommendation_basis: { icon: "💡", label: "Recommendations" },
};

const STARS = (rating) => {
  if (!rating) return null;
  const full = Math.round(rating);
  return "★".repeat(full) + "☆".repeat(5 - full);
};

export default function BookDetail({ bookId, onBack, onSelectBook }) {
  const [book, setBook] = useState(null);
  const [recs, setRecs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [recsLoading, setRecsLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      setError(null);
      try {
        const data = await api.getBook(bookId);
        if (!cancelled) setBook(data);
      } catch (e) {
        if (!cancelled) setError(e.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => { cancelled = true; };
  }, [bookId]);

  useEffect(() => {
    if (!bookId) return;
    let cancelled = false;

    async function loadRecs() {
      setRecsLoading(true);
      try {
        const data = await api.getRecommendations(bookId);
        if (!cancelled) setRecs(data.recommendations || []);
      } catch {
        // Recommendations are non-critical — fail silently
      } finally {
        if (!cancelled) setRecsLoading(false);
      }
    }

    loadRecs();
    return () => { cancelled = true; };
  }, [bookId]);

  if (loading) return (
    <div className="loading-state">
      <span className="spinner" /><p>Loading book details…</p>
    </div>
  );

  if (error) return (
    <div className="error-state">
      <button className="back-btn" onClick={onBack}>← Back</button>
      <h3>Error</h3><p>{error}</p>
    </div>
  );

  if (!book) return null;

  const isAvailable = book.availability?.toLowerCase().includes("in stock");

  return (
    <div>
      <button className="back-btn" onClick={onBack}>← Back to Library</button>

      {/* Main layout */}
      <div className="book-detail-layout">
        {/* Cover */}
        <div>
          <div className="detail-cover">
            {book.cover_image_url ? (
              <img src={book.cover_image_url} alt={book.title} />
            ) : (
              <div className="book-cover-placeholder" style={{ height: "100%" }}>📖</div>
            )}
          </div>
        </div>

        {/* Info */}
        <div>
          <h1 className="detail-title">{book.title}</h1>
          {book.author && <p className="detail-author">by {book.author}</p>}

          <div className="detail-badges">
            {book.rating && (
              <span className="badge badge-rating">
                <span className="stars">{STARS(book.rating)}</span> {book.rating}/5
                {book.reviews_count > 0 && ` · ${book.reviews_count} reviews`}
              </span>
            )}
            {book.price && <span className="badge badge-price">💷 {book.price}</span>}
            <span className={`badge ${isAvailable ? "badge-avail-yes" : "badge-avail-no"}`}>
              {isAvailable ? "✓ In Stock" : "✗ Unavailable"}
            </span>
            {book.genre && <span className="badge badge-price">🏷 {book.genre}</span>}
          </div>

          {book.description && (
            <p className="detail-description">{book.description}</p>
          )}

          {book.book_url && (
            <a
              href={book.book_url} target="_blank" rel="noopener noreferrer"
              className="btn btn-primary" style={{ display: "inline-flex", marginTop: "0.5rem" }}
            >
              View on Site ↗
            </a>
          )}
        </div>
      </div>

      {/* AI Insights */}
      {book.insights && book.insights.length > 0 && (
        <div style={{ marginTop: "2.5rem" }}>
          <div className="section-title">🤖 AI Insights</div>
          <div className="insights-grid">
            {book.insights.map((insight) => {
              const meta = INSIGHT_META[insight.insight_type] || { icon: "✨", label: insight.insight_type };
              return (
                <div key={insight.id} className="insight-card">
                  <div className="insight-card-header">
                    <span className="insight-icon">{meta.icon}</span>
                    <span className="insight-type">{meta.label}</span>
                  </div>
                  <p className="insight-content">{insight.content}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Recommendations */}
      <div style={{ marginTop: "2.5rem" }}>
        <div className="section-title">📚 You Might Also Like</div>
        {recsLoading ? (
          <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", color: "var(--ink-light)", fontSize: "0.88rem" }}>
            <span className="spinner spinner-sm" /> Finding similar books…
          </div>
        ) : recs.length === 0 ? (
          <p style={{ color: "var(--ink-light)", fontSize: "0.88rem" }}>
            No recommendations yet — add more books to get similarity-based suggestions.
          </p>
        ) : (
          <div className="recommendations-grid">
            {recs.map((rec) => (
              <div key={rec.id} className="book-card" onClick={() => onSelectBook(rec.id)}>
                <div className="book-cover">
                  {rec.cover_image_url ? (
                    <img src={rec.cover_image_url} alt={rec.title} loading="lazy" />
                  ) : (
                    <div className="book-cover-placeholder">📖</div>
                  )}
                </div>
                <div className="book-info">
                  <div className="book-title">{rec.title}</div>
                  {rec.author && <div className="book-author">by {rec.author}</div>}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
