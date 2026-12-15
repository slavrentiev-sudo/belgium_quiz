from __future__ import annotations

import io
import os
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

PAGE_W, PAGE_H = A4
MARGIN_X = 24
MARGIN_Y = 20
COLS, ROWS = 2, 4
CARD_W = (PAGE_W - 2 * MARGIN_X) / COLS
CARD_H = (PAGE_H - 2 * MARGIN_Y) / ROWS

FONT_REG = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
for path_reg, path_bold in [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
]:
    if os.path.exists(path_reg) and os.path.exists(path_bold):
        pdfmetrics.registerFont(TTFont("CustomSans", path_reg))
        pdfmetrics.registerFont(TTFont("CustomSans-Bold", path_bold))
        FONT_REG, FONT_BOLD = "CustomSans", "CustomSans-Bold"
        break

YELLOW = colors.HexColor("#FDDA24")
RED = colors.HexColor("#EF3340")
BLACK = colors.HexColor("#1A1A1A")
GRAY = colors.HexColor("#666666")
LIGHT_BG = colors.HexColor("#F5F6F8")


def _draw_flag_bar(c: canvas.Canvas, x: float, y: float, w: float, h: float = 3.5) -> None:
    c.setFillColor(BLACK)
    c.rect(x, y, w / 3, h, fill=1, stroke=0)
    c.setFillColor(YELLOW)
    c.rect(x + w / 3, y, w / 3, h, fill=1, stroke=0)
    c.setFillColor(RED)
    c.rect(x + 2 * w / 3, y, w / 3, h, fill=1, stroke=0)


def _draw_cut_grid(c: canvas.Canvas) -> None:
    c.saveState()
    c.setStrokeColor(colors.HexColor("#CCCCCC"))
    c.setDash(3, 3)
    c.setLineWidth(0.6)
    for col in range(COLS + 1):
        x = MARGIN_X + col * CARD_W
        c.line(x, MARGIN_Y, x, PAGE_H - MARGIN_Y)
    for row in range(ROWS + 1):
        y = MARGIN_Y + row * CARD_H
        c.line(MARGIN_X, y, PAGE_W - MARGIN_X, y)
    c.restoreState()


def _wrapped_lines(text: str, font: str, size: float, width: float) -> list[str]:
    return simpleSplit(str(text), font, size, width) or [""]


def _draw_wrapped_lines(
    c: canvas.Canvas,
    lines: list[str],
    x: float,
    y: float,
    width: float,
    bottom: float,
    font: str,
    size: float,
    leading: float,
    max_lines: int | None = None,
) -> int:
    available = max(0, int((y - bottom) // leading) + 1)
    if max_lines is not None:
        available = min(available, max_lines)
    visible = lines[:available]
    if len(visible) < len(lines) and visible:
        last = visible[-1].rstrip()
        while last and pdfmetrics.stringWidth(last + "...", font, size) > width:
            last = last[:-1]
        visible[-1] = last + "..."
    c.saveState()
    path = c.beginPath()
    path.rect(x, bottom, width, max(0, y - bottom + size))
    c.clipPath(path, stroke=0, fill=0)
    c.setFont(font, size)
    for line in visible:
        c.drawString(x, y, line)
        y -= leading
    c.restoreState()
    return len(visible)


def _draw_front_card(c: canvas.Canvas, q: dict[str, Any], x: float, y: float) -> None:
    pad = 12
    inner_w = CARD_W - 2 * pad
    top = y + CARD_H - pad

    c.setFont(FONT_BOLD, 6.8)
    c.setFillColor(GRAY)
    c.drawString(x + pad, top - 8, str(q.get("category", "")).upper())

    badge = f"#{int(q.get('id', 0)):02d}"
    bw = 24
    c.setFillColor(YELLOW)
    c.roundRect(x + CARD_W - pad - bw, top - 11, bw, 11, 2, fill=1, stroke=0)
    c.setFillColor(BLACK)
    c.drawCentredString(x + CARD_W - pad - bw / 2, top - 8, badge)

    content_top = top - 23
    content_bottom = y + 31
    options = q.get("options") or []
    q_type = q.get("type", "choice")
    question = str(q["question"]).strip()

    def layout(size: float) -> tuple[list[str], list[Any], float]:
        leading = size * 1.28
        question_lines = _wrapped_lines(question, FONT_REG, size, inner_w)
        if len(options) >= 6:
            col_w = (inner_w - 8) / 2
            rows = []
            for idx in range(0, len(options), 2):
                row = []
                for col, option_idx in enumerate((idx, idx + 1)):
                    if option_idx >= len(options):
                        row.append((col, []))
                        continue
                    prefix = f"{option_idx + 1}. " if q_type == "multi_select" else "• "
                    text = f"{prefix}{options[option_idx]}"
                    row.append((col, _wrapped_lines(text, FONT_REG, size, col_w)))
                rows.append(row)
            height = len(question_lines) * leading + (3 if rows else 0)
            height += sum(max((len(lines) for _, lines in row), default=1) * leading + 2 for row in rows)
            return question_lines, rows, height

        option_lines = []
        height = len(question_lines) * leading + (3 if options else 0)
        option_font = FONT_REG if q_type == "order" else FONT_BOLD
        for idx, option in enumerate(options):
            prefix = "• " if q_type == "order" else f"{'ABCDE'[idx] if idx < 5 else idx + 1}) "
            lines = _wrapped_lines(f"{prefix}{option}", option_font, size, inner_w)
            option_lines.append(lines)
            height += len(lines) * leading + 1.5
        return question_lines, option_lines, height

    size = 8.0
    question_lines, option_layout, content_height = layout(size)
    while content_height > content_top - content_bottom and size > 5.0:
        size = max(5.0, size - 0.25)
        question_lines, option_layout, content_height = layout(size)

    c.setFillColor(BLACK)
    leading = size * 1.28
    cur_y = content_top
    c.setFillColor(BLACK)
    question_count = _draw_wrapped_lines(
        c, question_lines, x + pad, cur_y, inner_w, content_bottom,
        FONT_REG, size, leading,
    )
    cur_y -= question_count * leading + (3 if options else 0)

    if options:
        if len(options) >= 6:
            col_w = (inner_w - 8) / 2
            for row in option_layout:
                row_lines = max((len(lines) for _, lines in row), default=1)
                for col, lines in row:
                    _draw_wrapped_lines(
                        c, lines, x + pad + col * (col_w + 8), cur_y,
                        col_w, content_bottom, FONT_REG, size, leading,
                    )
                cur_y -= row_lines * leading + 2
        else:
            for lines in option_layout:
                count = _draw_wrapped_lines(
                    c, lines, x + pad, cur_y, inner_w, content_bottom,
                    FONT_BOLD if q_type != "order" else FONT_REG,
                    size, leading,
                )
                cur_y -= count * leading + 1.5

    foot_y = y + 12
    c.setFont(FONT_BOLD, 6.2)
    c.setFillColor(GRAY)
    c.drawString(x + pad, foot_y, "OPENWAY • BELGIUM TRIVIA")
    c.drawRightString(x + CARD_W - pad, foot_y, "QUESTION")
    _draw_flag_bar(c, x + pad, y + 5, inner_w, 3.5)


def _draw_back_card(c: canvas.Canvas, q: dict[str, Any], x: float, y: float) -> None:
    pad = 12
    inner_w = CARD_W - 2 * pad
    top = y + CARD_H - pad

    c.setFont(FONT_BOLD, 6.8)
    c.setFillColor(GRAY)
    c.drawString(x + pad, top - 8, str(q.get("category", "")).upper())

    badge = f"#{int(q.get('id', 0)):02d}"
    bw = 24
    c.setFillColor(YELLOW)
    c.roundRect(x + CARD_W - pad - bw, top - 11, bw, 11, 2, fill=1, stroke=0)
    c.setFillColor(BLACK)
    c.drawCentredString(x + CARD_W - pad - bw / 2, top - 8, badge)

    cur_y = top - 22
    c.setFont(FONT_BOLD, 6.8)
    c.setFillColor(RED)
    c.drawString(x + pad, cur_y, "ANSWER")

    ans = q.get("answer_display") or q.get("answer")
    if isinstance(ans, list):
        ans_text = " → ".join(str(a) for a in ans) if q.get("type") == "order" else ", ".join(str(a) for a in ans)
    else:
        ans_text = str(ans)

    content_bottom = y + 31
    answer_y = cur_y - 11
    answer_lines = _wrapped_lines(ans_text, FONT_BOLD, 8.2, inner_w)
    reserved_fact_height = 22
    max_answer_lines = max(1, int((answer_y - content_bottom - reserved_fact_height) // 10.5))
    answer_count = min(len(answer_lines), max_answer_lines)
    while answer_count > 1 and (answer_count * 10.5 > answer_y - content_bottom - reserved_fact_height):
        answer_count -= 1
    c.setFillColor(BLACK)
    answer_count = _draw_wrapped_lines(
        c, answer_lines, x + pad, answer_y, inner_w,
        content_bottom + reserved_fact_height, FONT_BOLD, 8.2, 10.5,
        max_lines=max_answer_lines,
    )

    fact_top = max(content_bottom + reserved_fact_height, answer_y - answer_count * 10.5 - 5)
    box_h = fact_top - content_bottom
    c.setFillColor(LIGHT_BG)
    c.roundRect(x + pad, content_bottom, inner_w, box_h, 3, fill=1, stroke=0)

    fact = f"FUN FACT: {str(q.get('fun_fact', '')).strip()}"
    fact_lines = simpleSplit(fact, FONT_REG, 7.3, inner_w - 10)
    fact_y = fact_top - 9
    max_fact_lines = max(0, int((fact_y - content_bottom - 4) // 9.3) + 1)
    c.setFont(FONT_REG, 7.3)
    c.setFillColor(BLACK)
    _draw_wrapped_lines(
        c, fact_lines, x + pad + 5, fact_y, inner_w - 10,
        content_bottom + 4, FONT_REG, 7.3, 9.3, max_lines=max_fact_lines,
    )

    foot_y = y + 12
    c.setFont(FONT_BOLD, 6.2)
    c.setFillColor(GRAY)
    c.drawString(x + pad, foot_y, "OPENWAY • BELGIUM TRIVIA")
    c.drawRightString(x + CARD_W - pad, foot_y, "ANSWER")
    _draw_flag_bar(c, x + pad, y + 5, inner_w, 3.5)


def generate_cards_pdf(questions: list[dict[str, Any]]) -> io.BytesIO:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    per_page = COLS * ROWS

    for start in range(0, len(questions), per_page):
        batch = questions[start : start + per_page]

        # Лицевая сторона (вопросы)
        _draw_cut_grid(c)
        for idx, q in enumerate(batch):
            col = idx % COLS
            row = idx // COLS
            x = MARGIN_X + col * CARD_W
            y = PAGE_H - MARGIN_Y - (row + 1) * CARD_H
            _draw_front_card(c, q, x, y)
        c.showPage()

        # Оборотная сторона (зеркально для двусторонней печати по длинному краю)
        _draw_cut_grid(c)
        for idx, q in enumerate(batch):
            col = (COLS - 1) - (idx % COLS)
            row = idx // COLS
            x = MARGIN_X + col * CARD_W
            y = PAGE_H - MARGIN_Y - (row + 1) * CARD_H
            _draw_back_card(c, q, x, y)
        c.showPage()

    c.save()
    buf.seek(0)
    return buf
