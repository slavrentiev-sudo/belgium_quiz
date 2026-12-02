from __future__ import annotations
from flask import Flask, jsonify, request, send_file, send_from_directory
from cards_pdf import generate_cards_pdf

import difflib
import json
import re
import time
from pathlib import Path
from typing import Any

import yaml
from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"
BG_DIR = STATIC_DIR / "bg"
LEADERBOARD_FILE = DATA_DIR / "_leaderboard.json"

DATA_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(exist_ok=True)
BG_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")


@app.after_request
def add_noindex_header(response):
    response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    return response


DEFAULT_BACKGROUNDS = [
    "https://wikimedia.org",
]


def load_leaderboard_from_disk() -> dict[str, dict[str, Any]]:
    if not LEADERBOARD_FILE.exists():
        return {}
    try:
        data = json.loads(LEADERBOARD_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_leaderboard_to_disk(board: dict[str, dict[str, Any]]) -> None:
    LEADERBOARD_FILE.write_text(
        json.dumps(board, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


LEADERBOARD: dict[str, dict[str, Any]] = load_leaderboard_from_disk()


def load_questions() -> tuple[list[dict[str, Any]], list[str]]:
    questions: list[dict[str, Any]] = []
    errors: list[str] = []

    files = sorted(
        list(DATA_DIR.glob("*.yaml")) + list(DATA_DIR.glob("*.yml")),
        key=lambda p: p.name.lower(),
    )

    for file_path in files:
        if file_path.name.startswith("_"):
            continue
        try:
            raw = yaml.safe_load(file_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                errors.append(f"{file_path.name}: root must be a YAML mapping")
                continue

            q_type = str(raw.get("type", "choice")).strip().lower()
            if q_type not in {"choice", "multi_select", "order", "number", "open"}:
                errors.append(f"{file_path.name}: unsupported type '{q_type}'")
                continue

            if not raw.get("question"):
                errors.append(f"{file_path.name}: missing 'question'")
                continue

            raw["_file"] = file_path.name
            raw["_slug"] = file_path.stem
            raw["type"] = q_type
            raw.setdefault("category", "Belgium Trivia")
            questions.append(raw)
        except Exception as exc:
            errors.append(f"{file_path.name}: {exc}")

    questions.sort(key=lambda q: (int(q.get("id", 9999)), q["_file"]))
    return questions, errors
def sanitize_for_client(q: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "slug": q["_slug"],
        "id": q.get("id"),
        "category": q.get("category", "Belgium Trivia"),
        "type": q["type"],
        "question": q["question"],
    }
    if "not_before" in q:
        payload["not_before"] = q["not_before"]
    if q["type"] in {"choice", "multi_select", "order"}:
        payload["options"] = q.get("options", [])
    if q["type"] == "number" and "unit" in q:
        payload["unit"] = q["unit"]
    if "hint" in q:
        payload["hint"] = q["hint"]
    return payload


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", " ", text)
    stopwords = {"a", "an", "the", "le", "la", "les", "de", "het", "een", "of", "in", "for"}
    tokens = [t for t in text.split() if t not in stopwords]
    return " ".join(tokens)


def check_answer(q: dict[str, Any], user_answer: Any) -> tuple[bool, str, str]:
    q_type = q["type"]

    if q_type == "choice":
        correct = str(q.get("answer", "")).strip()
        given = str(user_answer or "").strip()
        is_ok = given.lower() == correct.lower()
        return is_ok, ("Spot on!" if is_ok else "Not quite."), correct

    if q_type == "multi_select":
        correct_list = [str(x).strip() for x in q.get("answer", [])]
        given_list = [str(x).strip() for x in (user_answer or [])]
        is_ok = {x.lower() for x in correct_list} == {x.lower() for x in given_list}
        display = ", ".join(correct_list)
        if is_ok:
            return True, "All items matched!", display
        missing = [x for x in correct_list if x.lower() not in {g.lower() for g in given_list}]
        extra = [x for x in given_list if x.lower() not in {c.lower() for c in correct_list}]
        parts = []
        if missing:
            parts.append(f"missed: {', '.join(missing)}")
        if extra:
            parts.append(f"wrong: {', '.join(extra)}")
        return False, f"Close, but {'; '.join(parts)}." if parts else "Incorrect selection.", display

    if q_type == "order":
        correct_list = [str(x).strip() for x in q.get("answer", [])]
        given_list = [str(x).strip() for x in (user_answer or [])]
        is_ok = [x.lower() for x in correct_list] == [x.lower() for x in given_list]
        display = " → ".join(correct_list)
        return is_ok, ("Perfect order!" if is_ok else "Wrong order."), display

    if q_type == "number":
        target = float(q["answer"])
        tol = float(q.get("tolerance", 0))
        unit = f" {q['unit']}" if q.get("unit") else ""
        display = f"{int(target) if target.is_integer() else target}{unit}"
        if tol > 0:
            display += f" (accepted range: {int(target - tol)}–{int(target + tol)})"

        raw_str = str(user_answer or "").replace(" ", "").replace(",", ".")
        match = re.search(r"-?\d+(\.\d+)?", raw_str)
        if not match:
            return False, "No valid number entered.", display

        val = float(match.group(0))
        diff = abs(val - target)
        is_ok = diff <= tol
        if is_ok:
            note = (
                "Exact hit!"
                if diff == 0
                else f"Within tolerance (off by {int(diff) if diff.is_integer() else round(diff, 2)})!"
            )
        else:
            note = f"Your guess ({int(val) if val.is_integer() else val}) was off by {int(diff) if diff.is_integer() else round(diff, 2)}."
        return is_ok, note, display

    if q_type == "open":
        display = str(q.get("answer_display") or q.get("answer") or "")
        keywords = [normalize_text(str(k)) for k in q.get("keywords", []) if str(k).strip()]
        norm_input = normalize_text(str(user_answer or ""))
        if not norm_input:
            return False, "Empty answer.", display

        for kw in keywords:
            if kw and kw in norm_input:
                return True, "Matched!", display

        input_words = norm_input.split()
        for kw in keywords:
            if difflib.SequenceMatcher(None, norm_input, kw).ratio() >= 0.80:
                return True, "Accepted (close spelling match)!", display
            for w in input_words:
                if len(w) >= 4 and difflib.SequenceMatcher(None, w, kw).ratio() >= 0.82:
                    return True, "Accepted (close spelling match)!", display

        return False, "Didn't match expected keywords.", display

    return False, "Unknown question type.", ""


@app.get("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.get("/api/backgrounds")
def get_backgrounds():
    allowed = {".jpg", ".jpeg", ".png", ".webp", ".svg"}
    local_imgs = [
        f"/static/bg/{p.name}"
        for p in sorted(BG_DIR.iterdir())
        if p.suffix.lower() in allowed
    ]
    return jsonify(local_imgs if local_imgs else DEFAULT_BACKGROUNDS)


@app.get("/api/status")
def status():
    questions, errors = load_questions()
    return jsonify({
        "count": len(questions),
        "errors": errors,
        "data_dir": str(DATA_DIR),
    })


@app.get("/api/questions")
def get_questions():
    questions, errors = load_questions()
    return jsonify({
        "questions": [sanitize_for_client(q) for q in questions],
        "errors": errors,
    })


@app.post("/api/check")
def api_check():
    data = request.get_json(silent=True) or {}
    slug = data.get("slug", "")
    answer = data.get("answer")

    questions, _ = load_questions()
    q = next((item for item in questions if item["_slug"] == slug), None)
    if not q:
        return jsonify({"detail": "Question not found"}), 404

    is_correct, note, correct_display = check_answer(q, answer)
    return jsonify({
        "correct": is_correct,
        "note": note,
        "correct_answer": correct_display,
        "fun_fact": q.get("fun_fact", ""),
        "fun_image": q.get("fun_image", ""),
        "fun_link": q.get("fun_link", ""),
        "fun_link_text": q.get("fun_link_text", ""),
    })


@app.get("/api/leaderboard")
def get_leaderboard():
    entries = list(load_leaderboard_from_disk().values())
    entries.sort(key=lambda x: (-x["score"], x["time_sec"], x["updated_at"]))
    return jsonify(entries[:30])


@app.post("/api/leaderboard")
def submit_score():
    data = request.get_json(silent=True) or {}
    clean_name = str(data.get("player_name", "")).strip()[:32] or "Anonymous"
    score = int(data.get("score", 0))
    answered = int(data.get("answered", 0))
    total = int(data.get("total", 0))
    time_sec = float(data.get("time_sec", 0.0))
    run_id = str(data.get("run_id", "")).strip()

    board = load_leaderboard_from_disk()
    key = clean_name.lower()
    existing = board.get(key)

    new_entry = {
        "name": clean_name,
        "score": score,
        "answered": answered,
        "total": total,
        "time_sec": round(time_sec, 1),
        "run_id": run_id,
        "updated_at": time.time(),
    }

    same_run = bool(existing and run_id and existing.get("run_id") == run_id)
    is_better = not existing or (new_entry["score"], -new_entry["time_sec"]) >= (
        existing["score"],
        -existing["time_sec"],
    )

    if same_run or is_better:
        board[key] = new_entry
        save_leaderboard_to_disk(board)

    return get_leaderboard()

@app.get("/api/cards.pdf")
def download_cards_pdf():
    questions, _ = load_questions()
    pdf_buf = generate_cards_pdf(questions)
    return send_file(
        pdf_buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="belgium_trivia_cards.pdf",
    )
