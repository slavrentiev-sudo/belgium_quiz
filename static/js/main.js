import { $, api, escapeHtml, shuffleArray, state, TYPE_LABELS } from "./api.js";
import { collectUserAnswer, renderAnswerControls } from "./controls.js";

const SESSION_KEY = "be_quiz_active_session";

function saveSession() {
  if (!state.questions || state.questions.length === 0) return;
  const payload = {
    playerName: state.playerName,
    questions: state.questions,
    currentIndex: state.currentIndex,
    score: state.score,
    elapsedMs: performance.now() - state.startTime,
  };
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(payload));
}

function clearSession() {
  sessionStorage.removeItem(SESSION_KEY);
}

function restoreSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (!raw) return false;
    const saved = JSON.parse(raw);
    if (!saved || !Array.isArray(saved.questions) || saved.questions.length === 0) return false;
    if (saved.currentIndex >= saved.questions.length) return false;

    state.playerName = saved.playerName || "Anonymous";
    state.questions = saved.questions;
    state.currentIndex = saved.currentIndex;
    state.score = saved.score || 0;
    state.startTime = performance.now() - (saved.elapsedMs || 0);

    $("startScreen").classList.add("hidden");
    $("resultScreen").classList.add("hidden");
    $("quizScreen").classList.remove("hidden");
    renderQuestion();
    return true;
  } catch {
    clearSession();
    return false;
  }
}

function resolveNotBefore(list) {
  const deck = [...list];
  const maxPasses = deck.length * deck.length;
  let moved = true;
  let passes = 0;

  while (moved && passes < maxPasses) {
    moved = false;
    passes += 1;
    for (let i = 0; i < deck.length; i++) {
      const reqId = deck[i].not_before;
      if (reqId === undefined || reqId === null) continue;
      const prereqIdx = deck.findIndex((q) => String(q.id) === String(reqId));
      if (prereqIdx !== -1 && i < prereqIdx) {
        const [card] = deck.splice(i, 1);
        const newPrereqIdx = deck.findIndex((q) => String(q.id) === String(reqId));
        const minPos = newPrereqIdx + 1;
        const insertPos = minPos + Math.floor(Math.random() * (deck.length - minPos + 1));
        deck.splice(insertPos, 0, card);
        moved = true;
        break;
      }
    }
  }
  return deck;
}

function applyRandomBackground() {
  const el = $("pageBg");
  if (!el || !state.backgrounds.length) return;
  const pool =
    state.backgrounds.length > 1
      ? state.backgrounds.filter((url) => url !== state.lastBg)
      : state.backgrounds;
  const chosen = pool[Math.floor(Math.random() * pool.length)];
  state.lastBg = chosen;
  el.style.backgroundImage = `url("${chosen}")`;
}

function renderYamlErrors(errors) {
  const box = $("yamlErrors");
  if (!errors || errors.length === 0) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }
  box.classList.remove("hidden");
  box.innerHTML = `<strong>YAML syntax issue in data/:</strong><br>` + errors.map(escapeHtml).join("<br>");
}

async function fetchStatus() {
  try {
    const data = await api.getStatus();
    $("questionCount").textContent = `${data.count} question${data.count === 1 ? "" : "s"} loaded`;
    renderYamlErrors(data.errors);
  } catch {
    $("questionCount").textContent = "Server offline";
  }
}

async function startQuiz() {
  const data = await api.getQuestions();
  renderYamlErrors(data.errors);

  if (!data.questions || data.questions.length === 0) {
    alert("No valid YAML questions found in data/ folder!");
    return;
  }

  state.playerName = $("playerName").value.trim() || "Anonymous";
  localStorage.setItem("be_quiz_name", state.playerName);

  const preparedQuestions = data.questions.map((q) => {
    if (Array.isArray(q.options) && q.options.length > 1) {
      return { ...q, options: shuffleArray(q.options) };
    }
    return q;
  });

  const shuffled = $("shuffleToggle").checked ? shuffleArray(preparedQuestions) : preparedQuestions;
  state.questions = resolveNotBefore(shuffled);
  state.currentIndex = 0;
  state.score = 0;
  state.startTime = performance.now();

  saveSession();

  $("startScreen").classList.add("hidden");
  $("resultScreen").classList.add("hidden");
  $("quizScreen").classList.remove("hidden");
  renderQuestion();
}

function renderQuestion() {
  const q = state.questions[state.currentIndex];
  const total = state.questions.length;

  state.answered = false;
  state.selectedSingle = null;
  state.selectedMulti = new Set();
  state.orderList = q.options ? [...q.options] : [];

  $("progressText").textContent = `Card ${state.currentIndex + 1} / ${total}`;
  $("scoreBadge").textContent = `🏆 Score: ${state.score}`;
  $("progressFill").style.width = `${(state.currentIndex / total) * 100}%`;
  $("qCategory").textContent = q.category || "Belgium Trivia";
  $("qTypeHint").textContent = TYPE_LABELS[q.type] || q.type;
  $("qText").textContent = q.question;
  $("cardNumberFooter").textContent = `#${String(q.id || state.currentIndex + 1).padStart(2, "0")}`;

  applyRandomBackground();

  if (q.hint) {
    $("qHint").textContent = `Hint: ${q.hint}`;
    $("qHint").classList.remove("hidden");
  } else {
    $("qHint").classList.add("hidden");
  }

  $("feedbackBox").classList.add("hidden");
  $("submitAnswerBtn").classList.remove("hidden");
  $("submitAnswerBtn").disabled = false;
  $("nextBtn").classList.add("hidden");
  $("nextBtn").textContent = state.currentIndex === total - 1 ? "Finish & See Leaderboard" : "Next Card →";

  renderAnswerControls(q, submitAnswer);
}

async function submitAnswer() {
  if (state.answered) return;
  const q = state.questions[state.currentIndex];
  const userAnswer = collectUserAnswer(q);

  const isEmpty =
    (q.type === "choice" && !userAnswer) ||
    (q.type === "multi_select" && userAnswer.length === 0) ||
    ((q.type === "number" || q.type === "open") && !userAnswer);

  if (isEmpty) {
    alert("Please provide an answer first!");
    return;
  }

  $("submitAnswerBtn").disabled = true;
  const result = await api.checkAnswer(q.slug, userAnswer);

  state.answered = true;
  if (result.correct) {
    state.score += 1;
    $("scoreBadge").textContent = `🏆 Score: ${state.score}`;
  }
  saveSession();

  $("answerArea").querySelectorAll("button, input").forEach((el) => (el.disabled = true));

  const fb = $("feedbackBox");
  fb.classList.remove("hidden", "correct", "wrong");
  fb.classList.add(result.correct ? "correct" : "wrong");
  $("feedbackTitle").textContent = result.correct ? "✅ Correct!" : "❌ Incorrect";
  $("feedbackNote").textContent = result.note || "";
  $("correctAnswerText").textContent = result.correct_answer || "";
  $("funFactText").textContent = result.fun_fact ? `💡 ${result.fun_fact}` : "";

  $("submitAnswerBtn").classList.add("hidden");
  $("nextBtn").classList.remove("hidden");
  $("progressFill").style.width = `${((state.currentIndex + 1) / state.questions.length) * 100}%`;
}

async function openLeaderboardOverlay(fromQuiz = false) {
  const board = await api.getLeaderboard();
  $("startScreen").classList.add("hidden");
  $("quizScreen").classList.add("hidden");
  $("resultScreen").classList.remove("hidden");
  $("finalSummary").classList.add("hidden");
  if (fromQuiz) {
    $("backToGameBtn").classList.remove("hidden");
  } else {
    $("backToGameBtn").classList.add("hidden");
  }
  renderLeaderboard(board);
}

async function finishQuiz() {
  const elapsedSec = (performance.now() - state.startTime) / 1000;
  const total = state.questions.length;

  clearSession();

  $("quizScreen").classList.add("hidden");
  $("resultScreen").classList.remove("hidden");
  $("finalSummary").classList.remove("hidden");
  $("backToGameBtn").classList.add("hidden");
  $("finalTitle").textContent = `Well played, ${state.playerName}!`;
  $("finalStats").textContent = `You scored ${state.score} out of ${total} in ${elapsedSec.toFixed(1)}s.`;
  applyRandomBackground();

  const board = await api.submitScore({
    player_name: state.playerName,
    score: state.score,
    total,
    time_sec: elapsedSec,
  });
  renderLeaderboard(board);
}

function renderLeaderboard(board) {
  const tbody = $("leaderboardBody");
  if (!board || board.length === 0) {
    tbody.innerHTML = `<tr><td colspan="4" class="muted">No scores yet. Be the first!</td></tr>`;
    return;
  }
  tbody.innerHTML = board
    .map(
      (row, i) => `
      <tr>
        <td>${i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : i + 1}</td>
        <td><strong>${escapeHtml(row.name)}</strong></td>
        <td>${row.score} / ${row.total}</td>
        <td>${row.time_sec}s</td>
      </tr>`
    )
    .join("");
}

window.addEventListener("DOMContentLoaded", async () => {
  const savedName = localStorage.getItem("be_quiz_name");
  if (savedName) $("playerName").value = savedName;

  await fetchStatus();
  try {
    state.backgrounds = await api.getBackgrounds();
    applyRandomBackground();
  } catch {
    // Ignore if backgrounds endpoint unavailable
  }

  restoreSession();

  $("reloadBtn").onclick = fetchStatus;
  $("startBtn").onclick = startQuiz;
  $("submitAnswerBtn").onclick = submitAnswer;
  $("scoreBadge").onclick = () => openLeaderboardOverlay(true);
  $("backToGameBtn").onclick = () => {
    $("resultScreen").classList.add("hidden");
    $("quizScreen").classList.remove("hidden");
  };
  $("nextBtn").onclick = () => {
    if (state.currentIndex < state.questions.length - 1) {
      state.currentIndex += 1;
      saveSession();
      renderQuestion();
    } else {
      finishQuiz();
    }
  };
  $("viewLeaderboardBtn").onclick = () => openLeaderboardOverlay(false);
  $("playAgainBtn").onclick = () => {
    clearSession();
    $("resultScreen").classList.add("hidden");
    $("startScreen").classList.remove("hidden");
    applyRandomBackground();
    fetchStatus();
  };
});
