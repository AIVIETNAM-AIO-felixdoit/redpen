# 🖍️ RedPen

**Snap a photo of your handwritten maths. RedPen circles the exact line where it went wrong, then helps you fix it yourself.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Gradio](https://img.shields.io/badge/UI-Gradio-F97316)
![Gemini](https://img.shields.io/badge/AI-Gemini%20(free%20tier)-4285F4?logo=google&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

- 💻 Source code: this repository
- 🏁 Built for **Build Your First AI App 2026** (Yasir Insights, Devpost)

## The problem

Students practising maths at home usually only find out *that* an answer is wrong, not *where*.
Answer keys show the final number. Photo-solver apps solve the problem again from scratch, so the student copies a new solution and never learns which of their own lines broke. A teacher's red pen does the useful thing: it circles the first wrong step. Most students don't have a teacher next to them at 11 pm.

## The solution

RedPen is that red pen, on demand:

1. **Snap or upload** a photo of your handwritten working, on any paper.
2. RedPen reads every line, checks each step against the one above it, and **draws a red circle on the first wrong line** right on your photo. Correct lines get a green tick, lines that only carry the mistake forward get a grey dashed underline.
3. **It does not just give the answer.** A hint ladder goes from a Socratic question → an explanation → the corrected line, one click at a time.
4. **Twin problem:** a fresh problem that trains the same skill, with your answer checked instantly (locally, with SymPy).
5. **Mistake pattern:** RedPen remembers (in your browser only) which kinds of slips you make most, e.g. *"Your most common slip: sign error (3 of 5 pages)"*, plus a tip for that habit.
6. Explanations in 10 languages (English, Tiếng Việt, Español, Français, Português, Bahasa Indonesia, हिन्दी, 中文, العربية, Deutsch).

**Who it helps:** middle/high-school and early university students doing homework alone, students whose parents can't help with maths, and learners studying in a second language.

## How the AI works

| Part | What it does |
|---|---|
| **Google Gemini** (`gemini-flash-latest`, free tier via Google AI Studio) | One multimodal call reads the photo, transcribes every handwritten line, verifies each step, returns the first wrong line with its bounding box (`box_2d`, normalised 0-1000), a mistake category, hint, explanation, corrected line, praise, and a twin problem, all as **structured JSON** against a fixed schema. |
| Model fallback | If the first model is out of free quota or overloaded, RedPen automatically retries with `gemini-flash-lite-latest` (configurable with `REDPEN_MODELS`). |
| **SymPy** | Checks the twin-problem answer locally, so `x = 4`, `4` and `8/2` all count as correct with no extra API call. |
| SVG overlay | The bounding boxes become an animated "teacher marking" overlay: lines are scanned top to bottom, ticks are drawn, the red circle is hand-drawn around the wrong line. |

## Features

- Upload, webcam or paste a photo
- Animated marking on your own handwriting
- 3-step hint ladder (hint → why → fix)
- Twin practice problem with instant answer check
- Personal mistake-pattern tracker (stored in the browser, nothing on a server)
- 12 mistake categories with study tips
- 10 explanation languages

## Run it yourself

```bash
git clone https://github.com/AIVIETNAM-AIO-felixdoit/redpen.git
cd redpen
pip install -r requirements.txt
```

Get a free API key at [Google AI Studio](https://aistudio.google.com/apikey) and create a `.env` file:

```
GEMINI_API_KEY=your_key_here
```

Then:

```bash
python app.py
```

Open http://127.0.0.1:7860, take a photo of a solved problem (one step per line works best) and press **Check my work**.

## Tech stack

Python · Gradio · Google Gemini API (`google-genai`) · Pillow · SymPy · python-dotenv

## Limitations

- Very messy handwriting or blurry photos can be misread; RedPen shows its transcription so you can tell.
- The AI can be wrong. Treat it like a study buddy, not a final grader.
- The free Gemini tier has daily limits.

## Credits

- [Google Gemini API](https://ai.google.dev/) for vision + reasoning
- [Gradio](https://www.gradio.app/) for the web UI
- [SymPy](https://www.sympy.org/) for answer checking
- [Pillow](https://python-pillow.org/) for image handling

## License

MIT
