# Design

## Letters for beginning readers

Pandai Junior's Latin letters come from an open-source typeface by SIL Global, a sans-serif designed for people learning to read. Its letter shapes follow the way children are taught to write:

- single-storey **a** and **g**;
- **I**, **l** and **1** are clearly different;
- **q** has a tail, so it isn't a mirrored **p**, and **b** and **d** aren't mirror images either;
- open, generous spacing and clear, simple shapes.

## What Pandai Education changed

**A new lowercase e.** Pandai Junior has its own e with a curled end. All the accented e's (é è ê ë ē ě ĕ ė ẹ ẻ ẽ ế ề ể ễ ệ and others) are rebuilt on the new e, so they match.

**A Light weight and Light Italic.** The family runs from Light (300) to Bold (700). Light Italic is made from Light: slanted 14°, like the other italics, and scaled to 98% to match their proportions. Shapes that stay upright in the other italics, such as ☐, ✓ and ✗, stay upright in Light Italic too.

**New characters for school.** Maths, science and worksheet characters that the base design didn't have were added in every style: ∈ ∉ ∪ ∩ ∝ ∠ ⊥ ∇ ∀ ∛ ∶ ⇌ ℃ □ ■ △ ● ★ ☆ ✔ ✘. The Greek alphabet was completed (capitals Α Β Ε Ζ Η Ι Κ Λ Μ Ν Ο Ρ Σ Τ Υ Φ Χ and lowercase ε ζ η ι κ ν ξ ο ς τ υ ψ), so Greek letters used in maths and science are all present.

Where possible, new characters reuse parts of existing letters, so their strokes match. Some were drawn by the build script; those are listed [below](#characters-that-need-a-designers-review).

## Jawi

The Jawi letters come from an open-source typeface by IBM Corp., a clear, modern Arabic design whose simple strokes sit well beside Pandai Junior's Latin letters.

- **Size.** The Arabic letters are scaled so that alef is as tall as Pandai Junior's l.
- **Weight.** Each Pandai Junior weight takes the weight of IBM's typeface whose strokes are closest in thickness:

  | Pandai Junior | IBM's typeface |
  | --- | --- |
  | Light | Light |
  | Regular | Medium |
  | Medium | SemiBold |
  | SemiBold | Bold |
  | Bold | Bold, made slightly heavier |

- **Round ends.** IBM's letters end in flat cuts and sharp corners. The build rounds every stroke end, every dot and the outside of every sharp bend, so the Jawi letters have the same round ends as the Latin letters. The edges where one letter joins the next stay flat, so joined letters still meet cleanly.
- **Shaping.** IBM's OpenType shaping is kept, so Jawi letters join and vowel marks (baris) are placed automatically, just as in IBM's typeface.
- **Italics.** Arabic script has no italic, so the italic styles use upright Jawi.

All the Jawi letters, ڠ ڤ چ ݢ ڽ ۏ, the vowel marks used in Pendidikan Islam, Arabic punctuation and Arabic digits are included.

## Handwriting-practice fonts

![Pandai Junior Dashed and Outline](assets/images/PandaiJunior-practice.png)

**Pandai Junior Dashed** shows each letter as a thin dashed line along the middle of the stroke, for children to trace. **Pandai Junior Outline** shows hollow letters with numbered dots and arrows for stroke order.

Pandai Education traced A–Z, a–z and 0–9 by hand in both fonts. The build script makes the rest of each font match:

- **Dashed:** accents, punctuation, symbols and special letters are turned into dashed centre lines with the same pattern as the traced letters (dashes 28 units wide, 72 on and 54 off). Dots, such as the dots on i, j, ! and ?, are small solid dots.
- **Outline:** the same characters become hollow outlines with the traced letters' line thickness. Inside each one runs the same centre line as in Dashed, drawn as the thin dashed guide line the traced letters have (dashes 13 units wide, 50 on and 34.5 off), with a small dot in the middle of each dot. They have no stroke-order numbers or arrows.
- **Accented letters** such as é, ç and ñ are built from the traced letter and the converted accent, placed as they are on the capitals.

Both fonts have extra letter spacing so children have room to trace.

## Accented and barred letters

Pandai Education drew its own a, b, d, e, g, p, t and y, and made smaller changes to f, l, u, w and (in the italics) h, i, j, m, n and r. The accented letters in Latin-1 Supplement, Latin Extended-A, Latin Extended-B and beyond still had the old shapes inside them, so the a in à, the y in ý and the g in ğ did not match Basic Latin.

The build rebuilds every accented letter as the Basic Latin letter plus the accents it already had (`match_accented_letters`). Accents above stay centred over the top of the letter, accents below under its foot, and the apostrophe of ď ľ ť keeps its gap from the stem. An ogonek, cedilla or horn is cut off the old letter and joined to the new one in the same place. The barred letters đ ŧ ǥ ɏ ƀ are the Basic Latin letter with the old bar drawn again (`match_barred_letters`).

Not changed: letters whose shape is their own design and not a Basic Latin letter with something added. These are the hooked letters (ƴ ɠ ɓ ɗ ƥ ƭ ʈ), ligatures (æ œ), turned letters (ǝ ə ʇ ʎ ɐ), ʉ and the other IPA letters. They keep the base fonts' shapes.

## Contour direction

In a TrueType font the outside of every shape should run clockwise. Many of the base letters and all the traced practice letters ran anticlockwise, while their accents ran clockwise. Nothing shows in print, but on screen macOS and Chrome thicken thin strokes, and in a mixed letter such as Ñ or Š they thinned the accent instead. It showed most in Dashed, where some accents looked much lighter than their letters. The build turns every glyph the right way round (`fix_winding`). The shapes are unchanged.

## Characters that need a designer's review

These characters were drawn by the build script from parts of existing letters, and would benefit from a type designer's review:

- Greek: ζ ξ ς ψ υ Φ
- Symbols: ∠ ⊥ △ ★ ☆
- ą ę ų ţ ȩ ơ ư: the ogonek, cedilla or horn was moved from the old letter to the new one by the build script.
- In the practice fonts: centre lines and outlines of characters other than A–Z, a–z and 0–9. Where several strokes cross (as in &, * and ð) the dashes can bunch up.

Use the [character review page](review/index.html) to look at any character in every style.
