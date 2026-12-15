from __future__ import annotations
from flask import Flask, jsonify, request, send_file, send_from_directory
from cards_pdf import generate_cards_pdf

import difflib
import json
import math
import os
import re
import threading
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
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

LEADERBOARD_LOCK = threading.RLock()
ACTIVE_RUNS: dict[str, dict[str, Any]] = {}
REQUEST_COUNTS: dict[str, tuple[float, int]] = {}
REQUEST_COUNTS_LOCK = threading.Lock()


@app.after_request
def add_noindex_header(response):
    response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "frame-src 'self' https://www.wikiart.org; "
        "base-uri 'self'; "
        "frame-ancestors 'none'; "
        "object-src 'none'"
    )
    return response


DEFAULT_BACKGROUNDS = [
    "https://wikimedia.org",
]


def load_leaderboard_from_disk() -> dict[str, dict[str, Any]]:
    if not LEADERBOARD_FILE.exists():
        return {}
    try:
        data = json.loads(LEADERBOARD_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {}
        valid: dict[str, dict[str, Any]] = {}
        for key, entry in data.items():
            if isinstance(key, str) and isinstance(entry, dict):
                valid[key] = entry
        return valid
    except Exception:
        return {}


def save_leaderboard_to_disk(board: dict[str, dict[str, Any]]) -> None:
    temporary = LEADERBOARD_FILE.with_suffix(".json.tmp")
    payload = json.dumps(board, ensure_ascii=False, indent=2)
    temporary.write_text(payload, encoding="utf-8")
    os.replace(temporary, LEADERBOARD_FILE)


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


def rate_limit(limit: int, window_sec: int = 60) -> tuple[bool, int]:
    key = request.remote_addr or "unknown"
    now = time.time()
    with REQUEST_COUNTS_LOCK:
        window_start, count = REQUEST_COUNTS.get(key, (now, 0))
        if now - window_start >= window_sec:
            window_start, count = now, 0
        count += 1
        REQUEST_COUNTS[key] = (window_start, count)
        if len(REQUEST_COUNTS) > 10_000:
            stale = [
                address for address, (start, _) in REQUEST_COUNTS.items()
                if now - start >= window_sec
            ]
            for address in stale:
                REQUEST_COUNTS.pop(address, None)
    if count > limit:
        return False, max(0, int(window_sec - (now - window_start)))
    return True, 0


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"detail": "Request body too large"}), 413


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
    allowed, retry_after = rate_limit(120)
    if not allowed:
        return jsonify({"detail": "Too many requests"}), 429

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"detail": "Invalid JSON body"}), 400
    slug = str(data.get("slug", "")).strip()
    answer = data.get("answer")

    questions, _ = load_questions()
    q = next((item for item in questions if item["_slug"] == slug), None)
    if not q:
        return jsonify({"detail": "Question not found"}), 404

    is_correct, note, correct_display = check_answer(q, answer)
    run_id = str(data.get("run_id", "")).strip()
    if run_id and re.fullmatch(r"[A-Za-z0-9_-]{16,128}", run_id):
        now = time.time()
        with LEADERBOARD_LOCK:
            for expired in [
                key for key, run in ACTIVE_RUNS.items()
                if now - float(run["started_at"]) > 24 * 60 * 60
            ]:
                ACTIVE_RUNS.pop(expired, None)
            run = ACTIVE_RUNS.setdefault(run_id, {
                "started_at": now,
                "score": 0,
                "answered_slugs": set(),
                "total": len(questions),
            })
            if slug not in run["answered_slugs"]:
                run["answered_slugs"].add(slug)
                if is_correct:
                    run["score"] += 1

    return jsonify({
        "correct": is_correct,
        "note": note,
        "correct_answer": correct_display,
        "fun_fact": q.get("fun_fact", ""),
        "fun_image": q.get("fun_image", ""),
        "fun_iframe": q.get("fun_iframe", ""),
        "fun_link": q.get("fun_link", ""),
        "fun_link_text": q.get("fun_link_text", ""),
    })


@app.get("/api/leaderboard")
def get_leaderboard():
    with LEADERBOARD_LOCK:
        entries = list(load_leaderboard_from_disk().values())
    valid_entries = [
        entry for entry in entries
        if isinstance(entry.get("score"), (int, float))
        and isinstance(entry.get("time_sec"), (int, float))
        and isinstance(entry.get("updated_at"), (int, float))
    ]
    valid_entries.sort(key=lambda x: (-x["score"], x["time_sec"], x["updated_at"]))
    return jsonify(valid_entries[:30])


@app.post("/api/leaderboard")
def submit_score():
    allowed, retry_after = rate_limit(30)
    if not allowed:
        response = jsonify({"detail": "Too many requests"})
        response.headers["Retry-After"] = str(retry_after)
        return response, 429

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"detail": "Invalid JSON body"}), 400

    run_id = str(data.get("run_id", "")).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", run_id):
        return jsonify({"detail": "Invalid run ID"}), 400

    time_sec = data.get("time_sec")
    if isinstance(time_sec, bool) or not isinstance(time_sec, (int, float)):
        return jsonify({"detail": "Invalid time"}), 400
    time_sec = float(time_sec)
    if not math.isfinite(time_sec) or time_sec < 0 or time_sec > 7 * 24 * 60 * 60:
        return jsonify({"detail": "Invalid time"}), 400

    clean_name = str(data.get("player_name", "")).strip()
    clean_name = re.sub(r"[\x00-\x1f\x7f]", "", clean_name)[:32] or "Anonymous"

    now = time.time()
    with LEADERBOARD_LOCK:
        run = ACTIVE_RUNS.get(run_id)
        if not run:
            return jsonify({"detail": "Run not found"}), 400

        questions, _ = load_questions()
        if run["total"] != len(questions):
            return jsonify({"detail": "Quiz deck changed"}), 409

        score = int(run["score"])
        answered = min(len(run["answered_slugs"]), len(questions))
        total = len(questions)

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
            "updated_at": now,
        }

        same_run = bool(existing and existing.get("run_id") == run_id)
        try:
            existing_better = existing and (
                (existing.get("score"), -existing.get("time_sec")) >=
                (new_entry["score"], -new_entry["time_sec"])
            )
        except (TypeError, ValueError):
            existing_better = False
        is_better = not existing or not existing_better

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
