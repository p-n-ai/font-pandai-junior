#!/usr/bin/env python3
"""Draw the sample images in documentation/assets/images/ from the built fonts.

    python tools/make_sample_images.py

Needs the hb-view program from HarfBuzz (macOS: brew install harfbuzz) and
pillow. Run it after a build when the fonts change.
"""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TTF = ROOT / "fonts" / "ttf"
OUT = ROOT / "documentation" / "assets" / "images"
INK, PAPER = "17202B", "FFFFFF"
WIDTH, MARGIN = 1800, 60


def render(font, text, size, tmp):
    out = Path(tmp) / f"{abs(hash((font, text, size)))}.png"
    subprocess.run(["hb-view", f"--font-size={size}", "--margin=0",
                    f"--foreground={INK}", f"--background={PAPER}",
                    "-o", str(out), str(TTF / font), text], check=True)
    im = Image.open(out).convert("RGB")
    bbox = Image.eval(im.convert("L"), lambda v: 255 - v).getbbox()
    return im.crop((bbox[0], 0, bbox[2], im.height)) if bbox else im


def sheet(rows, path):
    """rows: list of (gap above, [(font, text, size), ...] laid out left to right)"""
    with tempfile.TemporaryDirectory() as tmp:
        lines = []
        for gap, parts in rows:
            ims = [render(f, t, s, tmp) for f, t, s in parts]
            h = max(i.height for i in ims)
            w = sum(i.width for i in ims) + 48 * (len(ims) - 1)
            line = Image.new("RGB", (w, h), "#" + PAPER)
            x = 0
            for i in ims:
                line.paste(i, (x, h - i.height))
                x += i.width + 48
            lines.append((gap, line))
        height = sum(g + l.height for g, l in lines) + 2 * MARGIN
        page = Image.new("RGB", (WIDTH, height), "#" + PAPER)
        y = MARGIN
        for gap, line in lines:
            y += gap
            if line.width > WIDTH - 2 * MARGIN:
                line = line.resize((WIDTH - 2 * MARGIN, round(line.height * (WIDTH - 2 * MARGIN) / line.width)))
            page.paste(line, (MARGIN, y))
            y += line.height
        page.save(path, optimize=True)
        print("wrote", path.relative_to(ROOT))


def poster(rows, size, path):
    """Like sheet(), but on a page of a fixed size (width, height), with the
    lines centred. For social previews and font catalogues."""
    width, height = size
    with tempfile.TemporaryDirectory() as tmp:
        lines = []
        for gap, parts in rows:
            ims = [render(f, t, s, tmp) for f, t, s in parts]
            h = max(i.height for i in ims)
            line = Image.new("RGB", (sum(i.width for i in ims) + 48 * (len(ims) - 1), h), "#" + PAPER)
            x = 0
            for i in ims:
                line.paste(i, (x, h - i.height))
                x += i.width + 48
            lines.append((gap, line))
        # Scale everything by one factor so the block fits inside the margins.
        block_w = max(l.width for _, l in lines)
        block_h = sum(g + l.height for g, l in lines)
        k = min((width * 0.88) / block_w, (height * 0.84) / block_h)
        page = Image.new("RGB", size, "#" + PAPER)
        y = round((height - block_h * k) / 2)
        for gap, line in lines:
            y += round(gap * k)
            line = line.resize((max(1, round(line.width * k)), max(1, round(line.height * k))), Image.LANCZOS)
            page.paste(line, ((width - line.width) // 2, y))
            y += line.height
        page.save(path, optimize=True)
        print("wrote", path.relative_to(ROOT), f"{width}x{height}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet([
        (0, [("PandaiJunior-Bold.ttf", "Pandai Junior", 150)]),
        (10, [("PandaiJunior-Regular.ttf", "Saya suka membaca buku cerita di sekolah.", 68)]),
        (0, [("PandaiJunior-Regular.ttf", "ساي سوک ممباچ بوکو چريتا د سکوله", 68)]),
        (10, [("PandaiJunior-Medium.ttf", "½ + ¼ = ¾   x² + y² = r²   ∠ABC = 90°   x ∈ A", 60)]),
        (0, [("PandaiJunior-Medium.ttf", "H₂O   N₂ + 3H₂ ⇌ 2NH₃   37 ℃   λ = 500 nm   □ ✓ ★", 60)]),
        (24, [("PandaiJunior-Light.ttf", "Light", 56), ("PandaiJunior-Regular.ttf", "Regular", 56),
              ("PandaiJunior-Medium.ttf", "Medium", 56), ("PandaiJunior-SemiBold.ttf", "SemiBold", 56),
              ("PandaiJunior-Bold.ttf", "Bold", 56), ("PandaiJunior-Italic.ttf", "Italic", 56),
              ("PandaiJunior-BoldItalic.ttf", "Bold Italic", 56)]),
    ], OUT / "PandaiJunior-sample.png")
    sheet([
        (0, [("PandaiJuniorDashed-Regular.ttf", "Aa Bb Cc 123 saya suka!", 120)]),
        (30, [("PandaiJuniorOutline-Regular.ttf", "Aa Bb Cc 123 saya suka!", 120)]),
    ], OUT / "PandaiJunior-practice.png")
    # Fixed-size pictures: GitHub social preview, link sharing, font catalogues.
    card = [
        (0, [("PandaiJunior-Bold.ttf", "Pandai Junior", 190)]),
        (20, [("PandaiJunior-Regular.ttf", "Saya suka membaca buku cerita di sekolah.", 68)]),
        (10, [("PandaiJunior-Regular.ttf", "ساي سوک ممباچ بوکو چريتا د سکوله", 68)]),
        (10, [("PandaiJunior-Regular.ttf", "ڠ ڤ چ ݢ ڽ ۏ", 68), ("PandaiJunior-Medium.ttf", "½ + ¼ = ¾   H₂O   37 ℃   □ ✓ ★", 60)]),
        (50, [("PandaiJunior-Light.ttf", "Light", 56), ("PandaiJunior-Regular.ttf", "Regular", 56),
              ("PandaiJunior-Medium.ttf", "Medium", 56), ("PandaiJunior-SemiBold.ttf", "SemiBold", 56),
              ("PandaiJunior-Bold.ttf", "Bold", 56)]),
    ]
    poster(card, (1280, 640), OUT / "PandaiJunior-github-social-1280x640.png")
    poster(card, (1200, 630), OUT / "PandaiJunior-og-1200x630.png")
    poster([
        (0, [("PandaiJunior-Bold.ttf", "Pandai Junior", 300)]),
        (10, [("PandaiJunior-Regular.ttf", "Pandai Junior", 150), ("PandaiJunior-Italic.ttf", "Rumi dan Jawi", 150)]),
        (70, [("PandaiJunior-Regular.ttf", "Saya suka membaca buku cerita di sekolah.", 90)]),
        (10, [("PandaiJunior-Regular.ttf", "ساي سوک ممباچ بوکو چريتا د سکوله", 90)]),
        (30, [("PandaiJunior-Regular.ttf", "ڠ ڤ چ ݢ ڽ ۏ", 90), ("PandaiJunior-Regular.ttf", "Aa Bb Gg Qq Il1 0O", 90)]),
        (30, [("PandaiJunior-Medium.ttf", "½ + ¼ = ¾   x² + y² = r²   ∠ABC = 90°   x ∈ A", 76)]),
        (10, [("PandaiJunior-Medium.ttf", "H₂O   N₂ + 3H₂ ⇌ 2NH₃   37 ℃   λ = 500 nm   □ ✓ ★", 76)]),
        (70, [("PandaiJunior-Light.ttf", "Light", 80), ("PandaiJunior-Regular.ttf", "Regular", 80),
              ("PandaiJunior-Medium.ttf", "Medium", 80), ("PandaiJunior-SemiBold.ttf", "SemiBold", 80),
              ("PandaiJunior-Bold.ttf", "Bold", 80)]),
        (10, [("PandaiJunior-LightItalic.ttf", "Light", 80), ("PandaiJunior-Italic.ttf", "Regular", 80),
              ("PandaiJunior-MediumItalic.ttf", "Medium", 80), ("PandaiJunior-SemiBoldItalic.ttf", "SemiBold", 80),
              ("PandaiJunior-BoldItalic.ttf", "Bold", 80)]),
    ], (2400, 1600), OUT / "PandaiJunior-catalog-2400x1600.png")


if __name__ == "__main__":
    main()
