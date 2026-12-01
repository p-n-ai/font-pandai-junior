# Version history

The full log, with the notes the licence asks for, is in [FONTLOG.txt](../FONTLOG.txt).

## 1.001 (2 December 2026)

- Jawi: nya (ڽ) now joins at the start and in the middle of a word, as in ڽاڽي (nyanyi), باڽق (banyak) and ڤوڽا (punya). In 1.000 it showed its isolated shape there, unjoined. In those positions it has three dots below, like پ; alone and at the end of a word it keeps three dots above.
- The same fix for ۑ (U+06D1), which is not a Jawi letter.

## 1.000 (1 December 2026)

First release.

- Pandai's own lowercase e, also used for the accented forms é è ê ë ē ě ĕ ė ẹ ẻ ẽ ế ề ể ễ ệ and others.
- New Light weight (300) and Light Italic.
- Added characters for school maths, science and worksheets: ∈ ∉ ∪ ∩ ∝ ∠ ⊥ ∇ ∀ ∛ ∶ ⇌ ℃ □ ■ △ ● ★ ☆ ✔ ✘.
- Completed the Greek alphabet: Α Β Ε Ζ Η Ι Κ Λ Μ Ν Ο Ρ Σ Τ Υ Φ Χ and ε ζ η ι κ ν ξ ο ς τ υ ψ.
- Added Jawi, including ڠ ڤ چ ݢ ڽ ۏ, the vowel marks used in Pendidikan Islam, Arabic punctuation and digits. Jawi stays upright in the italic styles.
- Added two handwriting-practice fonts: Pandai Junior Dashed (thin dashed centre lines for tracing) and Pandai Junior Outline (hollow letters with stroke-order guides). Every character is in the practice style.
- Jawi letters have round stroke ends, round dots and rounded outer bends, like the Latin letters. The edges where letters join are unchanged.
- Pandai Junior Outline: every character has the dashed guide line inside it, including accents, punctuation, symbols and dots.
- All twelve fonts: every contour runs clockwise, so accents are drawn at the same weight as their letters on screen. Shapes are unchanged.
- Accented and barred letters use the same letter shapes as Basic Latin (for example à ý ğ ü ď ť ę, and đ ŧ).
- All styles in one installable collection, `PandaiJunior-AllStyles.ttc`.
- Hinted with ttfautohint for clearer small text on Windows.
- Web fonts (WOFF2): complete fonts and a smaller school subset, with CSS. `web/pandai-junior-text.css` has the ten text styles without the practice fonts.
