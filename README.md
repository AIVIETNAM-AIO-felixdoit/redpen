<p align="center"><img src="docs/banner.jpg" alt="RedPen: a red marker circling the wrong line of a handwritten algebra solution" width="100%"></p>

# 🖍️ RedPen

**Snap a photo of your handwritten maths. RedPen circles the exact line where it went wrong, then helps you fix it yourself.**

[![Live demo](https://img.shields.io/badge/demo-live%20on%20Render-DC2626)](https://redpen-zsg7.onrender.com)
[![Demo video](https://img.shields.io/badge/video-YouTube-FF0000?logo=youtube&logoColor=white)](https://youtu.be/OoV0n2xd7LQ)
[![AI](https://img.shields.io/badge/AI-Meta%20Model%20API%20(Muse)-0467DF?logo=meta&logoColor=white)](https://dev.meta.ai/docs)
[![Gradio](https://img.shields.io/badge/UI-Gradio-F97316)](https://www.gradio.app/)
[![Tests](https://img.shields.io/badge/tests-8%20passing-brightgreen)](tests/test_core.py)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

- 🌐 **[Live demo](https://redpen-zsg7.onrender.com)**: no sign-up, click a sample page and press "Check my work". It runs on Render's free plan, so the first visit after a quiet spell can take about a minute to wake up.
- 🎬 **[Demo video](https://youtu.be/OoV0n2xd7LQ)**: 2 minutes, from a broken line of algebra to the mistake tracker
- 🖍️ **[Run it yourself](#run-it-yourself)**: one pip install, one free key, then python app.py. Eight sample pages are built in if you have no homework at hand.
- 📊 **[Evaluation](#evaluation)**: first wrong line found on 8/8 sample pages, with two different models
- 🏁 Built during **Build Your First AI App 2026** (Yasir Insights, Devpost, December 2026). New project, started during the hackathon.

## The problem

When you practise maths alone, you usually only find out *that* your answer is wrong, not *where*.

- An answer key shows the final number. You got `x = -1/3`, the key says `x = -5`. Which of your four lines broke? No idea.
- Photo-solver apps re-solve the problem from scratch. You copy a fresh, perfect solution and never find out which of **your** steps was the problem, so you make the same slip next week.
- A teacher's red pen does the useful thing: it circles the first wrong step. But most students don't have a teacher next to them at 11 pm, and many parents can't help with algebra, or don't speak the language the homework is in.

RedPen is for middle-school, high-school and early university students doing homework on their own.

## Features

| | Feature | Example |
|---|---|---|
| 🖍️ | **Marks your own page** | Green ticks on correct lines, a hand-drawn red circle on the first wrong line, grey dashes under lines that only carry the mistake forward. Animated like a teacher marking. |
| 🪜 | **Hint ladder, not answers** | 1) *"When you move +7 to the right side, what sign should it have?"* → 2) why it's wrong → 3) the corrected line. One click at a time. |
| 🔁 | **Twin problem** | A new problem that trains the same skill (`4x + 3 = x - 9`). Your answer is checked instantly, so `x = -4`, `-4` and `-8/2` all count. |
| 📊 | **Mistake pattern** | *"Your most common slip: sign error (2 of 4 pages)"* plus a tip for that habit. Stored only in your browser. |
| 🌍 | **10 languages** | Hints and explanations in English, Tiếng Việt, Español, Français, Português, Bahasa Indonesia, हिन्दी, 中文, العربية, Deutsch. |
| 📷 | **Any input** | Upload, webcam, or paste from clipboard. |

<p align="center">
  <img src="docs/screens/01-marked.jpg" width="49%" alt="RedPen circles line 2 of a solution with a sign error">
  <img src="docs/screens/02-hints-twin.jpg" width="49%" alt="Hint ladder and twin problem answered correctly">
</p>
<p align="center">
  <img src="docs/screens/04-vietnamese.jpg" width="49%" alt="Explanation in Vietnamese for a quadratic sign error">
  <img src="docs/screens/06-tracker.jpg" width="49%" alt="Mistake pattern tracker after four pages">
</p>

## How it works

```mermaid
flowchart LR
    A[📷 Photo of handwritten work] --> B[Resize + JPEG<br/>redpen_core.prepare_image]
    B --> C[Meta Model API<br/>muse-ember-1.1<br/>vision + JSON schema]
    C -- rate limit / error --> C2[Fallback model<br/>muse-spark-1.3]
    C --> D[Validate + repair JSON<br/>redpen_core._clean]
    C2 --> D
    D --> E[Animated SVG overlay<br/>render_marked_html]
    D --> F[Hint ladder + twin problem<br/>app.py]
    F --> G[SymPy answer check<br/>check_answer]
    D --> H[Mistake tracker<br/>browser localStorage]
```

1. **One multimodal call.** The photo and a marking prompt go to Meta's Model API (`muse-ember-1.1`) through its OpenAI-compatible Chat Completions endpoint. `response_format` is a JSON Schema, so the model must return: every line's transcription and bounding box (`box_2d`, normalised 0-1000), the index of the first wrong line, one of 12 mistake categories, a Socratic hint, an explanation, the corrected line, one specific piece of praise, and a twin problem with its answer.
2. **Repair before trusting it.** `_clean()` clamps and un-swaps boxes, re-derives every line's status from the first error index, and drops an error index that points outside the page.
3. **Draw on the student's own page.** The boxes become an SVG overlay on top of the photo: a scan bar sweeps each line, ticks and the red circle draw themselves with CSS stroke animations.
4. **Local where possible.** The twin-problem answer is checked with SymPy, and the mistake tracker lives in the browser (`gr.BrowserState`), so only the marking itself costs an API call.

| File | What's in it |
|---|---|
| [`app.py`](app.py) | Gradio UI, hint ladder, twin problem, tracker wiring |
| [`redpen_core.py`](redpen_core.py) | Prompt, JSON schema, Meta/Gemini calls with fallback, box repair, SVG overlay, answer check, tracker |
| [`tools/make_examples.py`](tools/make_examples.py) | Renders the eight sample homework photos |
| [`tools/eval_examples.py`](tools/eval_examples.py) | Runs the sample pages through any model and prints the table below |
| [`tests/test_core.py`](tests/test_core.py) | Offline unit tests |

## What is real and what is simulated

| Part | Status |
|---|---|
| Reading the photo, finding the wrong line, hints, twin problem | ✅ Real, live AI call every time you press **Check my work** |
| Red circle / ticks position | ✅ Real, from the model's bounding boxes |
| Twin-problem answer check | ✅ Real, SymPy, runs locally |
| Mistake tracker | ✅ Real, saved in your browser's local storage |
| Sample homework pages | ⚠️ Generated: written with the Caveat handwriting font on lined paper, then tilted, shaded and noised to look like a phone photo. Your own photos work too. |

## Run it yourself

Requires Python 3.10+.

```bash
git clone https://github.com/AIVIETNAM-AIO-felixdoit/redpen.git
cd redpen
pip install -r requirements.txt
```

Create a `.env` file next to `app.py`:

```
MODEL_API_KEY=your_meta_model_api_key
```

| Variable | Default | Meaning |
|---|---|---|
| `MODEL_API_KEY` | none | Key for [Meta's Model API](https://dev.meta.ai/docs). If set, RedPen uses Meta. |
| `MODEL_API_BASE` | `https://api.meta.ai/v1` | API base URL |
| `REDPEN_MODELS` | `muse-ember-1.1,muse-spark-1.3` | Models to try, in order. The next one is used on rate limit or error. |
| `GEMINI_API_KEY` | none | Optional: used instead of Meta when `MODEL_API_KEY` is not set (`gemini-flash-latest`, then `gemini-flash-lite-latest`). |

Run the app, then open http://127.0.0.1:7860:

```bash
python app.py
```

Run the tests (no API key needed):

```bash
pip install pytest
python -m pytest -q tests
```

Re-run the evaluation (needs a key):

```bash
python tools/eval_examples.py muse-ember-1.1 muse-spark-1.3
```

## Evaluation

Eight sample pages with a known first wrong line: six with one planted mistake (distribution, sign, quadratic sign, fraction/unbalanced equation, exponent rule, arithmetic) and two fully correct solutions. A page counts as right only if the model points at exactly the first wrong line (or says "no mistake" on a correct page).

| Model | First wrong line | Mistake category | Mean time per page |
|---|---|---|---|
| `muse-ember-1.1` (default) | **8 / 8** | 8 / 8 | 8.8 s |
| `muse-spark-1.3` (fallback) | **8 / 8** | 8 / 8 | 13.9 s |

Both models found every line, so I picked `muse-ember-1.1` as the default: it is faster, and its boxes sat tighter around the handwriting in my tests (`muse-spark-1.3` tended to place boxes slightly below the ink, which pushes the red circle off the line).

**Compared with checking only the final answer.** On `02-sign-error.jpg` an answer key would only say *"x = -1/3 is wrong, it's x = -5"*. RedPen ticks line 1, circles line 2 (`5x - 2x = -8 + 7`, the +7 kept its sign when it crossed the `=`), marks lines 3 and 4 as carried forward, and asks *"When you move +7 to the right side, what sign should it have?"*

Full per-page table: run the evaluation command above.

## Error handling

| Problem | Cause | What RedPen does | Tested in |
|---|---|---|---|
| No API key on the server | `.env` missing | Clear message asking for `MODEL_API_KEY` | manual |
| Rate limit or API error | Quota, overload, unknown model | Tries the next model in `REDPEN_MODELS`, then shows a friendly "try again" message | manual |
| Not maths | Selfie, blank page | Model sets `is_math = false`, UI asks for a clearer photo | manual |
| Boxes outside the image or swapped | Model output noise | Clamped to 0-1000 and re-ordered | `test_clean_fixes_swapped_and_out_of_range_boxes` |
| Error index points past the last line | Model output noise | Treated as "no mistake found" instead of crashing | `test_clean_handles_out_of_range_error_line` |
| Unknown mistake category | Model output noise | Falls back to "Other mistake" | `test_unknown_error_type_falls_back_to_other` |
| Equivalent answer forms | `4` vs `x = 4` vs `8/2` | SymPy compares values, order-independent for two roots | `test_check_answer_accepts_equivalent_forms` |

## Limitations

- The evaluation uses only eight generated pages. I have not measured accuracy on a large set of real, messy handwriting.
- Works best with one step per line. Geometry diagrams, graphs and long proofs are not supported.
- The AI can be wrong. RedPen shows its transcription and reasoning so the student can disagree; it is a study buddy, not a grader.
- Fixed UI labels are in English; only the AI's hints and explanations follow the chosen language.
- `muse-ember-1.1` is free on Meta's Model API until 15 December 2026; after that each page costs a fraction of a cent.

## Built with

- [Meta Model API](https://dev.meta.ai/docs) (`muse-ember-1.1`, `muse-spark-1.3`) through the [OpenAI Python SDK](https://github.com/openai/openai-python)
- [Gradio](https://www.gradio.app/) for the web UI
- [SymPy](https://www.sympy.org/) for answer checking
- [Pillow](https://python-pillow.org/) for image handling
- [Google Gen AI SDK](https://github.com/googleapis/python-genai) for the optional Gemini fallback
- [Caveat](https://fonts.google.com/specimen/Caveat) font by Impallari Type, SIL Open Font License ([`assets/fonts/OFL.txt`](assets/fonts/OFL.txt)), used only to render the sample pages

## License

MIT, see [LICENSE](LICENSE).
