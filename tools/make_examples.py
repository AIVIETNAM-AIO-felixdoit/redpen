"""Render sample 'photos' of handwritten maths homework for testing and the demo.

Uses the Caveat handwriting font (SIL OFL) on lined paper, with a slight tilt,
uneven lighting and noise so it looks like a phone photo.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "assets" / "fonts" / "Caveat.ttf"
OUT = ROOT / "examples"

SAMPLES = {
    "01-distribution.jpg": ["Solve: 3(x - 4) = 2x + 5", "3x - 4 = 2x + 5", "3x - 2x = 5 + 4", "x = 9"],
    "02-sign-error.jpg": ["Solve: 5x + 7 = 2x - 8", "5x - 2x = -8 + 7", "3x = -1", "x = -1/3"],
    "03-quadratic.jpg": ["Solve: x^2 - 5x + 6 = 0", "(x - 2)(x - 3) = 0", "x - 2 = 0  or  x - 3 = 0", "x = -2  or  x = -3"],
    "04-all-correct.jpg": ["Solve: 4(x + 1) = 2x + 10", "4x + 4 = 2x + 10", "4x - 2x = 10 - 4", "2x = 6", "x = 3"],
    "05-fraction.jpg": ["Solve: x/2 + x/3 = 5", "3x/6 + 2x/6 = 5", "5x/6 = 5", "5x = 5", "x = 1"],
    "06-exponent.jpg": ["Simplify: (x^3)(x^4)", "= x^(3 * 4)", "= x^12"],
    "07-arithmetic.jpg": ["Solve: 7x - 9 = 5x + 13", "7x - 5x = 13 + 9", "2x = 21", "x = 21/2"],
    "08-quadratic-correct.jpg": ["Solve: x^2 + x - 12 = 0", "(x + 4)(x - 3) = 0", "x + 4 = 0  or  x - 3 = 0", "x = -4  or  x = 3"],
}


def paper(w, h, rnd):
    img = Image.new("RGB", (w, h), (250, 248, 240))
    d = ImageDraw.Draw(img)
    for y in range(170, h, 92):
        d.line([(0, y), (w, y)], fill=(176, 200, 226), width=2)
    d.line([(120, 0), (120, h)], fill=(232, 150, 150), width=3)
    return img


def write_line(img, text, x, y, size, rnd, ink):
    font = ImageFont.truetype(str(FONT), size)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx = x
    for ch in text:
        dy = rnd.uniform(-3, 3)
        d.text((cx, y + dy), ch, font=font, fill=ink)
        cx += d.textlength(ch, font=font) * rnd.uniform(0.97, 1.05)
    img.paste(layer, (0, 0), layer)


def photo_look(img, rnd):
    img = img.rotate(rnd.uniform(-2.5, 2.5), resample=Image.BICUBIC, expand=False, fillcolor=(60, 56, 50))
    w, h = img.size
    shade = Image.new("L", (w, h))
    sd = ImageDraw.Draw(shade)
    for i in range(0, w, 8):  # light falling off to one side
        v = int(255 - 60 * (i / w) ** 1.6)
        sd.rectangle([i, 0, i + 8, h], fill=v)
    dark = Image.new("RGB", (w, h), (90, 85, 75))
    img = Image.composite(img, dark, shade)
    noise = Image.effect_noise((w, h), 14).convert("RGB")
    img = Image.blend(img, noise, 0.05)
    return img.filter(ImageFilter.GaussianBlur(0.6))


def main():
    OUT.mkdir(exist_ok=True)
    for i, (name, lines) in enumerate(SAMPLES.items()):
        rnd = random.Random(i + 3)
        img = paper(1200, 1500, rnd)
        ink = (32, 44, 92, 255) if i % 2 == 0 else (25, 25, 30, 255)
        y = 200
        for j, line in enumerate(lines):
            x = 160 + (0 if j == 0 else 40) + rnd.uniform(-6, 6)
            write_line(img, line, x, y, 84 if j else 78, rnd, ink)
            y += 184
        photo_look(img, rnd).save(OUT / name, quality=88)
        print("wrote", OUT / name)


if __name__ == "__main__":
    main()
