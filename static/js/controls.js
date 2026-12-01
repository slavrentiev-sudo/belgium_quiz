import { $, escapeHtml, state } from "./api.js";

export function renderAnswerControls(q, onEnterSubmit) {
  const area = $("answerArea");
  area.innerHTML = "";

  if (q.type === "choice") {
    const letters = ["A", "B", "C", "D", "E", "F"];
    q.options.forEach((opt, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option-btn";
      btn.innerHTML = `<span class="option-marker">${letters[idx] || idx + 1}</span><span>${escapeHtml(opt)}</span>`;
      btn.onclick = () => {
        if (state.answered) return;
        state.selectedSingle = opt;
        area.querySelectorAll(".option-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
      };
      area.appendChild(btn);
    });
    return;
  }

  if (q.type === "multi_select") {
    q.options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option-btn";
      btn.innerHTML = `<span class="option-marker">✓</span><span>${escapeHtml(opt)}</span>`;
      btn.onclick = () => {
        if (state.answered) return;
        if (state.selectedMulti.has(opt)) {
          state.selectedMulti.delete(opt);
          btn.classList.remove("selected");
        } else {
          state.selectedMulti.add(opt);
          btn.classList.add("selected");
        }
      };
      area.appendChild(btn);
    });
    return;
  }

  if (q.type === "order") {
    renderOrderList();
    return;
  }

  if (q.type === "number" || q.type === "open") {
    const row = document.createElement("div");
    row.className = "number-row";

    const input = document.createElement("input");
    input.type = q.type === "number" ? "number" : "text";
    input.id = "freeInput";
    input.placeholder = q.type === "number" ? "Enter a number..." : "Type your answer here...";
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !state.answered) onEnterSubmit();
    });
    row.appendChild(input);

    if (q.type === "number" && q.unit) {
      const span = document.createElement("span");
      span.className = "unit-label";
      span.textContent = q.unit;
      row.appendChild(span);
    }

    area.appendChild(row);
    setTimeout(() => input.focus(), 50);
  }
}

function renderOrderList() {
  const area = $("answerArea");
  area.innerHTML = "";

  state.orderList.forEach((item, idx) => {
    const row = document.createElement("div");
    row.className = "order-item";

    const left = document.createElement("div");
    left.className = "order-left";
    left.innerHTML = `<span class="order-rank">#${idx + 1}</span><span>${escapeHtml(item)}</span>`;

    const controls = document.createElement("div");
    controls.className = "order-controls";

    const upBtn = document.createElement("button");
    upBtn.type = "button";
    upBtn.className = "move-btn";
    upBtn.textContent = "↑";
    upBtn.disabled = idx === 0 || state.answered;
    upBtn.onclick = () => {
      [state.orderList[idx - 1], state.orderList[idx]] = [state.orderList[idx], state.orderList[idx - 1]];
      renderOrderList();
    };

    const downBtn = document.createElement("button");
    downBtn.type = "button";
    downBtn.className = "move-btn";
    downBtn.textContent = "↓";
    downBtn.disabled = idx === state.orderList.length - 1 || state.answered;
    downBtn.onclick = () => {
      [state.orderList[idx + 1], state.orderList[idx]] = [state.orderList[idx], state.orderList[idx + 1]];
      renderOrderList();
    };

    controls.append(upBtn, downBtn);
    row.append(left, controls);
    area.appendChild(row);
  });
}

export function collectUserAnswer(q) {
  if (q.type === "choice") return state.selectedSingle;
  if (q.type === "multi_select") return Array.from(state.selectedMulti);
  if (q.type === "order") return state.orderList;
  if (q.type === "number" || q.type === "open") {
    const el = $("freeInput");
    return el ? el.value.trim() : "";
  }
  return null;
}
