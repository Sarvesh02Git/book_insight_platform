/**
 * API client — thin wrapper around fetch() targeting the Django backend.
 * Base URL defaults to localhost:8000 for dev; set VITE_API_URL env var in prod.
 */

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

async function request(path, options = {}) {
  const url = `${BASE}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  // Books
  listBooks: (params = {}) => {
    const qs = new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v !== "" && v != null))
    ).toString();
    return request(`/books/${qs ? "?" + qs : ""}`);
  },
  getBook: (id) => request(`/books/${id}/`),
  getRecommendations: (id) => request(`/books/${id}/recommend/`),
  uploadBook: (data) => request("/books/upload/", { method: "POST", body: JSON.stringify(data) }),
  scrapeBooks: (pages = 5) =>
    request("/books/scrape/", { method: "POST", body: JSON.stringify({ pages }) }),

  // Q&A
  askQuestion: (question, top_k = 5) =>
    request("/books/ask/", { method: "POST", body: JSON.stringify({ question, top_k }) }),
  getChatHistory: () => request("/chat-history/"),
};
