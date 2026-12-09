"""RedPen: snap a photo of your handwritten maths, see the exact line where it went wrong."""

from pathlib import Path

import gradio as gr
from dotenv import load_dotenv

import redpen_core as rp

load_dotenv()

CSS = """
.rp-wrap{text-align:center}
.rp-page{position:relative;display:inline-block;line-height:0;max-width:100%}
.rp-page img{max-width:100%;max-height:560px;width:auto;height:auto;border-radius:10px;display:block}
.rp-page svg{position:absolute;inset:0;width:100%;height:100%}
.rp-scan{fill:#fde68a;opacity:0;animation:rpScan .45s ease-out forwards}
.rp-draw{fill:none;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;
  animation:rpDraw .35s ease-out forwards}
.rp-tick{stroke:#16a34a}.rp-circle{stroke:#dc2626}.rp-carry{stroke:#9ca3af;stroke-dasharray:.03 .03;stroke-dashoffset:0;opacity:0;animation:rpFade .3s forwards}
.rp-pop{opacity:0;animation:rpFade .35s ease-out forwards}
.rp-tag{fill:#dc2626}.rp-tagtext{fill:#fff;font-weight:700;font-family:sans-serif}
@keyframes rpScan{0%{opacity:0}40%{opacity:.45}100%{opacity:0}}
@keyframes rpDraw{to{stroke-dashoffset:0}}
@keyframes rpFade{to{opacity:1}}
.rp-tracker{padding:8px}.rp-stats{display:flex;gap:24px;margin-bottom:8px}
.rp-insight{background:#fef2f2;border-left:4px solid #dc2626;padding:8px 12px;margin:8px 0;border-radius:6px}
.rp-row{display:flex;align-items:center;gap:10px;margin:6px 0}.rp-name{width:170px}
.rp-bar{flex:1;background:#f3f4f6;border-radius:6px;height:14px;overflow:hidden}
.rp-bar span{display:block;height:100%;background:#dc2626}
#rp-title h1{font-size:2.4rem;margin-bottom:0}
"""

EXAMPLES = [str(p) for p in sorted((Path(__file__).parent / "examples").glob("*.jpg"))]

HINT_LABELS =["Give me a hint", "Explain the mistake", "Show the fix", "Show the fix"]


def check(image, language, tracker):
    if image is None:
        raise gr.Error("Upload or take a photo of your handwritten work first.")
    try:
        result, model = rp.analyze(image, language)
    except rp.RedPenError as e:
        raise gr.Error(str(e))
    if not result.get("is_math"):
        raise gr.Error("I couldn't find handwritten maths in this photo. Try a clearer, closer shot.")
    tracker = rp.update_tracker(tracker, result)
    marked = f'<div class="rp-wrap">{rp.render_marked_html(image, result)}</div>'
    if result["has_error"]:
        n = result["error_line"] + 1
        verdict = (f"### ✗ Line {n}: {result['error_title']}\n"
                   f"Everything above line {n} is correct. 👍 {result['praise']}")
    else:
        verdict = f"### ✓ Every step checks out!\n👍 {result['praise']}"
    twin = f"**Try a twin problem:** {result['twin_problem']}"
    return (marked, verdict, result, 0, gr.update(value=HINT_LABELS[0], visible=result["has_error"]), "",
            twin, gr.update(visible=True), "", "", tracker, rp.render_tracker_html(tracker), f"Checked with {model}")


def next_hint(result, level):
    if not result or not result.get("has_error"):
        return level, gr.update(), ""
    level = min(level + 1, 3)
    shown = [f"🤔 **Hint:** {result['hint']}"]
    if level >= 2:
        shown.append(f"📖 **Why:** {result['explanation']}")
    if level >= 3:
        shown.append(f"✏️ **Line {result['error_line'] + 1} should be:** `{result['corrected_line']}`  \n"
                     f"**Final answer:** `{result['correct_final_answer']}`")
    return level, gr.update(value=HINT_LABELS[level], visible=level < 3), "\n\n".join(shown)


def check_twin(answer, result):
    if not result:
        return ""
    if rp.check_answer(answer, result["twin_answer"]):
        return "✅ Correct! You fixed that habit."
    return "❌ Not quite. Check each line as you go, then try again."


with gr.Blocks(title="RedPen") as demo:
    tracker = gr.BrowserState(rp.empty_tracker(), storage_key="redpen_tracker")
    result_state = gr.State(None)
    hint_level = gr.State(0)

    gr.Markdown("# 🖍️ RedPen\n**Snap your handwritten maths. RedPen circles the exact line where it went wrong "
                "— then helps you fix it yourself.**", elem_id="rp-title")
    with gr.Row():
        with gr.Column(scale=1):
            image = gr.Image(type="pil", sources=["upload", "webcam", "clipboard"], label="Your handwritten work", height=560)
            language = gr.Dropdown(rp.LANGUAGES, value="English", label="Explain in")
            btn = gr.Button("🖍️ Check my work", variant="primary", size="lg")
            gr.Examples(examples=EXAMPLES, inputs=image, label="No homework at hand? Try a sample page")
            model_info = gr.Markdown()
        with gr.Column(scale=1):
            marked = gr.HTML('<div style="padding:40px;text-align:center;color:#6b7280">Your marked page appears here.</div>')
            verdict = gr.Markdown()
            hint_btn = gr.Button(HINT_LABELS[0], visible=False)
            hints = gr.Markdown()
            with gr.Group(visible=False) as twin_box:
                twin_md = gr.Markdown()
                with gr.Row():
                    twin_in = gr.Textbox(placeholder="Your answer, e.g. x = 4", show_label=False, scale=3)
                    twin_btn = gr.Button("Check answer", scale=1)
                twin_out = gr.Markdown()
    with gr.Accordion("📊 My mistake pattern", open=True):
        tracker_html = gr.HTML(rp.render_tracker_html(None))

    btn.click(check, [image, language, tracker],
              [marked, verdict, result_state, hint_level, hint_btn, hints, twin_md, twin_box, twin_out, twin_in,
               tracker, tracker_html, model_info])
    hint_btn.click(next_hint, [result_state, hint_level], [hint_level, hint_btn, hints])
    twin_btn.click(check_twin, [twin_in, result_state], twin_out)
    demo.load(rp.render_tracker_html, tracker, tracker_html)

if __name__ == "__main__":
    demo.launch(css=CSS, theme=gr.themes.Soft(primary_hue="red"))
