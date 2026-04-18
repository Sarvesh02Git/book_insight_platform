import { useState, useEffect, useRef } from "react";
import { api } from "../api";

function formatTime(iso) {
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function QAInterface({ onSelectBook }) {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState([]);
  const chatEndRef = useRef(null);

  useEffect(() => {
    api.getChatHistory()
      .then((d) => setHistory(d.results || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleAsk = async () => {
    const q = question.trim();
    if (!q || loading) return;

    setMessages((m) => [...m, { role: "user", text: q, time: new Date().toISOString() }]);
    setQuestion("");
    setLoading(true);

    try {
      const res = await api.askQuestion(q);
      setMessages((m) => [
        ...m,
        {
          role: "ai",
          text: res.answer,
          sources: res.sources || [],
          time: new Date().toISOString(),
        },
      ]);
      // Refresh history
      api.getChatHistory().then((d) => setHistory(d.results || [])).catch(() => {});
    } catch (e) {
      setMessages((m) => [
        ...m,
        { role: "ai", text: `Error: ${e.message}`, sources: [], time: new Date().toISOString() },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleAsk();
    }
  };

  const loadHistoryItem = (item) => {
    setMessages([
      { role: "user", text: item.question, time: item.created_at },
      {
        role: "ai",
        text: item.answer,
        sources: item.source_books || [],
        time: item.created_at,
      },
    ]);
  };

  const SUGGESTIONS = [
    "Which books have the highest ratings?",
    "Recommend a mystery novel",
    "What sci-fi books are available?",
    "Tell me about books by George Orwell",
  ];

  return (
    <div>
      <div className="page-header">
        <h1>Ask AI</h1>
        <p>Ask anything about the books in the library — powered by RAG + Claude.</p>
      </div>

      <div className="qa-layout">
        {/* Main chat area */}
        <div className="qa-main">
          <div className="chat-area">
            {messages.length === 0 ? (
              <div className="chat-empty">
                <div className="chat-empty-icon">🤖</div>
                <p>Ask a question about any book in the library. Try one of the suggestions below!</p>
                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "1rem", justifyContent: "center" }}>
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      className="btn btn-ghost"
                      style={{ fontSize: "0.78rem", padding: "0.3rem 0.75rem" }}
                      onClick={() => setQuestion(s)}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <>
                {messages.map((msg, i) => (
                  <div
                    key={i}
                    className={`chat-bubble ${msg.role === "user" ? "chat-bubble-user" : "chat-bubble-ai"}`}
                  >
                    <div className="bubble-label">
                      {msg.role === "user" ? "You" : "BookInsight AI"} · {formatTime(msg.time)}
                    </div>
                    <div className="bubble-text">{msg.text}</div>
                    {msg.sources && msg.sources.length > 0 && (
                      <div className="sources-list">
                        <span style={{ fontSize: "0.72rem", color: "var(--ink-light)" }}>Sources: </span>
                        {msg.sources.map((src) => (
                          <button
                            key={src.id}
                            className="source-chip"
                            onClick={() => onSelectBook(src.id)}
                          >
                            📖 {src.title}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
                {loading && (
                  <div className="chat-bubble chat-bubble-ai">
                    <div className="bubble-label">BookInsight AI</div>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <span className="spinner spinner-sm" />
                      <span style={{ fontSize: "0.88rem", color: "var(--ink-light)" }}>Thinking…</span>
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </>
            )}
          </div>

          {/* Input */}
          <div className="qa-input-area">
            <textarea
              className="qa-textarea"
              placeholder="Ask about books… (Enter to send, Shift+Enter for newline)"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              rows={2}
            />
            <button
              className="btn btn-primary"
              onClick={handleAsk}
              disabled={loading || !question.trim()}
              style={{ height: "60px", minWidth: "80px" }}
            >
              {loading ? <span className="spinner spinner-sm" /> : "Send ↑"}
            </button>
          </div>
        </div>

        {/* History sidebar */}
        <div className="history-panel">
          <h3>Chat History</h3>
          {history.length === 0 ? (
            <p style={{ fontSize: "0.82rem", color: "var(--ink-light)" }}>No history yet. Ask your first question!</p>
          ) : (
            history.slice(0, 20).map((item) => (
              <div key={item.id} className="history-item" onClick={() => loadHistoryItem(item)}>
                <div className="history-q">{item.question}</div>
                <div className="history-time">{formatTime(item.created_at)}</div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
