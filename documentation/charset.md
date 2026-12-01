# Character set support

Each of the ten Pandai Junior styles has **3,386 characters**. The two handwriting-practice fonts have **338**. To see every character, open the [character review page](review/index.html).

## For Malaysian schools

| Subject | Characters |
| --- | --- |
| Bahasa Melayu and English (Rumi) | A–Z, a–z, 0–9, full punctuation, accented letters for loanwords and names |
| Jawi | The Arabic alphabet plus ڠ ڤ چ ݢ ڽ ۏ; vowel marks (baris) including tanwin, sukun, syaddah and alif kecil; Arabic punctuation ، ؛ ؟; Arabic digits ٠١٢٣٤٥٦٧٨٩; joined forms are made automatically |
| Pendidikan Islam | Jawi and Arabic letters with full vowel marking, ﷲ ﷺ ﷽ |
| Mathematics | × ÷ − ± = ≠ < > ≤ ≥ ≈ √ ∛ π ° % ‰ ½ ¼ ¾, automatic fractions, ² ³ ₂ ₃, ∈ ∉ ⊂ ⊆ ∪ ∩ ∅ ξ, ∠ ⊥ ∥ △, ∝ ∞ ∑ ∫, ∴ ∵ |
| Science | ℃ ℓ µ Ω Δ λ η, ⇌ → ← ↑ ↓, H₂O-style subscripts, the full Greek alphabet |
| Worksheets | □ ■ ☐ ☑ ✓ ✔ ✗ ✘ ★ ☆ ● ○ |

Tamil and Chinese are not included. Use a Tamil or Chinese font alongside Pandai Junior for those.

## By Unicode block

| Unicode block | Pandai Junior | Dashed and Outline |
| --- | ---: | ---: |
| Basic Latin | 95 | 95 |
| Latin-1 Supplement | 96 | 96 |
| Latin Extended-A | 127 | 127 |
| Latin Extended-B | 208 | 1 |
| IPA Extensions | 96 | |
| Spacing Modifier Letters | 80 | |
| Combining Diacritical Marks | 106 | |
| Greek and Coptic | 52 | |
| Cyrillic | 220 | |
| Cyrillic Supplement | 48 | |
| Arabic | 252 | |
| Arabic Supplement | 48 | |
| Arabic Extended-A | 40 | |
| Combining Diacritical Marks Extended | 22 | |
| Cyrillic Extended-C | 2 | |
| Phonetic Extensions | 128 | |
| Phonetic Extensions Supplement | 64 | |
| Combining Diacritical Marks Supplement | 18 | |
| Latin Extended Additional | 256 | |
| General Punctuation | 81 | 12 |
| Superscripts and Subscripts | 42 | |
| Currency Symbols | 33 | 1 |
| Combining Diacritical Marks for Symbols | 5 | |
| Letterlike Symbols | 12 | 1 |
| Number Forms | 60 | |
| Arrows | 25 | 4 |
| Mathematical Operators | 51 | 1 |
| Miscellaneous Technical | 36 | |
| Control Pictures | 1 | |
| Enclosed Alphanumerics | 2 | |
| Geometric Shapes | 8 | |
| Miscellaneous Symbols | 11 | |
| Dingbats | 5 | |
| Miscellaneous Mathematical Symbols-A | 7 | |
| Miscellaneous Mathematical Symbols-B | 1 | |
| Supplemental Mathematical Operators | 1 | |
| Latin Extended-C | 32 | |
| Coptic | 2 | |
| Supplemental Punctuation | 28 | |
| Cyrillic Extended-B | 2 | |
| Modifier Tone Letters | 32 | |
| Latin Extended-D | 179 | |
| Kayah Li | 1 | |
| Latin Extended-E | 12 | |
| Private Use Area | 223 | |
| Alphabetic Presentation Forms | 5 | |
| Arabic Presentation Forms-A | 196 | |
| Variation Selectors | 16 | |
| Combining Half Marks | 4 | |
| Arabic Presentation Forms-B | 141 | |
| Specials | 5 | |
| Latin Extended-F | 57 | |
| Mathematical Alphanumeric Symbols | 12 | |
| Latin Extended-G | 37 | |
| Cyrillic Extended-D | 61 | |
| Enclosed Alphanumeric Supplement | 1 | |
| Emoticons | 1 | |
| **Total** | **3,386** | **338** |

The Private Use Area characters come from the base design and are kept for compatibility. New text should use the standard Unicode characters.

## Handwriting-practice fonts

Pandai Junior Dashed and Pandai Junior Outline have the Rumi alphabet with accented letters, digits, punctuation, the euro and trademark signs, arrows and the minus sign. They don't have Jawi, Greek, or the maths and science symbols. On the web, list Pandai Junior after a practice font so missing characters come from Pandai Junior:

```css
.trace { font-family: "Pandai Junior Dashed", "Pandai Junior", sans-serif; }
```

## Web font subsets

The web fonts in [`web/`](../web/) are a **school subset** of these Unicode ranges:

```
U+0000-017F  U+02C6-02DD  U+0300-0308  U+030A-030C  U+0323  U+0327
U+0370-03FF  U+0600-06FF  U+0750-077F  U+200C-200F  U+2000-206F  U+2070-209F
U+20A0-20CF  U+2100-218F  U+2190-21FF  U+2200-22FF  U+2300-23FF  U+25A0-25FF
U+2600-26FF  U+2700-27BF  U+FDF2  U+FDFA  U+FDFD
```

The fonts in [`web/full/`](../web/full/) have every character.
