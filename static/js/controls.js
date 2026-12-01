import { $, escapeHtml, state } from "./api.js?v=6";

export function renderAnswerControls(q, onEnterSubmit) {
  const area = $("answerArea");
  area.innerHTML = "";
  area.style.touchAction = "";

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
    area.style.touchAction = "none";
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
    row.dataset.value = item;

    row.innerHTML = `
      <div class="order-left">
        <span class="order-rank">#${idx + 1}</span>
        <span class="order-label">${escapeHtml(item)}</span>
      </div>
      <div class="drag-handle" aria-label="Drag to reorder">⋮⋮</div>
    `;

    attachDragBehavior(row, area);
    area.appendChild(row);
  });
}

function updateOrderRanks(area) {
  const rows = Array.from(area.querySelectorAll(".order-item"));
  state.orderList = rows.map((r) => r.dataset.value);
  rows.forEach((r, idx) => {
    const rankEl = r.querySelector(".order-rank");
    if (rankEl) rankEl.textContent = `#${idx + 1}`;
  });
}

function attachDragBehavior(row, area) {
  let startY = 0;

  const onMove = (clientY) => {
    const deltaY = clientY - startY;
    row.style.transform = `translateY(${deltaY}px) scale(1.02)`;

    const siblings = Array.from(area.querySelectorAll(".order-item:not(.dragging)"));
    for (const sib of siblings) {
      const rect = sib.getBoundingClientRect();
      const midY = rect.top + rect.height / 2;
      const rowRect = row.getBoundingClientRect();
      const rowMidY = rowRect.top + rowRect.height / 2;

      if (rowMidY < midY && row.compareDocumentPosition(sib) & Node.DOCUMENT_POSITION_PRECEDING) {
        const beforeTop = row.getBoundingClientRect().top;
        area.insertBefore(row, sib);
        const afterTop = row.getBoundingClientRect().top;
        startY += afterTop - beforeTop;
        row.style.transform = `translateY(${clientY - startY}px) scale(1.02)`;
        updateOrderRanks(area);
        break;
      } else if (rowMidY > midY && row.compareDocumentPosition(sib) & Node.DOCUMENT_POSITION_FOLLOWING) {
        const beforeTop = row.getBoundingClientRect().top;
        area.insertBefore(row, sib.nextSibling);
        const afterTop = row.getBoundingClientRect().top;
        startY += afterTop - beforeTop;
        row.style.transform = `translateY(${clientY - startY}px) scale(1.02)`;
        updateOrderRanks(area);
        break;
      }
    }
  };

  const cleanup = () => {
    row.classList.remove("dragging");
    row.style.transform = "";
    window.removeEventListener("pointermove", handlePointerMove);
    window.removeEventListener("pointerup", cleanup);
    window.removeEventListener("pointercancel", cleanup);
    updateOrderRanks(area);
  };

  const handlePointerMove = (e) => {
    e.preventDefault();
    onMove(e.clientY);
  };

  row.addEventListener("pointerdown", (e) => {
    if (state.answered) return;
    if (e.pointerType === "mouse" && e.button !== 0) return;

    e.preventDefault();
    startY = e.clientY;
    row.classList.add("dragging");
    row.style.transform = "scale(1.02)";

    window.addEventListener("pointermove", handlePointerMove, { passive: false });
    window.addEventListener("pointerup", cleanup);
    window.addEventListener("pointercancel", cleanup);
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
