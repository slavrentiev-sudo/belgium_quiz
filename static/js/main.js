import { $, api, escapeHtml, shuffleArray, state, TYPE_LABELS } from "./api.js?v=6";
import { collectUserAnswer, renderAnswerControls } from "./controls.js?v=6";

const SESSION_KEY = "be_quiz_active_session";

function makeRunId() {
  const bytes = new Uint8Array(18);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function saveSession() {
  if (!state.questions || state.questions.length === 0) return;
  const payload = {
    runId: state.runId,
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

    state.runId = /^[A-Za-z0-9_-]{16,128}$/.test(saved.runId || "")
      ? saved.runId
      : makeRunId();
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

    if (state.questions && state.questions.length > 0 && !$("quizScreen").classList.contains("hidden")) {
      const fresh = await api.getQuestions();
      if (fresh.questions && fresh.questions.length > 0) {
        const bySlug = new Map(fresh.questions.map((q) => [q.slug, q]));
        state.questions = state.questions.map((oldQ) => {
          const updated = bySlug.get(oldQ.slug);
          if (!updated) return oldQ;
          return {
            ...updated,
            options: Array.isArray(updated.options) && updated.options.length > 1
              ? shuffleArray(updated.options)
              : updated.options,
          };
        });
        saveSession();
        renderQuestion();
      }
    }
  } catch {
    $("questionCount").textContent = "Server offline";
  }
}

async function startQuiz() {
  const startBtn = $("startBtn");
  startBtn.disabled = true;
  startBtn.textContent = "Loading deck...";

  try {
    const data = await api.getQuestions();
    renderYamlErrors(data.errors);

    if (!data.questions || data.questions.length === 0) {
      alert("No valid YAML questions found in data/ folder!");
      return;
    }

    state.runId = makeRunId();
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
  } catch {
    alert("Connection hiccup while loading cards. Please tap Draw First Card again.");
  } finally {
    startBtn.disabled = false;
    startBtn.textContent = "Draw First Card";
  }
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

  const hintBtn = $("hintToggleBtn");
  const hintBox = $("qHint");
  hintBox.classList.add("hidden");

  if (q.hint) {
    hintBtn.classList.remove("hidden");
    hintBox.textContent = `💡 ${q.hint}`;
    hintBtn.onclick = () => {
      hintBtn.classList.add("hidden");
      hintBox.classList.remove("hidden");
    };
  } else {
    hintBtn.classList.add("hidden");
    hintBox.textContent = "";
  }

  $("feedbackBox").classList.add("hidden");
  $("funMediaRow").innerHTML = "";
  $("funMediaRow").classList.add("hidden");
  $("submitAnswerBtn").classList.remove("hidden");
  $("submitAnswerBtn").disabled = false;
  $("submitAnswerBtn").textContent = "Flip & Check";
  $("nextBtn").classList.add("hidden");
  $("nextBtn").textContent = state.currentIndex === total - 1 ? "Finish & See Leaderboard" : "Next Card →";

  renderAnswerControls(q, submitAnswer);
}

let isSubmitting = false;

async function syncProgressToLeaderboard() {
  const elapsedSec = (performance.now() - state.startTime) / 1000;
  const total = state.questions.length;
  const answered = Math.min(state.currentIndex + 1, total);

  return api.submitScore({
    player_name: state.playerName,
    score: state.score,
    answered,
    total,
    time_sec: elapsedSec,
    run_id: state.runId || makeRunId(),
  });
}
async function submitAnswer() {
  if (state.answered || isSubmitting) return;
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

  isSubmitting = true;
  const submitBtn = $("submitAnswerBtn");
  submitBtn.disabled = true;
  submitBtn.textContent = "Checking...";

  try {
    const result = await api.checkAnswer(q.slug, userAnswer, state.runId);

    state.answered = true;
    if (result.correct) {
      state.score += 1;
      $("scoreBadge").textContent = `🏆 Score: ${state.score}`;
    }
    saveSession();
    syncProgressToLeaderboard().catch(() => {});

    $("answerArea").querySelectorAll("button, input").forEach((el) => (el.disabled = true));

    const fb = $("feedbackBox");
    fb.classList.remove("hidden", "correct", "wrong");
    fb.classList.add(result.correct ? "correct" : "wrong");
    $("feedbackTitle").textContent = result.correct ? "✅ Correct!" : "❌ Incorrect";
    $("feedbackNote").textContent = result.note || "";
    $("correctAnswerText").textContent = result.correct_answer || "";
    $("funFactText").textContent = result.fun_fact ? `💡 ${result.fun_fact}` : "";

    const mediaRow = $("funMediaRow");
    mediaRow.innerHTML = "";
    mediaRow.classList.add("hidden");

    if (result.fun_iframe) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fun-link-btn";
      btn.textContent = result.fun_link_text || "🎨 View artwork";
      btn.onclick = () => openPageModal(result.fun_iframe, result.fun_link_text || "");
      mediaRow.appendChild(btn);
      mediaRow.classList.remove("hidden");
    } else if (result.fun_image) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fun-link-btn";
      btn.textContent = result.fun_link_text || "🖼️ View picture";
      btn.onclick = () => openImageModal(result.fun_image, result.fun_link_text || "");
      mediaRow.appendChild(btn);
      mediaRow.classList.remove("hidden");
    } else if (result.fun_link) {
      const a = document.createElement("a");
      a.href = result.fun_link;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.className = "fun-link-btn";
      a.textContent = result.fun_link_text || "🔗 Learn more";
      mediaRow.appendChild(a);
      mediaRow.classList.remove("hidden");
    }

    submitBtn.classList.add("hidden");
    $("nextBtn").classList.remove("hidden");
    $("progressFill").style.width = `${((state.currentIndex + 1) / state.questions.length) * 100}%`;
  } catch {
    submitBtn.disabled = false;
    submitBtn.textContent = "Retry Flip & Check";
    alert("Network timeout on mobile connection. Tap 'Retry Flip & Check'!");
  } finally {
    isSubmitting = false;
  }
}

function openImageModal(src, caption = "") {
  const content = $("imageModal").querySelector(".image-modal-content");
  $("imageModalFrame").hidden = true;
  $("imageModalFrame").src = "";
  $("imageModalExternalLink").hidden = true;
  content.classList.remove("iframe-mode");
  $("imageModalImg").hidden = false;
  $("imageModalImg").src = src;
  $("imageModalCaption").textContent = caption;
  $("imageModal").classList.remove("hidden");
}

function openPageModal(url, caption = "") {
  const content = $("imageModal").querySelector(".image-modal-content");
  $("imageModalImg").hidden = true;
  $("imageModalImg").src = "";
  $("imageModalCaption").textContent = caption;
  $("imageModalFrame").src = url;
  $("imageModalFrame").hidden = false;
  $("imageModalExternalLink").href = url;
  $("imageModalExternalLink").hidden = false;
  content.classList.add("iframe-mode");
  $("imageModal").classList.remove("hidden");
}

function closeImageModal() {
  $("imageModal").classList.add("hidden");
  $("imageModalImg").src = "";
  $("imageModalFrame").src = "";
  $("imageModalFrame").hidden = true;
  $("imageModalExternalLink").hidden = true;
  $("imageModal").querySelector(".image-modal-content").classList.remove("iframe-mode");
}

async function openLeaderboardOverlay(fromQuiz = false) {
  try {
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
  } catch {
    alert("Could not load leaderboard right now. Please try again.");
  }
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

  try {
    const board = await api.submitScore({
      player_name: state.playerName,
      score: state.score,
      answered: total,
      total,
      time_sec: elapsedSec,
      run_id: state.runId || makeRunId(),
    });
    renderLeaderboard(board);
  } catch {
    $("leaderboardBody").innerHTML = `<tr><td colspan="4" class="muted">Could not sync score due to network error.</td></tr>`;
  }
}

function renderLeaderboard(board) {
  const tbody = $("leaderboardBody");
  if (!board || board.length === 0) {
    tbody.innerHTML = `<tr><td colspan="4" class="muted">No scores yet. Be the first!</td></tr>`;
    return;
  }
  tbody.innerHTML = board
    .map((row, i) => {
      const doneNote =
        typeof row.answered === "number" && row.answered < row.total
          ? ` <span class="muted">(${row.answered}/${row.total} done)</span>`
          : "";
      return `
      <tr>
        <td>${i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : i + 1}</td>
        <td><strong>${escapeHtml(row.name)}</strong></td>
        <td>${row.score} / ${row.total}${doneNote}</td>
        <td>${row.time_sec}s</td>
      </tr>`;
    })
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
  $("viewLeaderboardBtn").onclick = () => { const inQuiz = !$("quizScreen").classList.contains("hidden"); openLeaderboardOverlay(inQuiz); };
  $("playAgainBtn").onclick = () => {
    clearSession();
    $("resultScreen").classList.add("hidden");
    $("startScreen").classList.remove("hidden");
    applyRandomBackground();
    fetchStatus();
  };

  $("closeImageModalBtn").onclick = closeImageModal;
  $("imageModalBackdrop").onclick = closeImageModal;
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeImageModal();
  });
});
