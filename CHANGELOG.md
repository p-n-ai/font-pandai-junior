# Changelog

The complete change record is [FONTLOG.txt](FONTLOG.txt).

## 1.0.1 (font version 1.001), 2026-12-02

- Fixed: the Jawi letter nya (ڽ) did not join at the start or in the middle of a word, so words such as ڽاڽي (nyanyi) and باڽق (banyak) were drawn with a loose, isolated ڽ. It now joins, with three dots below in those positions, as Jawi is written.
- Fixed the same fault in ۑ (U+06D1).

## 1.0.0 (font version 1.000), 2026-12-01

- First public release: 10 text styles, the Dashed and Outline practice fonts, Rumi, Jawi, Greek and Cyrillic, and school maths and science symbols.
- Web fonts with CSS, and an npm package, `pandai-junior`.
