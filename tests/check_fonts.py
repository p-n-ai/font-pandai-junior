#!/usr/bin/env python3
"""Check a Pandai Junior build before release.

    python tests/check_fonts.py

Checks every font in fonts/ and web/ for:
  * version, copyright, licence and vendor metadata;
  * the characters Malaysian schools need (Rumi, Jawi, maths, science,
    Greek, worksheet symbols) in all ten Pandai Junior styles;
  * the practice faces: no solid shapes left, hand-traced A-Z, a-z and 0-9
    unchanged from the source, every source character still present, and a
    guide line inside every Outline character. The first three need the
    source/ folder, which is not in the repository, and are skipped
    without it;
  * that the contours of every glyph run the same way round (clockwise), so
    letters and their accents get the same weight on screen;
  * that accented letters are drawn on the same letter as Basic Latin;
  * that every font compiles again after a full read.

Exits with status 1 if anything fails.
"""

import io
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTCollection, TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_pandai_junior as B  # noqa: E402

failures = []


def check(ok, what):
    if not ok:
        failures.append(what)
    return ok


RUMI = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
PUNCTUATION = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~¡¿«»“”‘’…•–—·"
ACCENTS = "àáâãäåāăąçèéêëēėęěìíîïīñòóôõöøōùúûüūýÿ" "ÀÁÂÃÄÅĀÇÈÉÊËĒÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝßæœ"
JAWI = ("ابتثجحخدذرزسشصضطظعغفقكلمنوهءي" "ڠڤچݢڽۏ" "ةىئؤأإآ" "،؛؟٠١٢٣٤٥٦٧٨٩"
        "ًٌٍَُِّْٰ")
# Jawi letters that join to the letter before and the letter after.
JAWI_JOINS_BOTH_SIDES = "بتثجحخسشصضطظعغفقكلمنهي" "ڠڤچݢڽ" "کپئ"
# Words with ڽ at the start, in the middle and at the end, spelt as in Kamus
# Dewan (prpm.dbp.gov.my): nyanyi, menyanyi, banyak, punya, nyamuk, bunyi,
# minyak, kenyang, senyum, penyu, tanya, hanya. Then ڽ and ۑ between two
# joining letters.
JAWI_WORDS = ["ڽاڽي", "مڽاڽي", "باڽق", "ڤوڽا", "ڽاموق", "بوڽي", "ميڽق", "کڽڠ", "سڽوم", "ڤڽو",
              "تاڽ", "هاڽ", "بڽب", "بۑب"]
MATHS = "×÷−±=≠<>≤≥≈√∛π°%‰½¼¾²³₂₃∈∉⊂⊆∪∩∅ξ∠⊥∥△∝∞∑∫∴∵"
SCIENCE = "℃ℓµΩΔλ⇌→←↑↓"
GREEK = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρσςτυφχψω"
WORKSHEET = "□■☐☑✓✔✗✘★☆●○"
SCHOOL = RUMI + PUNCTUATION + ACCENTS + JAWI + MATHS + SCIENCE + GREEK + WORKSHEET
PRACTICE_NEEDS = RUMI + PUNCTUATION + ACCENTS
# Accents that sit clear of the letter, on the letters Pandai drew itself.
ACCENTED_ON_BASE = "àáâãäåāăǎȧèéêëēĕėěĝğġģǧǵùúûüũūŭůűǔýÿŷȳñńňĺľďť"


def check_metadata(font, label):
    n = font["name"]
    check(n.getDebugName(5) == f"Version {B.VERSION}", f"{label}: version is {n.getDebugName(5)!r}")
    check(n.getDebugName(0) == B.COPYRIGHT, f"{label}: copyright notice differs")
    check(n.getDebugName(13) == B.LICENSE_DESC, f"{label}: licence description differs")
    check(n.getDebugName(14) == B.LICENSE_URL, f"{label}: licence URL differs")
    check(font["OS/2"].achVendID == B.VENDOR, f"{label}: vendor is {font['OS/2'].achVendID!r}")
    check(abs(font["head"].fontRevision - float(B.VERSION)) < 0.0005, f"{label}: head.fontRevision differs")


def runs_backwards(font, name):
    """True if a simple glyph's contours run anticlockwise overall."""
    glyf = font["glyf"]
    g = glyf[name]
    if g.isComposite() or g.numberOfContours <= 0:
        return False
    coords, ends, _ = g.getCoordinates(glyf)
    pts, area, s = list(coords), 0, 0
    for e in ends:
        c = pts[s:e + 1]
        area += sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))
        s = e + 1
    return area > 0


def check_compiles(font, label):
    try:
        for tag in font.keys():
            if tag != "GlyphOrder":
                font[tag]
        font.save(io.BytesIO())
    except Exception as e:  # noqa: BLE001
        check(False, f"{label}: does not compile ({e})")


def joining_forms(font):
    """{feature: {glyph: its form}} for the features that join Arabic letters."""
    gsub = font["GSUB"].table
    forms = {"init": {}, "medi": {}, "fina": {}}
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag in forms:
            for index in record.Feature.LookupListIndex:
                for st in gsub.LookupList.Lookup[index].SubTable:
                    forms[record.FeatureTag].update(getattr(getattr(st, "ExtSubTable", st), "mapping", None) or {})
    return forms


def check_jawi_joins(font, path, label):
    """Every Jawi letter that joins on both sides needs a start, middle and
    end form. Without one it shows its isolated shape, unjoined, in a word."""
    cmap, forms = font.getBestCmap(), joining_forms(font)
    for tag, where in (("init", "start"), ("medi", "middle"), ("fina", "end")):
        unjoined = [c for c in JAWI_JOINS_BOTH_SIDES if cmap[ord(c)] not in forms[tag]]
        check(not unjoined, f"{label}: no form for the {where} of a word: {' '.join(unjoined)}")
    # Nya at the start and in the middle is the same tooth as peh, dots below.
    for tag in ("init", "medi"):
        check(forms[tag].get(cmap[0x06BD]) == forms[tag].get(cmap[0x067E]),
              f"{label}: {tag} form of ڽ is not the three-dots-below tooth of پ")
    # Shape real words too, if HarfBuzz is installed.
    if path.suffix != ".ttf" or not shutil.which("hb-shape"):
        return
    isolated = {cmap[ord(c)] for c in JAWI_JOINS_BOTH_SIDES + "ۑ"}
    for word in JAWI_WORDS:
        out = subprocess.run(["hb-shape", "--no-positions", "--no-clusters", str(path), word],
                             capture_output=True, text=True).stdout.strip()
        glyphs = out.strip("[]").split("|")[::-1]   # hb-shape lists right-to-left text backwards
        # A letter may stay isolated only as the last letter, after one that does not join forward.
        stuck = [g for g in glyphs[:-1] if g in isolated]
        check(out and not stuck, f"{label}: {word} has unjoined letters: {' '.join(stuck) or 'not shaped'}")


def main():
    ttfs =sorted((ROOT / "fonts" / "ttf").glob("*.ttf"))
    woffs = sorted((ROOT / "web").rglob("*.woff2"))
    check(len(ttfs) == 12, f"expected 12 TTFs in fonts/ttf, found {len(ttfs)}")
    check(len(woffs) == 24, f"expected 24 WOFF2 files in web/, found {len(woffs)}")

    for path in ttfs + woffs:
        label = str(path.relative_to(ROOT))
        f = TTFont(path)
        check_metadata(f, label)
        cmap = f.getBestCmap()
        practice = "Dashed" in path.name or "Outline" in path.name
        needs = PRACTICE_NEEDS if practice else SCHOOL
        missing = [c for c in needs if ord(c) not in cmap]
        check(not missing, f"{label}: missing {''.join(missing)}")
        if not practice:
            check_jawi_joins(f, path, label)
        if path.suffix == ".ttf":
            check_compiles(f, label)
            backwards = [n for n in f.getGlyphOrder() if runs_backwards(f, n)]
            check(not backwards, f"{label}: {len(backwards)} glyphs run anticlockwise: {' '.join(backwards[:10])}")

    # Accented letters must be drawn on the same letter as Basic Latin.
    for path in ttfs:
        if "Dashed" in path.name or "Outline" in path.name:
            continue
        f = TTFont(path)
        cmap, glyf = f.getBestCmap(), f["glyf"]
        odd = []
        for ch in ACCENTED_ON_BASE:
            base = unicodedata.normalize("NFD", ch)[0]
            letter, _ = B._split_marks(B.split_contours(glyf[cmap[ord(ch)]], glyf), f["OS/2"].sxHeight)
            if B._apart(B.glyph_path(f, cmap[ord(base)]), B._cons_path(letter)) > 0.002:
                odd.append(ch)
        check(not odd, f"{path.name}: not drawn on the Basic Latin letter: {''.join(odd)}")

    ttc_path = ROOT / "fonts" / f"{B.PS_FAMILY}-AllStyles.ttc"
    ttc = TTCollection(ttc_path)
    check(len(ttc.fonts) == 12, f"expected 12 faces in the TTC, found {len(ttc.fonts)}")
    for f in ttc.fonts:
        check_metadata(f, f"TTC face {f['name'].getDebugName(6)}")

    # Practice faces against their source
    skipped = not B.PRACTICE_SRC.exists()
    src = {} if skipped else {f["name"].getDebugName(6): f for f in TTCollection(B.PRACTICE_SRC).fonts}
    bold = src.get("PandaiJunior-Bold")
    for ps in () if skipped else ("PandaiJuniorDashed-Regular", "PandaiJuniorOutline-Regular"):
        new, old = TTFont(ROOT / "fonts" / "ttf" / f"{ps}.ttf"), src[ps]
        left = B.solid_leftovers(new, bold)
        check(not left, f"{ps}: {len(left)} glyphs are still solid shapes: {' '.join(left[:10])}")
        ncm, ocm = new.getBestCmap(), old.getBestCmap()
        check(set(ocm) <= set(ncm), f"{ps}: lost characters {sorted(set(ocm) - set(ncm))}")
        for ch in RUMI:
            a = new["glyf"][ncm[ord(ch)]].getCoordinates(new["glyf"])[0]
            b = old["glyf"][ocm[ord(ch)]].getCoordinates(old["glyf"])[0]
            # Same points; the build may only change the order they run in.
            check(sorted(a) == sorted(b), f"{ps}: traced {ch!r} changed")
    outline = TTFont(ROOT / "fonts" / "ttf" / "PandaiJuniorOutline-Regular.ttf")
    glyphs, ocm = outline.getGlyphSet(), outline.getBestCmap()
    bare = []
    for ch in PRACTICE_NEEDS:
        pen = DecomposingRecordingPen(glyphs)
        glyphs[ocm[ord(ch)]].draw(pen)
        # A hollow shape alone is two contours (outside and inside edge).
        if sum(1 for op, _ in pen.value if op == "moveTo") < 3:
            bare.append(ch)
    check(not bare, f"PandaiJuniorOutline-Regular: no guide line inside {''.join(bare)}")

    checked = len(ttfs) + len(woffs) + len(ttc.fonts)
    if skipped:
        print(f"Skipped: the practice faces were not compared with their source ({B.PRACTICE_SRC} not found).")
    if failures:
        print(f"{len(failures)} problem(s) in {checked} fonts:")
        for msg in failures:
            print("  -", msg)
        sys.exit(1)
    print(f"All checks passed for {checked} fonts ({len(ttfs)} TTF, {len(woffs)} WOFF2, {len(ttc.fonts)} TTC faces).")


if __name__ == "__main__":
    main()
