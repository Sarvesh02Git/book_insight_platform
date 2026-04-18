import { useState } from "react";
import Dashboard from "./pages/Dashboard";
import BookDetail from "./pages/BookDetail";
import QAInterface from "./pages/QAInterface";
import "./index.css";

export default function App() {
  const [page, setPage] = useState("dashboard"); // dashboard | detail | qa
  const [selectedBookId, setSelectedBookId] = useState(null);

  const navigate = (to, bookId = null) => {
    setSelectedBookId(bookId);
    setPage(to);
  };

  return (
    <div className="app">
      <nav className="navbar">
        <div className="nav-brand" onClick={() => navigate("dashboard")}>
          <span className="nav-logo">📚</span>
          <span className="nav-title">BookInsight</span>
        </div>
        <div className="nav-links">
          <button
            className={`nav-btn ${page === "dashboard" ? "active" : ""}`}
            onClick={() => navigate("dashboard")}
          >
            Library
          </button>
          <button
            className={`nav-btn ${page === "qa" ? "active" : ""}`}
            onClick={() => navigate("qa")}
          >
            Ask AI
          </button>
        </div>
      </nav>

      <main className="main-content">
        {page === "dashboard" && (
          <Dashboard onSelectBook={(id) => navigate("detail", id)} />
        )}
        {page === "detail" && selectedBookId && (
          <BookDetail
            bookId={selectedBookId}
            onBack={() => navigate("dashboard")}
            onSelectBook={(id) => navigate("detail", id)}
          />
        )}
        {page === "qa" && <QAInterface onSelectBook={(id) => navigate("detail", id)} />}
      </main>
    </div>
  );
}
