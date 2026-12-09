"""RedPen core: read a photo of handwritten math, find the first wrong line, mark it."""

from __future__ import annotations

import base64
import io
import json
import math
import os
import random
import re

from PIL import Image, ImageOps

# Mistake categories. The model picks one key so the tracker can count them.
ERROR_TYPES: dict[str, tuple[str, str]] = {
    "sign_error": ("Sign error", "When a term crosses the = sign, say its new sign out loud before you write it."),
    "arithmetic": ("Arithmetic slip", "Re-do each multiplication or addition once, slowly, before moving on."),
    "distribution": ("Distribution error", "Draw an arrow from the outside number to every term inside the brackets."),
    "exponent_rule": ("Exponent rule", "Same base: multiply -> add exponents; power of a power -> multiply exponents."),
    "fraction": ("Fraction error", "Find a common denominator before adding fractions."),
    "order_of_operations": ("Order of operations", "Brackets, powers, then x and /, then + and -. Underline what you do first."),
    "unbalanced_equation": ("Unbalanced equation", "Whatever you do to one side, do to the other side on the same line."),
    "copy_error": ("Copying slip", "Compare each new line with the one above it, term by term."),
    "factoring": ("Factoring error", "Expand your factors back out to check they give the original expression."),
    "wrong_formula": ("Wrong rule or formula", "Write the rule you are using in the margin before applying it."),
    "final_answer": ("Wrong final answer", "Plug your answer back into the original problem to check it."),
    "other": ("Other mistake", "Check each step against the line above it before writing the next one."),
}

LANGUAGES = ["English", "Tiếng Việt", "Español", "Français", "Português", "Bahasa Indonesia", "हिन्दी", "中文", "العربية", "Deutsch"]

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "is_math": {"type": "boolean"},
        "problem": {"type": "string"},
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "box_2d": {"type": "array", "items": {"type": "integer"}},
                    "status": {"type": "string", "enum": ["correct", "error", "after_error"]},
                },
                "required": ["text", "box_2d", "status"],
            },
        },
        "has_error": {"type": "boolean"},
        "error_line": {"type": "integer"},
        "error_type": {"type": "string", "enum": list(ERROR_TYPES.keys())},
        "error_title": {"type": "string"},
        "hint": {"type": "string"},
        "explanation": {"type": "string"},
        "corrected_line": {"type": "string"},
        "correct_final_answer": {"type": "string"},
        "praise": {"type": "string"},
        "twin_problem": {"type": "string"},
        "twin_answer": {"type": "string"},
    },
    "required": ["is_math", "problem", "lines", "has_error", "error_line", "error_type", "error_title", "hint",
                 "explanation", "corrected_line", "correct_final_answer", "praise", "twin_problem", "twin_answer"],
}

PROMPT = """You are RedPen, a patient maths teacher marking a student's handwritten work from a photo.

1. Transcribe every handwritten line top to bottom exactly as written (keep the student's mistakes). The first line is usually the problem.
2. Check each line against the line before it. Recompute it yourself. A line is wrong if it does not follow from the previous line by a valid step.
3. Mark the FIRST wrong line "error" and give its 0-based index as error_line. Later lines that only carry the mistake forward are "after_error". Earlier lines are "correct".
   If every step is valid, has_error = false, error_line = -1, every line "correct", error_type = "other".
4. box_2d tightly encloses the ink of that line: [ymin, xmin, ymax, xmax], integers normalised to 0-1000.
5. error_title: at most 7 words. hint: one Socratic question that points at the slip without giving the answer.
   explanation: 2-3 short sentences. corrected_line: what the wrong line should have been. praise: one specific thing done well.
6. twin_problem: same skill, new numbers, clean answer; twin_answer like "x = 4".

Write error_title, hint, explanation and praise in {language}. Plain-text maths (x^2, sqrt(), 3/4), no LaTeX.
If the photo has no handwritten maths, set is_math = false."""

DEFAULT_MODELS = "gemini-flash-latest,gemini-flash-lite-latest"
META_BASE_URL = "https://api.meta.ai/v1"
META_MODELS = "muse-ember-1.1,muse-spark-1.3"


class RedPenError(Exception):
    """An error that is safe to show to the user."""


def prepare_image(img: Image.Image, max_side: int = 1600) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("RGB")
    scale = max_side / max(img.size)
    if scale < 1:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    return img


def to_jpeg_bytes(img: Image.Image, quality: int = 88) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def _clean(result: dict) -> dict:
    lines = result.get("lines") or []
    for line in lines:
        box = [int(v) for v in (line.get("box_2d") or [])][:4] + [0, 0, 0, 0]
        y0, x0, y1, x1 = [max(0, min(1000, v)) for v in box[:4]]
        line["box_2d"] = [min(y0, y1), min(x0, x1), max(y0, y1), max(x0, x1)]
    idx = result.get("error_line", -1)
    if not result.get("has_error") or not isinstance(idx, int) or not (0 <= idx < len(lines)):
        result["has_error"], result["error_line"] = False, -1
        for line in lines:
            line["status"] = "correct"
    else:
        for i, line in enumerate(lines):
            line["status"] = "correct" if i < idx else ("error" if i == idx else "after_error")
    if result.get("error_type") not in ERROR_TYPES:
        result["error_type"] = "other"
    return result


def analyze(img: Image.Image, language: str = "English") -> tuple[dict, str]:
    """Send the photo to the vision model. Returns (result, model name).

    Uses Meta's Model API when MODEL_API_KEY is set, otherwise Google Gemini."""
    img = prepare_image(img)
    if os.environ.get("MODEL_API_KEY"):
        return _analyze_meta(img, language)
    return _analyze_gemini(img, language)


def _models(default: str) -> list[str]:
    return [m.strip() for m in os.environ.get("REDPEN_MODELS", default).split(",") if m.strip()]


def _analyze_meta(img: Image.Image, language: str) -> tuple[dict, str]:
    import openai

    client = openai.OpenAI(base_url=os.environ.get("MODEL_API_BASE", META_BASE_URL),
                           api_key=os.environ["MODEL_API_KEY"], timeout=90)
    data_url = "data:image/jpeg;base64," + base64.b64encode(to_jpeg_bytes(img)).decode()
    messages = [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
        {"type": "text", "text": PROMPT.replace("{language}", language)},
    ]}]
    fmt = {"type": "json_schema", "json_schema": {"name": "redpen_marking", "schema": RESPONSE_SCHEMA}}
    last_err = None
    for model in _models(META_MODELS):  # fall back to the next model on quota / overload
        try:
            resp = client.chat.completions.create(model=model, messages=messages, response_format=fmt,
                                                  temperature=0.2)
            return _clean(json.loads(resp.choices[0].message.content)), model
        except (openai.APIError, json.JSONDecodeError, TypeError) as e:
            last_err = e
    if isinstance(last_err, openai.RateLimitError):
        raise RedPenError("The AI is busy right now (rate limit). Please try again in a minute.")
    if isinstance(last_err, openai.AuthenticationError):
        raise RedPenError("The server's AI key was rejected. Check MODEL_API_KEY.")
    raise RedPenError(f"The AI could not read this photo right now ({type(last_err).__name__}).")


def _analyze_gemini(img: Image.Image, language: str) -> tuple[dict, str]:
    from google import genai
    from google.genai import errors, types

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RedPenError("No AI key is set. Add MODEL_API_KEY (Meta) or GEMINI_API_KEY to your .env file.")
    client = genai.Client(api_key=key)
    models = _models(DEFAULT_MODELS)
    config = types.GenerateContentConfig(
        response_mime_type="application/json", response_json_schema=RESPONSE_SCHEMA, temperature=0.2
    )
    contents = [types.Part.from_bytes(data=to_jpeg_bytes(img), mime_type="image/jpeg"),
                PROMPT.replace("{language}", language)]
    last_err = None
    for model in models:  # fall back to the next model on quota / overload
        try:
            resp = client.models.generate_content(model=model, contents=contents, config=config)
            return _clean(json.loads(resp.text)), model
        except (errors.APIError, json.JSONDecodeError, TypeError) as e:
            last_err = e
    if getattr(last_err, "code", None) == 429:
        raise RedPenError("The free AI quota is used up for now. Please try again later.")
    raise RedPenError(f"The AI could not read this photo right now ({last_err}).")


def _answer_values(text: str):
    import sympy

    text = text.lower().replace("−", "-").replace("^", "**").replace("×", "*").replace("÷", "/")
    text = re.sub(r"\b(or|and)\b", ",", text)
    vals = []
    for part in re.split(r"[,;]", text):
        part = part.split("=")[-1].strip()
        if part:
            vals.append(sympy.nsimplify(sympy.sympify(part)))
    return vals


def check_answer(user: str, expected: str) -> bool:
    """Compare the student's twin-problem answer with the expected one (locally, with SymPy)."""
    if not user or not user.strip():
        return False
    try:
        import sympy

        got, want = _answer_values(user), _answer_values(expected)
        if got and len(got) == len(want):
            return all(any(sympy.simplify(g - w) == 0 for w in want) for g in got)
    except Exception:
        pass
    norm = lambda s: re.sub(r"\s", "", s.lower().split("=")[-1])
    return norm(user) == norm(expected)


def _ellipse_path(cx, cy, rx, ry, seed: int) -> str:
    rnd = random.Random(seed)
    start = rnd.uniform(-2.4, -1.8)
    pts = []
    for i in range(65):
        t = start + 2 * math.pi * 1.12 * i / 64
        k = 1 + 0.035 * math.sin(3 * t + seed) + 0.05 * i / 64
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    return f"M{pts[0][0]:.1f},{pts[0][1]:.1f} " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in pts[1:])


def render_marked_html(img: Image.Image, result: dict) -> str:
    """The photo with an animated overlay: green ticks, a hand-drawn red circle on the first wrong line."""
    img = prepare_image(img)
    w, h = img.size
    b64 = base64.b64encode(to_jpeg_bytes(img, 85)).decode()
    u = max(w, h) / 1000
    parts, delay, step = [], 0.25, 0.32
    for i, line in enumerate(result.get("lines") or []):
        y0, x0, y1, x1 = line["box_2d"]
        X0, X1, Y0, Y1 = x0 / 1000 * w, x1 / 1000 * w, y0 / 1000 * h, y1 / 1000 * h
        if X1 - X0 < 4 or Y1 - Y0 < 4:
            continue
        lh, d = Y1 - Y0, delay + i * step
        parts.append(f'<rect class="rp-scan" x="{X0:.1f}" y="{Y0:.1f}" width="{X1 - X0:.1f}" height="{lh:.1f}" '
                     f'rx="{6 * u:.1f}" style="animation-delay:{d:.2f}s"/>')
        status = line.get("status")
        if status == "correct":
            s = min(lh * 0.9, 46 * u)
            cx, cy = min(X1 + s * 0.9, w - s * 0.6), (Y0 + Y1) / 2
            tick = f"M{cx - s * .45:.1f},{cy:.1f} L{cx - s * .1:.1f},{cy + s * .35:.1f} L{cx + s * .5:.1f},{cy - s * .4:.1f}"
            parts.append(f'<path class="rp-draw rp-tick" d="{tick}" pathLength="1" stroke-width="{7 * u:.1f}" '
                         f'style="animation-delay:{d + .15:.2f}s"/>')
        elif status == "error":
            cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
            rx, ry = (X1 - X0) / 2 + 22 * u, lh / 2 + max(14 * u, lh * .35)
            parts.append(f'<path class="rp-draw rp-circle" d="{_ellipse_path(cx, cy, rx, ry, i + 7)}" pathLength="1" '
                         f'stroke-width="{8 * u:.1f}" style="animation-delay:{d + .1:.2f}s;animation-duration:.9s"/>')
            label = ERROR_TYPES[result.get("error_type", "other")][0]
            fs = 30 * u
            tw = fs * 0.58 * (len(label) + 2) + 24 * u
            ty = cy - ry - fs * 1.6 if cy - ry - fs * 1.8 > 0 else cy + ry + 10 * u
            tx = max(4 * u, min(cx - tw / 2, w - tw - 4 * u))
            parts.append(f'<g class="rp-pop" style="animation-delay:{d + .95:.2f}s"><rect x="{tx:.1f}" y="{ty:.1f}" '
                         f'width="{tw:.1f}" height="{fs * 1.45:.1f}" rx="{fs * .35:.1f}" class="rp-tag"/>'
                         f'<text x="{tx + tw / 2:.1f}" y="{ty + fs * 1.05:.1f}" font-size="{fs:.1f}" '
                         f'text-anchor="middle" class="rp-tagtext">✗ {label}</text></g>')
            delay += 1.0
        else:
            parts.append(f'<line class="rp-draw rp-carry" x1="{X0:.1f}" y1="{Y1 + 6 * u:.1f}" x2="{X1:.1f}" '
                         f'y2="{Y1 + 6 * u:.1f}" pathLength="1" stroke-width="{5 * u:.1f}" style="animation-delay:{d + .1:.2f}s"/>')
    return (f'<div class="rp-page"><img src="data:image/jpeg;base64,{b64}" alt="Your marked work"/>'
            f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet">{"".join(parts)}</svg></div>')


def empty_tracker() -> dict:
    return {"checked": 0, "clean": 0, "counts": {}}


def update_tracker(tracker: dict | None, result: dict) -> dict:
    t = dict(tracker or empty_tracker())
    counts = dict(t.get("counts") or {})
    t["checked"] = int(t.get("checked", 0)) + 1
    if result.get("has_error"):
        k = result.get("error_type", "other")
        counts[k] = counts.get(k, 0) + 1
    else:
        t["clean"] = int(t.get("clean", 0)) + 1
    t["counts"] = counts
    return t


def render_tracker_html(tracker: dict | None) -> str:
    t = tracker or empty_tracker()
    checked = int(t.get("checked", 0))
    if not checked:
        return '<div class="rp-tracker">Check a few pages and RedPen will show which slips you make most often.</div>'
    rows = sorted((t.get("counts") or {}).items(), key=lambda kv: -kv[1])
    top = max([v for _, v in rows] or [1])
    bars = "".join(f'<div class="rp-row"><span class="rp-name">{ERROR_TYPES[k][0]}</span><span class="rp-bar">'
                   f'<span style="width:{v / top * 100:.0f}%"></span></span><span class="rp-num">{v}</span></div>'
                   for k, v in rows)
    if rows:
        k, v = rows[0]
        insight = (f'<div class="rp-insight"><b>Your most common slip: {ERROR_TYPES[k][0].lower()}</b> '
                   f"({v} of {checked} {'page' if checked == 1 else 'pages'}). Tip: {ERROR_TYPES[k][1]}</div>")
    else:
        insight = '<div class="rp-insight"><b>No slips so far.</b> Keep going!</div>'
    return (f'<div class="rp-tracker"><div class="rp-stats"><span><b>{checked}</b> '
            f'{"page" if checked == 1 else "pages"} checked</span>'
            f'<span><b>{t.get("clean", 0)}</b> with no mistakes</span></div>{insight}{bars}</div>')
