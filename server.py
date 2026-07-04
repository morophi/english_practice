#!/usr/bin/env python3
import json
import os
import re
import sys
import urllib.error
import urllib.request
from html import escape
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
DATA_DIR = ROOT / "data"
PROGRESS_PATH = DATA_DIR / "progress.json"
ATTEMPTS_PATH = DATA_DIR / "attempts.jsonl"
MAX_BODY = 64 * 1024
ALLOWED_EXERCISE_KEYS = {
    "level",
    "sub_level",
    "task_type",
    "production_mode",
    "mode",
    "korean",
    "partial",
    "answer",
    "full_sentence",
    "focus",
    "hint",
    "review_focus",
    "review_attempts",
    "blank_ratio",
    "topic",
}
DEFAULT_MINI_PRODUCTION_INTERVAL = 5
REVIEW_DELAYS = {
    "incorrect": 2,
    "acceptable": 4,
    "correct": 8,
}
MAX_REVIEW_QUEUE = 12

LEVEL_RULES = {
    1: {
        "name": "Preposition Sense",
        "threshold": 10,
        "required_blocks": 9,
        "blank_limit": 0.18,
        "accuracy_window": 100,
        "accuracy_goal": 0.85,
        "max_repeated_error_types": 2,
        "description": "전치사 위주로 단어와 phrase에 맞는 상황 감각을 훈련합니다.",
    },
    2: {
        "name": "Preposition + Phrase",
        "threshold": 30,
        "required_blocks": 14,
        "blank_limit": 0.40,
        "accuracy_window": 150,
        "accuracy_goal": 0.88,
        "max_repeated_error_types": 3,
        "description": "전치사와 함께 쓰이는 적절한 단어, collocation, phrase를 채웁니다.",
    },
    3: {
        "name": "Wide Blank Phrase",
        "threshold": 30,
        "required_blocks": 14,
        "blank_limit": 0.50,
        "accuracy_window": 100,
        "accuracy_goal": 0.82,
        "max_repeated_error_types": 3,
        "description": "한국어 사고를 영어 문장 구조로 바꾸는 문장 재구성 단계입니다.",
    },
    4: {
        "name": "Conversation Translation",
        "threshold": None,
        "required_blocks": None,
        "blank_limit": 1.00,
        "description": "시스템이 한글 대화 문장을 제시하고 사용자가 영어 전체 문장으로 답합니다.",
    },
}

LEVEL3_SUBLEVELS = {
    "A": {
        "name": "3-A",
        "blank_limit": 0.50,
        "description": "핵심 동사구와 전치사 중심으로 문장을 재구성합니다.",
    },
    "B": {
        "name": "3-B",
        "blank_limit": 0.65,
        "description": "문장 구조 일부를 직접 구성합니다.",
    },
    "C": {
        "name": "3-C",
        "blank_limit": 0.80,
        "description": "전체 문장에 가까운 재구성 훈련을 합니다.",
    },
}

ERROR_TYPES = [
    "preposition_error",
    "verb_phrase_error",
    "word_order_error",
    "tense_error",
    "article_error",
    "meaning_unclear",
    "acceptable_but_unnatural",
]

WEEKLY_TOPICS = [
    "daily routine",
    "family conversation",
    "travel and directions",
    "health and appointments",
    "work and requests",
    "study planning",
    "feelings and opinions",
    "shopping and services",
    "food and cooking",
    "small talk",
    "problem solving",
    "polite disagreement",
]


def load_dotenv():
    env_path = ROOT / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export ") :].strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


load_dotenv()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def weekly_topic():
    today = datetime.now().date()
    year, week, _ = today.isocalendar()
    index = (year * 53 + week) % len(WEEKLY_TOPICS)
    return WEEKLY_TOPICS[index]


def default_progress():
    return {
        "level": 1,
        "current_sub_level": None,
        "current_streak": 0,
        "blank_attempts_since_mini": 0,
        "mini_production_attempts": 0,
        "level_blocks": {"1": 0, "2": 0, "3": 0},
        "total_attempts": 0,
        "correct_attempts": 0,
        "acceptable_attempts": 0,
        "incorrect_attempts": 0,
        "recent_accuracy": 0.0,
        "mastered_patterns": [],
        "weak_patterns": [],
        "review_queue": [],
        "error_type_counts": {},
        "weekly_topic": weekly_topic(),
        "last_updated": None,
    }


def ensure_data_dir():
    DATA_DIR.mkdir(exist_ok=True)


def load_progress():
    ensure_data_dir()
    if not PROGRESS_PATH.exists():
        return default_progress()
    try:
        loaded = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default_progress()

    progress = default_progress()
    progress.update(loaded)
    progress["level"] = min(max(int(progress.get("level", 1)), 1), 4)
    sub_level = progress.get("current_sub_level")
    if progress["level"] == 3 and sub_level not in LEVEL3_SUBLEVELS:
        sub_level = "A"
    if progress["level"] != 3:
        sub_level = None
    progress["current_sub_level"] = sub_level
    progress["current_streak"] = int(progress.get("current_streak", 0))
    progress["blank_attempts_since_mini"] = int(progress.get("blank_attempts_since_mini", 0))
    progress["mini_production_attempts"] = int(progress.get("mini_production_attempts", 0))
    progress["total_attempts"] = int(progress.get("total_attempts", 0))
    progress["correct_attempts"] = int(progress.get("correct_attempts", 0))
    progress["acceptable_attempts"] = int(progress.get("acceptable_attempts", 0))
    progress["incorrect_attempts"] = int(
        progress.get(
            "incorrect_attempts",
            max(progress["total_attempts"] - progress["correct_attempts"] - progress["acceptable_attempts"], 0),
        )
    )
    progress["recent_accuracy"] = float(progress.get("recent_accuracy", 0.0))
    progress["mastered_patterns"] = list(progress.get("mastered_patterns", []))
    progress["weak_patterns"] = list(progress.get("weak_patterns", []))
    progress["review_queue"] = normalize_review_queue(progress.get("review_queue", []))
    progress["error_type_counts"] = dict(progress.get("error_type_counts", {}))
    progress["weekly_topic"] = weekly_topic()
    progress["level_blocks"] = {
        "1": int(progress.get("level_blocks", {}).get("1", 0)),
        "2": int(progress.get("level_blocks", {}).get("2", 0)),
        "3": int(progress.get("level_blocks", {}).get("3", 0)),
    }
    return progress


def save_progress(progress):
    ensure_data_dir()
    progress["current_level"] = progress.get("level", 1)
    progress["last_updated"] = now_iso()
    PROGRESS_PATH.write_text(
        json.dumps(progress, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def level_snapshot(progress):
    level = int(progress.get("level", 1))
    rule = LEVEL_RULES[level]
    blocks = int(progress.get("level_blocks", {}).get(str(level), 0))
    required = rule["required_blocks"]
    blocks_needed = None if required is None else max(required + 1 - blocks, 0)
    sub_level = progress.get("current_sub_level")
    blank_limit = rule["blank_limit"]
    description = rule["description"]
    if level == 3:
        sub_level = sub_level if sub_level in LEVEL3_SUBLEVELS else "A"
        blank_limit = LEVEL3_SUBLEVELS[sub_level]["blank_limit"]
        description = LEVEL3_SUBLEVELS[sub_level]["description"]
    return {
        "level": level,
        "sub_level": sub_level,
        "name": rule["name"],
        "description": description,
        "current_streak": progress.get("current_streak", 0),
        "blank_attempts_since_mini": progress.get("blank_attempts_since_mini", 0),
        "mini_production_attempts": progress.get("mini_production_attempts", 0),
        "mini_production_interval": mini_production_interval(),
        "streak_threshold": rule["threshold"],
        "pass_blocks": blocks if level < 4 else None,
        "required_blocks_exclusive": required,
        "blocks_needed": blocks_needed,
        "blank_limit": blank_limit,
        "accuracy_window": rule.get("accuracy_window"),
        "accuracy_goal": rule.get("accuracy_goal"),
        "recent_accuracy": progress.get("recent_accuracy", 0.0),
        "mastered_patterns": progress.get("mastered_patterns", []),
        "weak_patterns": progress.get("weak_patterns", []),
        "review_queue": normalize_review_queue(progress.get("review_queue", [])),
        "due_review": due_review_item(progress),
        "error_type_counts": progress.get("error_type_counts", {}),
        "weekly_topic": weekly_topic() if level == 4 else None,
        "total_attempts": progress.get("total_attempts", 0),
        "correct_attempts": progress.get("correct_attempts", 0),
        "acceptable_attempts": progress.get("acceptable_attempts", 0),
        "incorrect_attempts": progress.get("incorrect_attempts", 0),
    }


def append_attempt(attempt):
    ensure_data_dir()
    with ATTEMPTS_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(attempt, ensure_ascii=False) + "\n")


def recent_attempts(limit=12):
    if not ATTEMPTS_PATH.exists():
        return []
    lines = ATTEMPTS_PATH.read_text(encoding="utf-8").splitlines()
    attempts = []
    for line in lines[-limit:]:
        try:
            attempts.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return list(reversed(attempts))


def load_attempts():
    if not ATTEMPTS_PATH.exists():
        return []
    attempts = []
    for line in ATTEMPTS_PATH.read_text(encoding="utf-8").splitlines():
        try:
            attempts.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return attempts


def normalize_review_queue(queue):
    normalized = []
    for item in queue or []:
        if not isinstance(item, dict):
            continue
        focus = str(item.get("focus") or "").strip()
        if not focus:
            continue
        try:
            due_after = int(item.get("due_after", 0))
            level = int(item.get("level", 1))
            attempts = int(item.get("attempts", 0))
        except (TypeError, ValueError):
            continue
        normalized.append(
            {
                "focus": focus,
                "level": min(max(level, 1), 4),
                "sub_level": item.get("sub_level") or None,
                "due_after": max(due_after, 0),
                "attempts": max(attempts, 0),
                "last_status": str(item.get("last_status") or ""),
            }
        )
    normalized.sort(key=lambda item: (item["due_after"], -item["attempts"]))
    return normalized[:MAX_REVIEW_QUEUE]


def due_review_item(progress):
    level = int(progress.get("level", 1))
    current_total = int(progress.get("total_attempts", 0))
    sub_level = progress.get("current_sub_level") if level == 3 else None
    for item in normalize_review_queue(progress.get("review_queue", [])):
        if item["level"] != level:
            continue
        if level == 3 and item.get("sub_level") not in {None, sub_level}:
            continue
        if int(item.get("due_after", 0)) <= current_total:
            return item
    return None


def update_review_queue(progress, attempt):
    focus = str(attempt.get("focus") or "").strip()
    if not focus or attempt.get("task_type", "blank") != "blank":
        return

    queue = [
        item
        for item in normalize_review_queue(progress.get("review_queue", []))
        if not (
            item["focus"] == focus
            and item["level"] == int(attempt.get("level", 1))
            and item.get("sub_level") == (attempt.get("sub_level") or None)
        )
    ]

    total = int(progress.get("total_attempts", 0))
    if attempt.get("is_correct"):
        delay = REVIEW_DELAYS["correct"]
        last_status = "correct"
    elif attempt.get("is_acceptable"):
        delay = REVIEW_DELAYS["acceptable"]
        last_status = "acceptable"
    else:
        delay = REVIEW_DELAYS["incorrect"]
        last_status = "incorrect"

    queue.append(
        {
            "focus": focus,
            "level": int(attempt.get("level", 1)),
            "sub_level": attempt.get("sub_level") or None,
            "due_after": total + delay,
            "attempts": 1 + int(attempt.get("review_attempts", 0) or 0),
            "last_status": last_status,
        }
    )
    progress["review_queue"] = normalize_review_queue(queue)


def success_value(attempt):
    return bool(attempt.get("is_correct") or attempt.get("is_acceptable"))


def is_promotion_attempt(attempt):
    return attempt.get("task_type", "blank") == "blank"


def mini_production_interval():
    try:
        value = int(os.environ.get("MINI_PRODUCTION_INTERVAL", DEFAULT_MINI_PRODUCTION_INTERVAL))
    except ValueError:
        value = DEFAULT_MINI_PRODUCTION_INTERVAL
    return max(value, 2)


def should_generate_mini_production(state):
    if state["level"] < 2 or state["level"] >= 4:
        return False
    return int(state.get("blank_attempts_since_mini", 0)) >= mini_production_interval() - 1


def task_label(task_type):
    if task_type == "mini_production":
        return "Mini production"
    if task_type == "full_production":
        return "Full production"
    return "Blank"


def normalize_error_types(values):
    normalized = []
    for value in values or []:
        if not value:
            continue
        normalized.append(str(value).strip())
    return normalized


def scoped_attempts(attempts, level, sub_level=None):
    scoped = [
        item
        for item in attempts
        if int(item.get("level", 0) or 0) == level and is_promotion_attempt(item)
    ]
    if level == 3 and sub_level:
        scoped = [item for item in scoped if item.get("sub_level") == sub_level]
    return scoped


def recent_stats(attempts, level, sub_level, window):
    scoped = scoped_attempts(attempts, level, sub_level)
    recent = scoped[-window:] if window else scoped
    if not recent:
        return {
            "count": 0,
            "accuracy": 0.0,
            "error_type_counts": {},
            "repeated_error_types": [],
            "weak_patterns": [],
            "mastered_patterns": [],
        }

    successes = sum(1 for item in recent if success_value(item))
    error_counts = {}
    weak_patterns = {}
    mastered_patterns = {}
    for item in recent:
        focus = item.get("focus")
        if focus and success_value(item):
            mastered_patterns[focus] = mastered_patterns.get(focus, 0) + 1
        if focus and not success_value(item):
            weak_patterns[focus] = weak_patterns.get(focus, 0) + 1
        for error_type in normalize_error_types(item.get("error_types") or item.get("weak_tags")):
            error_counts[error_type] = error_counts.get(error_type, 0) + 1

    return {
        "count": len(recent),
        "accuracy": successes / len(recent),
        "error_type_counts": error_counts,
        "repeated_error_types": [
            key for key, value in error_counts.items() if value >= 2
        ],
        "weak_patterns": [
            key for key, _ in sorted(weak_patterns.items(), key=lambda pair: pair[1], reverse=True)[:5]
        ],
        "mastered_patterns": [
            key for key, _ in sorted(mastered_patterns.items(), key=lambda pair: pair[1], reverse=True)[:5]
        ],
    }


def promotion_decision(progress, attempts):
    level = int(progress.get("level", 1))
    if level >= 4:
        return False, None

    rule = LEVEL_RULES[level]
    sub_level = progress.get("current_sub_level") if level == 3 else None
    stats = recent_stats(attempts, level, sub_level, rule["accuracy_window"])
    progress["recent_accuracy"] = round(stats["accuracy"], 4)
    progress["error_type_counts"] = stats["error_type_counts"]
    progress["weak_patterns"] = stats["weak_patterns"]
    progress["mastered_patterns"] = stats["mastered_patterns"]

    enough_samples = stats["count"] >= rule["accuracy_window"]
    repeated_ok = len(stats["repeated_error_types"]) <= rule["max_repeated_error_types"]
    accuracy_ready = enough_samples and stats["accuracy"] >= rule["accuracy_goal"] and repeated_ok

    block_ready = False
    if level == 1:
        block_ready = (
            int(progress["level_blocks"].get("1", 0)) >= rule["required_blocks"] + 1
            and repeated_ok
        )

    if accuracy_ready or block_ready:
        if level == 3:
            current = progress.get("current_sub_level") or "A"
            if current == "A":
                progress["current_sub_level"] = "B"
                progress["current_streak"] = 0
                return True, "Level 3-B로 이동했습니다."
            if current == "B":
                progress["current_sub_level"] = "C"
                progress["current_streak"] = 0
                return True, "Level 3-C로 이동했습니다."
            progress["level"] = 4
            progress["current_sub_level"] = None
            progress["current_streak"] = 0
            return True, "Level 4로 이동했습니다."

        progress["level"] = level + 1
        progress["current_sub_level"] = "A" if progress["level"] == 3 else None
        progress["current_streak"] = 0
        return True, f"Level {progress['level']}로 이동했습니다."

    return False, None


def update_progress_after_answer(progress, attempt):
    level = int(progress.get("level", 1))
    progress["total_attempts"] = int(progress.get("total_attempts", 0)) + 1
    is_correct = bool(attempt.get("is_correct"))
    is_acceptable = bool(attempt.get("is_acceptable"))
    if is_correct:
        progress["correct_attempts"] = int(progress.get("correct_attempts", 0)) + 1
    elif is_acceptable:
        progress["acceptable_attempts"] = int(progress.get("acceptable_attempts", 0)) + 1
    else:
        progress["incorrect_attempts"] = int(progress.get("incorrect_attempts", 0)) + 1
    task_type = attempt.get("task_type", "blank")
    if task_type == "mini_production":
        progress["mini_production_attempts"] = int(progress.get("mini_production_attempts", 0)) + 1
        progress["blank_attempts_since_mini"] = 0
    elif task_type == "blank":
        progress["blank_attempts_since_mini"] = int(progress.get("blank_attempts_since_mini", 0)) + 1
        if is_correct or is_acceptable:
            progress["current_streak"] = int(progress.get("current_streak", 0)) + 1
        else:
            progress["current_streak"] = 0
        update_review_queue(progress, attempt)

    promoted = False
    completed_block = False
    if task_type == "blank" and (is_correct or is_acceptable) and level < 4:
        rule = LEVEL_RULES[level]
        if progress["current_streak"] >= rule["threshold"]:
            key = str(level)
            progress["level_blocks"][key] = int(progress["level_blocks"].get(key, 0)) + 1
            progress["current_streak"] = 0
            completed_block = True

    attempts = load_attempts()
    promoted, promotion_message = promotion_decision(progress, attempts)

    save_progress(progress)
    return {
        "promoted": promoted,
        "completed_block": completed_block,
        "promotion_message": promotion_message,
        "state": level_snapshot(progress),
    }


def json_response(handler, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def read_json(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0:
        return {}
    if length > MAX_BODY:
        raise ValueError("Request body too large.")
    raw = handler.rfile.read(length).decode("utf-8")
    return json.loads(raw)


def markdown_to_html(markdown):
    html = []
    in_code = False
    in_list = False
    list_type = None
    paragraph = []

    def flush_paragraph():
        if paragraph:
            html.append(f"<p>{escape(' '.join(paragraph))}</p>")
            paragraph.clear()

    def close_list():
        nonlocal in_list, list_type
        if in_list:
            html.append(f"</{list_type}>")
            in_list = False
            list_type = None

    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_paragraph()
            close_list()
            if in_code:
                html.append("</code></pre>")
                in_code = False
            else:
                html.append("<pre><code>")
                in_code = True
            continue

        if in_code:
            html.append(escape(line))
            continue

        if not stripped:
            flush_paragraph()
            close_list()
            continue

        heading = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if heading:
            flush_paragraph()
            close_list()
            level = len(heading.group(1))
            html.append(f"<h{level}>{escape(heading.group(2))}</h{level}>")
            continue

        ordered = re.match(r"^\d+\.\s+(.+)$", stripped)
        unordered = re.match(r"^[-*]\s+(.+)$", stripped)
        if ordered or unordered:
            flush_paragraph()
            wanted = "ol" if ordered else "ul"
            if in_list and list_type != wanted:
                close_list()
            if not in_list:
                html.append(f"<{wanted}>")
                in_list = True
                list_type = wanted
            item_text = ordered.group(1) if ordered else unordered.group(1)
            html.append(f"<li>{escape(item_text)}</li>")
            continue

        close_list()
        paragraph.append(stripped)

    flush_paragraph()
    close_list()
    if in_code:
        html.append("</code></pre>")
    return "\n".join(html)


def help_page_html():
    manual_path = ROOT / "사용설명서_WINDOWS.md"
    if manual_path.exists():
        manual = manual_path.read_text(encoding="utf-8")
    else:
        manual = "# English Blank Practice 사용설명서\n\n사용설명서를 찾지 못했습니다."
    content = markdown_to_html(manual)
    return f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>사용설명서 - English Blank Practice</title>
    <link rel="stylesheet" href="/styles.css" />
  </head>
  <body>
    <main class="help-shell">
      <section class="help-page">
        <header class="help-header">
          <div>
            <h1>사용설명서</h1>
            <p>English Blank Practice</p>
          </div>
          <a class="help-link" href="/">연습 화면으로 돌아가기</a>
        </header>
        <article class="help-content">
          {content}
        </article>
      </section>
    </main>
  </body>
</html>"""


def sanitize_exercise(exercise):
    if not isinstance(exercise, dict):
        return {}
    return {key: exercise.get(key) for key in ALLOWED_EXERCISE_KEYS if key in exercise}


def generic_hint_for_exercise(exercise):
    task_type = exercise.get("task_type", "blank")
    level = int(exercise.get("level", 1) or 1)
    if task_type in {"mini_production", "full_production"} or level == 4:
        return "한국어 의미를 먼저 잡고, 짧고 자연스러운 영어 전체 문장으로 답하세요."
    if level == 1:
        return "빈칸 앞뒤 단어가 어떤 관계를 만드는지 생각하세요. 정답 단어는 해설에서 확인합니다."
    if level == 2:
        return "전치사와 함께 쓰이는 표현 덩어리를 떠올리되, 빈칸의 정확한 단어는 직접 찾아보세요."
    return "보이는 문장 구조를 기준으로 핵심 동사구와 어순을 재구성해 보세요."


def safe_public_hint(exercise):
    hint = str(exercise.get("hint") or "").strip()
    answer = str(exercise.get("answer") or "").strip()
    if not hint:
        return generic_hint_for_exercise(exercise)

    lowered_hint = hint.lower()
    answer_parts = [
        part.strip().lower()
        for part in re.split(r"[\s,/;|]+", answer)
        if len(part.strip()) >= 2
    ]
    if answer and answer.lower() in lowered_hint:
        return generic_hint_for_exercise(exercise)
    if any(part in lowered_hint for part in answer_parts):
        return generic_hint_for_exercise(exercise)
    return hint


def word_count(text):
    return len(re.findall(r"[A-Za-z']+", str(text or "")))


def blank_ratio_from_text(partial, answer, full_sentence):
    reported_full_words = word_count(full_sentence)
    answer_words = word_count(answer)
    if reported_full_words <= 0:
        visible = str(partial or "").replace("____", " ")
        reported_full_words = word_count(visible) + answer_words
    if reported_full_words <= 0:
        return 0.0
    return answer_words / reported_full_words


def validate_exercise(exercise, state):
    errors = []
    level = int(exercise.get("level", state.get("level", 1)) or 1)
    task_type = exercise.get("task_type", "blank")
    if task_type in {"mini_production", "full_production"} or level == 4:
        return errors

    partial = str(exercise.get("partial") or "")
    answer = str(exercise.get("answer") or "")
    full_sentence = str(exercise.get("full_sentence") or "")
    blank_count = partial.count("____")
    if blank_count != 1:
        errors.append("Use exactly one ____ blank.")

    limit = float(state.get("blank_limit", LEVEL_RULES[level]["blank_limit"]))
    actual_ratio = blank_ratio_from_text(partial, answer, full_sentence)
    if actual_ratio > limit + 0.05:
        errors.append(f"Blank ratio is too high: {actual_ratio:.2f}, limit is {limit:.2f}.")

    if level == 3:
        answer_words = word_count(answer)
        visible_words = word_count(partial.replace("____", " "))
        low_value = {
            "i", "you", "he", "she", "we", "they", "it", "a", "an", "the",
            "this", "that", "these", "those", "my", "your", "his", "her",
            "our", "their",
        }
        answer_tokens = [token.lower() for token in re.findall(r"[A-Za-z']+", answer)]
        if answer_words < 2:
            errors.append("Level 3 blank must contain a phrase or structure, not a single low-value word.")
        if answer_tokens and all(token in low_value for token in answer_tokens):
            errors.append("Level 3 blank cannot be only a subject, article, determiner, or pronoun.")
        if visible_words < 3:
            errors.append("Level 3 must leave enough visible sentence structure for reconstruction.")

    return errors


def normalize_generated_exercise(exercise, state, task_type):
    exercise["level"] = int(exercise.get("level", state["level"]))
    exercise["sub_level"] = exercise.get("sub_level") or state.get("sub_level") or ""
    exercise["task_type"] = exercise.get("task_type") or task_type
    exercise.setdefault("production_mode", "short_sentence" if task_type == "mini_production" else None)
    exercise.setdefault("mode", "conversation" if state["level"] == 4 else ("mini_production" if task_type == "mini_production" else "blank"))
    exercise.setdefault("topic", state.get("weekly_topic") or "")
    review = state.get("due_review") or {}
    if review.get("focus") and task_type == "blank":
        exercise["review_focus"] = review.get("focus")
        exercise["review_attempts"] = int(review.get("attempts", 0))
    exercise["hint"] = safe_public_hint(exercise)
    return exercise


def extract_json(text):
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", stripped, re.DOTALL)
    if not match:
        raise ValueError("Model response did not contain JSON.")
    return json.loads(match.group(0))


def provider_name():
    configured = os.environ.get("PROVIDER", "anthropic").strip().lower()
    if configured in {"openai", "anthropic", "mock"}:
        return configured
    return "mock"


def active_provider():
    provider = provider_name()
    if provider == "openai" and not os.environ.get("OPENAI_API_KEY"):
        return "mock"
    if provider == "anthropic" and not os.environ.get("ANTHROPIC_API_KEY"):
        return "mock"
    return provider


def model_for(provider):
    if provider == "openai":
        return os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
    if provider == "anthropic":
        return os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
    return "local-mock"


def build_generation_prompt(korean_sentence, state, task_type="blank"):
    level = state["level"]
    rule = LEVEL_RULES[level]
    topic = state.get("weekly_topic") or weekly_topic()
    source_sentence = korean_sentence or "Generate a natural Korean sentence yourself."
    sub_level = state.get("sub_level")
    blank_limit = state["blank_limit"]
    mastered = ", ".join(state.get("mastered_patterns", [])[:8]) or "none yet"
    weak = ", ".join(state.get("weak_patterns", [])[:8]) or "none yet"
    review = state.get("due_review") or {}
    review_focus = review.get("focus") or "none due"
    production_mode_json = "\"conversation\"" if task_type == "full_production" else "null"

    if task_type == "mini_production":
        return f"""
You are a private English practice tutor for a Korean speaker.

Create one low-pressure mini free production exercise.
The learner should translate one short Korean sentence into a full English sentence.
This is NOT used for level promotion accuracy. Its purpose is to prevent blank-puzzle adaptation and build output fluency.

Design rules:
- Use a short practical Korean sentence.
- Prefer the learner's real contexts: development environment, AI tools, English study, lecture preparation, research, family, work, and daily routine.
- Keep it easier than Level 4 conversation.
- Reuse or gently expand useful Level 2/3 phrases.
- Do not provide an English blank.

Return only JSON with this exact shape:
{{
  "level": {level},
  "sub_level": "{sub_level or ''}",
  "task_type": "mini_production",
  "production_mode": "short_sentence",
  "mode": "mini_production",
  "korean": "Korean prompt sentence",
  "partial": "Korean prompt sentence",
  "answer": "one natural English answer",
  "full_sentence": "one natural English answer",
  "focus": "short label for the output skill",
  "hint": "non-answer hint in Korean; do not reveal the English answer",
  "blank_ratio": 1.0,
  "topic": "short topic label"
}}

Current level: {level} - {rule["name"]}
Current sub-level: {sub_level or "none"}
Recently mastered patterns: {mastered}
Weak patterns to recycle gently: {weak}
Required spaced-review focus for this item: {review_focus}
User-provided Korean context if any: {source_sentence}
""".strip()

    level_instruction = {
        1: """
Level 1 design:
- Make the blank a preposition or short prepositional phrase only.
- The answer must be a preposition such as in, on, at, for, to, with, about, from, by, over, through, into, onto, or a short prepositional phrase.
- Do not blank adverbs, adjectives, verbs, articles, or quantity expressions.
- Train prepositions through concrete situations, not vocabulary trivia.
- Use contexts related to the learner's real interests when possible: development environments, AI tools, English study, lecture preparation, research, and everyday family/work situations.
- Keep the sentence short and confidence-building.
- Use exactly one ____ blank.
- Keep the blank small; blank ratio should stay under 18%.
- The learner-facing hint must describe the relationship or situation without naming the exact preposition or answer phrase.
""",
        2: """
Level 2 design:
- Blank can include a preposition plus the natural word or phrase around it.
- Examples of target patterns: figure out, find a way to, be interested in, be good at, be used to, get used to, depend on, look into, work on, help me with, be connected to, be related to, be based on, make sense, be on the right track, get stuck when speaking, feel more confident about.
- Use mastered patterns to avoid over-repeating the same focus.
- Recycle weak patterns in new contexts, but do not repeat the exact same sentence shape.
- The total blanked portion must be 40% or less of the full English sentence.
- Use exactly one ____ blank.
- The learner-facing hint must not include the exact answer, answer words, or the target phrase.
""",
        3: """
Level 3 design:
- This is sentence reconstruction practice before full-sentence conversation.
- Level 3-A: blank ratio 50% or less, core verb phrase and preposition.
- Level 3-B: blank ratio 65% or less, learner builds part of the sentence structure.
- Level 3-C: blank ratio 80% or less, nearly full sentence reconstruction.
- Use the current sub-level and blank limit below.
- Use exactly one ____ blank.
- The blank must include at least one meaningful structure target: core verb choice, verb phrase, object/complement, word order reconstruction, subordinate clause, reason/result/condition expression, or preposition-bearing phrase.
- Do not blank only a subject, pronoun, article, or isolated low-value word.
- Do not create a pure guessing game with too little visible sentence structure.
- Keep enough of the English sentence visible so the learner can reconstruct the grammar, not guess randomly.
- The learner-facing hint must describe the situation or grammar direction without revealing the exact answer words.
""",
        4: f"""
Level 4 design:
- Ignore any user-provided Korean source unless it is clearly useful.
- Generate a Korean conversational prompt yourself.
- Weekly conversation topic: {topic}.
- The learner must answer with the full English sentence, so do not include an English blank.
- Return the Korean prompt in "korean" and also in "partial".
""",
    }[level]

    return f"""
You are a private English practice tutor for a Korean speaker.

Create one exercise for the learner's current training level.
{level_instruction}

Return only JSON with this exact shape:
{{
  "level": {level},
  "sub_level": "{sub_level or ''}",
  "task_type": "{task_type}",
  "production_mode": {production_mode_json},
  "mode": "blank or conversation",
  "korean": "original Korean sentence",
  "partial": "English sentence with exactly one ____ blank, or the Korean prompt for level 4",
  "answer": "the best answer for the blank, or one natural English answer for level 4",
  "full_sentence": "complete English sentence",
  "focus": "short label for the grammar or expression being tested",
  "hint": "learner-facing hint in Korean that does not reveal the answer or answer words",
  "blank_ratio": 0.0,
  "topic": "{topic if level == 4 else ''}"
}}

Important:
- "focus" is an internal learning tag. It may name the grammar or expression for progress tracking.
- "hint" is shown before the learner answers. It must never include the exact answer, answer words, or the full target phrase.
- Good hint: "원인과 결과의 연결을 생각하세요."
- Bad hint: "because of를 떠올리세요."

Current level: {level} - {rule["name"]}
Current sub-level: {sub_level or "none"}
Blank ratio limit: {blank_limit}
Recently mastered patterns: {mastered}
Weak patterns to recycle gently: {weak}
Required spaced-review focus for this item: {review_focus}
If the spaced-review focus is not "none due", create a new sentence that tests that same focus in a different context.
Korean sentence or generation request: {source_sentence}
""".strip()


def build_check_prompt(exercise, user_answer):
    level = int(exercise.get("level", load_progress().get("level", 1)))
    task_type = exercise.get("task_type", "blank")
    level_note = (
        "For level 4, judge the full English answer by meaning, naturalness, grammar, and whether it fits the Korean conversational prompt."
        if level == 4
        else "For levels 1-3, judge whether the blank answer is correct or acceptably equivalent."
    )
    if task_type in {"mini_production", "full_production"}:
        level_note = (
            "This is a free production task. Judge meaning first, then grammar and naturalness. "
            "Do not punish minor article or wording differences if the meaning is clear."
        )
    return f"""
You are a private English practice tutor for a Korean speaker.

Evaluate the learner's answer for this blank-fill exercise.
Be precise, encouraging, and concise. Explain in Korean.
Do not use emoji or decorative symbols.
{level_note}
The learner is not a complete beginner. First judge whether the meaning is understandable, then judge correctness and naturalness.
Use these error types when relevant: {", ".join(ERROR_TYPES)}.
Task type: {task_type}

Return only JSON with this exact shape:
{{
  "is_correct": true,
  "is_acceptable": true,
  "status": "correct, acceptable, or incorrect",
  "correct_answer": "best blank answer",
  "full_sentence": "complete English sentence",
  "meaning_check": "Korean judgment of whether the meaning is understandable",
  "corrected_sentence": "grammatically corrected sentence",
  "natural_sentence": "more natural spoken sentence",
  "easy_sentence": "easy sentence the learner can immediately say",
  "mature_sentence": "slightly more mature B1-B2 expression",
  "feedback": "Korean explanation of whether the answer is correct or acceptable",
  "feedback_ko": "short Korean explanation of why the expression works or needs revision",
  "why": "Korean explanation of grammar, nuance, or collocation",
  "alternative_answers": ["acceptable alternative 1", "acceptable alternative 2"],
  "error_types": ["one or more listed error types if relevant"],
  "weak_tags": ["short weakness tag if incorrect"]
}}

Exercise JSON:
{json.dumps(exercise, ensure_ascii=False)}

Learner answer: {user_answer}
""".strip()


def call_openai(prompt):
    api_key = os.environ["OPENAI_API_KEY"]
    payload = {
        "model": model_for("openai"),
        "input": prompt,
        "text": {"format": {"type": "json_object"}},
    }
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        data = json.loads(response.read().decode("utf-8"))

    if "output_text" in data:
        return extract_json(data["output_text"])

    pieces = []
    for item in data.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"}:
                pieces.append(content.get("text", ""))
    return extract_json("\n".join(pieces))


def call_anthropic(prompt):
    api_key = os.environ["ANTHROPIC_API_KEY"]
    payload = {
        "model": model_for("anthropic"),
        "max_tokens": 1400,
        "messages": [{"role": "user", "content": prompt}],
    }
    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "anthropic-version": os.environ.get("ANTHROPIC_VERSION", "2023-06-01"),
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        data = json.loads(response.read().decode("utf-8"))

    pieces = []
    for block in data.get("content", []):
        if block.get("type") == "text":
            pieces.append(block.get("text", ""))
    return extract_json("\n".join(pieces))


def call_model(prompt):
    provider = active_provider()
    if provider == "openai":
        return call_openai(prompt)
    if provider == "anthropic":
        return call_anthropic(prompt)
    raise RuntimeError("No external provider is configured.")


def mock_generate(korean_sentence, state, task_type="blank"):
    level = state["level"]
    if task_type == "mini_production":
        return {
            "level": level,
            "sub_level": state.get("sub_level") or "",
            "task_type": "mini_production",
            "production_mode": "short_sentence",
            "mode": "mini_production",
            "korean": "오늘 아침에 VSCode와 Codex를 함께 쓰는 방법을 알게 됐다.",
            "partial": "오늘 아침에 VSCode와 Codex를 함께 쓰는 방법을 알게 됐다.",
            "answer": "This morning, I figured out how to use VSCode with Codex.",
            "full_sentence": "This morning, I figured out how to use VSCode with Codex.",
            "focus": "short full-sentence production",
            "hint": "오늘 알게 된 일을 짧은 영어 문장으로 표현하세요.",
            "blank_ratio": 1.0,
            "topic": "development tools",
        }
    if level == 4:
        return {
            "level": 4,
            "sub_level": "",
            "task_type": "full_production",
            "production_mode": "conversation",
            "mode": "conversation",
            "korean": "오늘 있었던 일을 간단히 말해줘.",
            "partial": "오늘 있었던 일을 간단히 말해줘.",
            "answer": "Tell me briefly what happened today.",
            "full_sentence": "Tell me briefly what happened today.",
            "focus": "full sentence translation",
            "hint": "상대에게 오늘 일을 짧게 말해 달라고 요청하는 자연스러운 문장을 만드세요.",
            "blank_ratio": 1.0,
            "topic": state.get("weekly_topic"),
        }

    samples = {
        1: ("나는 월요일에 회의가 있어.", "I have a meeting ____ Monday.", "on", "I have a meeting on Monday.", "preposition for days", "특정 날짜나 요일 앞에서 쓰는 관계를 생각하세요.", 0.14),
        2: ("나는 그 결과에 책임이 있어.", "I am ____ the result.", "responsible for", "I am responsible for the result.", "adjective + preposition phrase", "어떤 결과에 대한 책임 관계를 표현하는 덩어리를 떠올리세요.", 0.40),
        3: ("나는 너와 함께 이 문제를 해결하고 싶어.", "I want to ____.", "solve this problem with you", "I want to solve this problem with you.", "sentence reconstruction with preposition", "무엇을 해결하는지와 누구와 함께 하는지를 한 덩어리로 재구성하세요.", state["blank_limit"]),
    }
    korean, partial, answer, full_sentence, focus, hint, ratio = samples[level]
    return {
        "level": level,
        "sub_level": state.get("sub_level") or "",
        "task_type": "blank",
        "production_mode": None,
        "mode": "blank",
        "korean": korean_sentence or korean,
        "partial": partial,
        "answer": answer,
        "full_sentence": full_sentence,
        "focus": focus,
        "hint": hint,
        "blank_ratio": ratio,
        "topic": "",
    }


def mock_check(exercise, user_answer):
    correct = exercise.get("answer", "").strip().lower()
    submitted = user_answer.strip().lower()
    is_correct = submitted == correct
    correct_words = {word for word in correct.split() if len(word) > 2}
    submitted_words = set(submitted.split())
    is_acceptable = (not is_correct) and bool(correct_words & submitted_words)
    return {
        "is_correct": is_correct,
        "is_acceptable": is_acceptable,
        "status": "correct" if is_correct else ("acceptable" if is_acceptable else "incorrect"),
        "correct_answer": exercise.get("answer", "practice"),
        "full_sentence": exercise.get(
            "full_sentence", "I need to practice my English every day."
        ),
        "meaning_check": "의미가 명확하게 전달됩니다." if is_correct or is_acceptable else "의미는 일부 전달되지만 목표 표현과 다릅니다.",
        "corrected_sentence": exercise.get("full_sentence", ""),
        "natural_sentence": exercise.get("full_sentence", ""),
        "easy_sentence": exercise.get("full_sentence", ""),
        "mature_sentence": exercise.get("full_sentence", ""),
        "feedback": "정답입니다." if is_correct else ("의미는 통하지만 더 자연스러운 목표 표현이 있습니다." if is_acceptable else "아쉽지만 이 문장에서는 다른 표현이 더 자연스럽습니다."),
        "feedback_ko": "목표 표현과 자연스럽게 맞습니다." if is_correct else ("말하려는 방향은 전달됩니다. 다만 목표 phrase를 더 정확히 익히면 좋습니다." if is_acceptable else "목표 표현과 달라 다시 확인이 필요합니다."),
        "why": "need to 뒤에는 동사원형이 오기 때문에 practice가 자연스럽습니다.",
        "alternative_answers": [],
        "error_types": [] if is_correct else (["acceptable_but_unnatural"] if is_acceptable else ["preposition_error"]),
        "weak_tags": [] if is_correct else (["acceptable_but_unnatural"] if is_acceptable else ["mock_review"]),
    }


def generate_exercise(korean_sentence, state=None):
    state = state or level_snapshot(load_progress())
    task_type = "mini_production" if should_generate_mini_production(state) else "blank"
    if state["level"] == 4:
        task_type = "full_production"
    if active_provider() == "mock":
        return normalize_generated_exercise(mock_generate(korean_sentence, state, task_type), state, task_type)

    prompt = build_generation_prompt(korean_sentence, state, task_type)
    exercise = normalize_generated_exercise(call_model(prompt), state, task_type)
    errors = validate_exercise(exercise, state)
    if errors:
        retry_prompt = (
            f"{prompt}\n\n"
            "The previous exercise violated these server-side checks:\n"
            f"- {'; '.join(errors)}\n"
            "Generate a corrected exercise. Return only JSON."
        )
        exercise = normalize_generated_exercise(call_model(retry_prompt), state, task_type)
        errors = validate_exercise(exercise, state)
    if errors:
        exercise = normalize_generated_exercise(mock_generate(korean_sentence, state, task_type), state, task_type)
    return exercise


def check_answer(exercise, user_answer):
    exercise = sanitize_exercise(exercise)
    if active_provider() == "mock":
        result = mock_check(exercise, user_answer)
    else:
        result = call_model(build_check_prompt(exercise, user_answer))

    result["is_correct"] = bool(result.get("is_correct"))
    result["is_acceptable"] = bool(
        result.get("is_acceptable")
        or result.get("status") == "acceptable"
    )
    progress = load_progress()
    attempt = {
        "timestamp": now_iso(),
        "level": int(exercise.get("level", progress.get("level", 1))),
        "sub_level": exercise.get("sub_level") or None,
        "task_type": exercise.get("task_type", "blank"),
        "production_mode": exercise.get("production_mode"),
        "is_correct": result["is_correct"],
        "is_acceptable": result["is_acceptable"],
        "status": result.get("status", "correct" if result["is_correct"] else "incorrect"),
        "korean": exercise.get("korean", ""),
        "korean_prompt": exercise.get("korean", ""),
        "partial": exercise.get("partial", ""),
        "blanked_sentence": exercise.get("partial", ""),
        "user_answer": user_answer,
        "correct_answer": result.get("correct_answer", exercise.get("answer", "")),
        "expected_answer": result.get("correct_answer", exercise.get("answer", "")),
        "target_sentence": result.get("full_sentence", exercise.get("full_sentence", "")),
        "meaning_check": result.get("meaning_check", ""),
        "feedback": result.get("feedback", ""),
        "feedback_ko": result.get("feedback_ko", result.get("feedback", "")),
        "why": result.get("why", ""),
        "alternative_answers": result.get("alternative_answers", []),
        "easy_sentence": result.get("easy_sentence", ""),
        "natural_sentence": result.get("natural_sentence", ""),
        "mature_sentence": result.get("mature_sentence", ""),
        "corrected_sentence": result.get("corrected_sentence", ""),
        "error_types": normalize_error_types(result.get("error_types") or result.get("weak_tags")),
        "focus": exercise.get("focus", ""),
        "review_focus": exercise.get("review_focus", ""),
        "review_attempts": int(exercise.get("review_attempts", 0) or 0),
        "weak_tags": result.get("weak_tags", []),
    }
    append_attempt(attempt)
    progress_result = update_progress_after_answer(progress, attempt)
    result["progress"] = progress_result
    result["recent_attempts"] = recent_attempts()
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def do_GET(self):
        if self.path == "/api/config":
            provider = active_provider()
            return json_response(
                self,
                200,
                {
                    "provider": provider,
                    "configured_provider": provider_name(),
                    "model": model_for(provider),
                    "mock": provider == "mock",
                },
            )

        if self.path == "/api/state":
            progress = load_progress()
            return json_response(
                self,
                200,
                {
                    "state": level_snapshot(progress),
                    "recent_attempts": recent_attempts(),
                },
            )

        if self.path.split("?", 1)[0] == "/help":
            body = help_page_html().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        path = self.path.split("?", 1)[0]
        if path == "/":
            path = "/index.html"
        file_path = (STATIC_DIR / path.lstrip("/")).resolve()
        try:
            file_path.relative_to(STATIC_DIR.resolve())
        except ValueError:
            return json_response(self, 404, {"error": "Not found"})
        if not file_path.exists():
            return json_response(self, 404, {"error": "Not found"})

        content_type = "text/plain; charset=utf-8"
        if file_path.suffix == ".html":
            content_type = "text/html; charset=utf-8"
        elif file_path.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        elif file_path.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"

        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            payload = read_json(self)
            if self.path == "/api/generate":
                korean = payload.get("korean", "").strip()
                state = level_snapshot(load_progress())
                if not korean and state["level"] < 4 and not should_generate_mini_production(state):
                    return json_response(self, 400, {"error": "Korean sentence is required."})
                exercise = generate_exercise(korean, state)
                return json_response(
                    self,
                    200,
                    {
                        "exercise": exercise,
                        "state": state,
                    },
                )

            if self.path == "/api/check":
                exercise = payload.get("exercise") or {}
                answer = payload.get("answer", "").strip()
                if not exercise or not answer:
                    return json_response(self, 400, {"error": "Exercise and answer are required."})
                return json_response(self, 200, {"result": check_answer(exercise, answer)})

            return json_response(self, 404, {"error": "Not found"})
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            return json_response(
                self,
                exc.code,
                {
                    "error": "Claude API error",
                    "detail": (
                        "Claude API 요청에 실패했습니다. "
                        "API key가 맞는지, Anthropic 계정의 결제/사용 한도가 정상인지, "
                        "인터넷 연결이 되는지 확인하세요. "
                        f"원문 오류: {detail}"
                    ),
                },
            )
        except ValueError as exc:
            status = 413 if "too large" in str(exc).lower() else 400
            return json_response(self, status, {"error": str(exc)})
        except Exception as exc:
            return json_response(self, 500, {"error": str(exc)})


def main():
    port = int(os.environ.get("PORT", "8787"))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as exc:
        print("")
        print("English Blank Practice could not start.")
        print(f"Port {port} is already in use or blocked.")
        print("")
        print("Try this:")
        print("- If another English Blank Practice window is already open, use that window.")
        print("- Or close the other black terminal window and run run_windows.bat again.")
        print(f"- Browser address: http://127.0.0.1:{port}")
        print("")
        print(f"Original error: {exc}")
        raise SystemExit(1)
    print(f"English practice platform running at http://127.0.0.1:{port}")
    print(f"Provider: {active_provider()} / Model: {model_for(active_provider())}")
    server.serve_forever()


if __name__ == "__main__":
    main()
