export const state = {
  questions: [],
  currentIndex: 0,
  score: 0,
  playerName: "Anonymous",
  startTime: 0,
  answered: false,
  selectedSingle: null,
  selectedMulti: new Set(),
  orderList: [],
  backgrounds: [],
  lastBg: "",
};

export const TYPE_LABELS = {
  choice: "Single choice",
  multi_select: "Select ALL that apply",
  order: "Put in correct order (top → bottom)",
  number: "Estimate the number",
  open: "Type your answer",
};

export const $ = (id) => document.getElementById(id);

export function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

export function shuffleArray(arr) {
  const copy = [...arr];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

export const api = {
  async getStatus() {
    const res = await fetch("/api/status");
    return res.json();
  },
  async getBackgrounds() {
    const res = await fetch("/api/backgrounds");
    return res.json();
  },
  async getQuestions() {
    const res = await fetch("/api/questions");
    return res.json();
  },
  async checkAnswer(slug, answer) {
    const res = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ slug, answer }),
    });
    return res.json();
  },
  async getLeaderboard() {
    const res = await fetch("/api/leaderboard");
    return res.json();
  },
  async submitScore(payload) {
    const res = await fetch("/api/leaderboard", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return res.json();
  },
};
