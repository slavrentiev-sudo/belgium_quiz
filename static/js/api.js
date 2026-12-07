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
async function fetchWithTimeout(url, options = {}, timeoutMs = 7000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, { ...options, signal: controller.signal });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  async getStatus() {
    return fetchWithTimeout("/api/status");
  },
  async getBackgrounds() {
    return fetchWithTimeout("/api/backgrounds");
  },
  async getQuestions() {
    return fetchWithTimeout("/api/questions", {}, 10000);
  },
  async checkAnswer(slug, answer, runId) {
    const payload = {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ slug, answer, run_id: runId }),
    };
    try {
      return await fetchWithTimeout("/api/check", payload, 7000);
    } catch (err) {
      return await fetchWithTimeout("/api/check", payload, 8000);
    }
  },
  async getLeaderboard() {
    return fetchWithTimeout("/api/leaderboard");
  },
  async submitScore(payload) {
    return fetchWithTimeout("/api/leaderboard", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
};
