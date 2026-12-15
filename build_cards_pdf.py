import glob
import os
import re
import yaml
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from cards_pdf import generate_cards_pdf

PAGE_W, PAGE_H = A4
MARGIN_X = 24
MARGIN_Y = 20
COLS, ROWS = 2, 4
CARD_W = (PAGE_W - 2 * MARGIN_X) / COLS
CARD_H = (PAGE_H - 2 * MARGIN_Y) / ROWS

# Пытаемся подключить системный шрифт с поддержкой кириллицы (DejaVu / Arial)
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


def load_questions():
    items = []
    for path in sorted(glob.glob("data/[0-9][0-9]_*.yaml")):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            if isinstance(data, dict) and "id" in data:
                items.append(data)
    items.sort(key=lambda x: int(x["id"]))
    return items


def draw_flag_bar(c, x, y, w, h=4):
    c.setFillColor(BLACK)
    c.rect(x, y, w / 3, h, fill=1, stroke=0)
    c.setFillColor(YELLOW)
    c.rect(x + w / 3, y, w / 3, h, fill=1, stroke=0)
    c.setFillColor(RED)
    c.rect(x + 2 * w / 3, y, w / 3, h, fill=1, stroke=0)


def draw_cut_grid(c):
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


def draw_front_card(c, q, x, y):
    pad = 12
    inner_w = CARD_W - 2 * pad
    top = y + CARD_H - pad

    # Категория и номер
    c.setFont(FONT_BOLD, 6.8)
    c.setFillColor(GRAY)
    c.drawString(x + pad, top - 8, str(q.get("category", "")).upper())

    badge = f"#{int(q['id']):02d}"
    bw = 24
    c.setFillColor(YELLOW)
    c.roundRect(x + CARD_W - pad - bw, top - 11, bw, 11, 2, fill=1, stroke=0)
    c.setFillColor(BLACK)
    c.drawCentredString(x + CARD_W - pad - bw / 2, top - 8, badge)

    # Вопрос
    cur_y = top - 23
    c.setFont(FONT_REG, 8.0)
    c.setFillColor(BLACK)
    for line in simpleSplit(str(q["question"]).strip(), FONT_REG, 8.0, inner_w):
        c.drawString(x + pad, cur_y, line)
        cur_y -= 10.2

    cur_y -= 3
    options = q.get("options") or []
    q_type = q.get("type", "choice")

    if options:
        if len(options) >= 6:
            # В 2 колонки (для #01 и #16)
            col_w = inner_w / 2
            for idx, opt in enumerate(options):
                col_i = idx % 2
                row_i = idx // 2
                ox = x + pad + col_i * col_w
                oy = cur_y - row_i * 11
                prefix = f"{idx + 1}. " if q_type == "multi_select" else "• "
                c.setFont(FONT_REG, 7.6)
                c.drawString(ox, oy, f"{prefix}{opt}")
        else:
            letters = ["A)", "B)", "C)", "D)", "E)"]
            for idx, opt in enumerate(options):
                prefix = "• " if q_type == "order" else f"{letters[idx]} "
                lines = simpleSplit(f"{prefix}{opt}", FONT_REG, 7.6, inner_w)
                for li, line in enumerate(lines):
                    c.setFont(FONT_BOLD if li == 0 and q_type != "order" else FONT_REG, 7.6)
                    c.drawString(x + pad, cur_y, line)
                    cur_y -= 9.5
                cur_y -= 1.5

    # Подвал карточки
    foot_y = y + 12
    c.setFont(FONT_BOLD, 6.2)
    c.setFillColor(GRAY)
    c.drawString(x + pad, foot_y, "BELGIUM TRIVIA")
    c.drawRightString(x + CARD_W - pad, foot_y, "QUESTION")
    draw_flag_bar(c, x + pad, y + 5, inner_w, 3.5)


def draw_back_card(c, q, x, y):
    pad = 12
    inner_w = CARD_W - 2 * pad
    top = y + CARD_H - pad

    c.setFont(FONT_BOLD, 6.8)
    c.setFillColor(GRAY)
    c.drawString(x + pad, top - 8, str(q.get("category", "")).upper())

    badge = f"#{int(q['id']):02d}"
    bw = 24
    c.setFillColor(YELLOW)
    c.roundRect(x + CARD_W - pad - bw, top - 11, bw, 11, 2, fill=1, stroke=0)
    c.setFillColor(BLACK)
    c.drawCentredString(x + CARD_W - pad - bw / 2, top - 8, badge)

    cur_y = top - 22
    c.setFont(FONT_BOLD, 6.8)
    c.setFillColor(RED)
    c.drawString(x + pad, cur_y, "ANSWER")
    cur_y -= 11

    ans = q.get("answer_display") or q.get("answer")
    if isinstance(ans, list):
        ans_text = " → ".join(str(a) for a in ans) if q.get("type") == "order" else ", ".join(str(a) for a in ans)
    else:
        ans_text = str(ans)

    c.setFont(FONT_BOLD, 8.2)
    c.setFillColor(BLACK)
    for line in simpleSplit(ans_text, FONT_BOLD, 8.2, inner_w):
        c.drawString(x + pad, cur_y, line)
        cur_y -= 10.5

    cur_y -= 4
    fact = f"FUN FACT: {str(q.get('fun_fact', '')).strip()}"
    fact_lines = simpleSplit(fact, FONT_REG, 7.3, inner_w - 10)
    box_h = len(fact_lines) * 9.3 + 10

    c.setFillColor(LIGHT_BG)
    c.roundRect(x + pad, cur_y - box_h + 7, inner_w, box_h, 3, fill=1, stroke=0)

    fy = cur_y - 3
    c.setFont(FONT_REG, 7.3)
    c.setFillColor(BLACK)
    for line in fact_lines:
        c.drawString(x + pad + 5, fy, line)
        fy -= 9.3

    foot_y = y + 12
    c.setFont(FONT_BOLD, 6.2)
    c.setFillColor(GRAY)
    c.drawString(x + pad, foot_y, "BELGIUM TRIVIA")
    c.drawRightString(x + CARD_W - pad, foot_y, "ANSWER")
    draw_flag_bar(c, x + pad, y + 5, inner_w, 3.5)


def build_batch(batch, filename):
    c = canvas.Canvas(filename, pagesize=A4)
    # Лицевая сторона
    draw_cut_grid(c)
    for idx, q in enumerate(batch):
        col = idx % COLS
        row = idx // COLS
        x = MARGIN_X + col * CARD_W
        y = PAGE_H - MARGIN_Y - (row + 1) * CARD_H
        draw_front_card(c, q, x, y)
    c.showPage()

    # Оборотная сторона (зеркально по горизонтали для двусторонней печати по длинному краю)
    draw_cut_grid(c)
    for idx, q in enumerate(batch):
        col = (COLS - 1) - (idx % COLS)
        row = idx // COLS
        x = MARGIN_X + col * CARD_W
        y = PAGE_H - MARGIN_Y - (row + 1) * CARD_H
        draw_back_card(c, q, x, y)
    c.showPage()
    c.save()
    print("Saved:", filename)


if __name__ == "__main__":
    qs = load_questions()
    batches = [
        (qs[0:8], "belgium_trivia_cards_01_08.pdf"),
        (qs[8:16], "belgium_trivia_cards_09_16.pdf"),
        (qs[16:24], "belgium_trivia_cards_17_24.pdf"),
        (qs[24:30], "belgium_trivia_cards_25_30.pdf"),
    ]
    for b, fname in batches:
        if b:
            pdf_buf = generate_cards_pdf(b)
            with open(fname, "wb") as f:
                f.write(pdf_buf.getvalue())
