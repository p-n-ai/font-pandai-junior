# Pandai Junior

[![Pandai Junior type sample](documentation/assets/images/PandaiJunior-sample.png)](https://p-n-ai.github.io/font-pandai-junior/documentation/review/)

Pandai Junior is a clear, easy-to-read typeface for Malaysian school children, for both Rumi and Jawi, made by [Pandai Education](https://pandai.org). Its letter shapes are chosen for beginning readers, and it has the maths, science and worksheet symbols used in school, the Jawi letters, and two handwriting-practice fonts for tracing.

**Version 1.001** · 10 styles, Light to Bold, each with an italic · Pandai Junior Dashed and Pandai Junior Outline for handwriting practice · Rumi, Jawi, Greek and Cyrillic · [SIL Open Font License 1.1](OFL.txt)

## [See Pandai Junior in action →](https://p-n-ai.github.io/font-pandai-junior/documentation/review/)

Try the font in your browser, no download needed. Browse all 3,386 characters in every style, compare any letter across the 12 faces, see it on handwriting-book lines, and type your own Rumi or Jawi text to see it in every style at once.

**[Open the Pandai Junior character review](https://p-n-ai.github.io/font-pandai-junior/documentation/review/)** · [Type specimen](https://p-n-ai.github.io/font-pandai-junior/documentation/specimen.html)

## Download

| File | Use it for |
| --- | --- |
| [`fonts/PandaiJunior-AllStyles.ttc`](fonts/PandaiJunior-AllStyles.ttc) | Installing everything at once on Windows or macOS (double-click, then **Install**): the ten Pandai Junior styles plus Dashed and Outline. |
| [`fonts/ttf/`](fonts/ttf/) | Installing single styles, and apps that only take `.ttf` files (such as Canva and many design tools). |
| [`web/`](web/) | Websites and apps. Smaller WOFF2 files with the characters schools use, plus `pandai-junior.css`. |
| [`web/full/`](web/full/) | Websites that need every character the font has. |

To get the fonts, web fonts and documentation in one download, get the ZIP from the [latest release](https://github.com/p-n-ai/font-pandai-junior/releases/latest).

## Install

**Desktop.** Install `fonts/PandaiJunior-AllStyles.ttc` from the download, or single files from `fonts/ttf/`. [Resources](documentation/resources.md#installation) has the steps for each operating system.

**Web, from jsDelivr, with nothing to install:**

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/p-n-ai/font-pandai-junior@v1.0.1/web/pandai-junior-text.css">
<style>
  body { font-family: "Pandai Junior", sans-serif; }
</style>
```

**Web, from npm:**

```bash
npm install pandai-junior
```

```js
import "pandai-junior/web/pandai-junior-text.css";
```

The npm package is also on the jsDelivr and unpkg CDNs:

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pandai-junior@1.0.1/web/pandai-junior-text.css">
<link rel="stylesheet" href="https://unpkg.com/pandai-junior@1.0.1/web/pandai-junior-text.css">
```

`pandai-junior-text.css` has the ten text styles. The npm package has only these; the two practice fonts and the complete fonts in `web/full/` are in this repository and the release ZIP.

## Styles

| Weight | Upright | Italic | CSS `font-weight` |
| --- | --- | --- | --- |
| Light | PandaiJunior-Light | PandaiJunior-LightItalic | 300 |
| Regular | PandaiJunior-Regular | PandaiJunior-Italic | 400 |
| Medium | PandaiJunior-Medium | PandaiJunior-MediumItalic | 500 |
| SemiBold | PandaiJunior-SemiBold | PandaiJunior-SemiBoldItalic | 600 |
| Bold | PandaiJunior-Bold | PandaiJunior-BoldItalic | 700 |

In Word and other desktop apps, Regular, Italic, Bold and Bold Italic appear as **Pandai Junior**; the other weights appear as **Pandai Junior Light**, **Pandai Junior Medium** and **Pandai Junior SemiBold**.

### Handwriting practice

![Pandai Junior Dashed and Outline](documentation/assets/images/PandaiJunior-practice.png)

| Font | What it looks like | File |
| --- | --- | --- |
| **Pandai Junior Dashed** | Thin dashed centre-line letters for children to trace. | [`fonts/ttf/PandaiJuniorDashed-Regular.ttf`](fonts/ttf/PandaiJuniorDashed-Regular.ttf) |
| **Pandai Junior Outline** | Hollow letters with numbered stroke-order dots and direction arrows. | [`fonts/ttf/PandaiJuniorOutline-Regular.ttf`](fonts/ttf/PandaiJuniorOutline-Regular.ttf) |

Both have wider letter spacing for tracing and are meant for large sizes on worksheets. They cover the Rumi alphabet with accents, digits, punctuation and common symbols; use Pandai Junior for Jawi, Greek and maths.

## Character coverage

- Bahasa Melayu (Rumi) and English, with full punctuation, plus the Latin, Greek and Cyrillic coverage of the base design.
- Jawi: the full Arabic alphabet plus ڠ ڤ چ ݢ ڽ ۏ, vowel marks (baris), Arabic punctuation ، ؛ ؟ and digits ٠١٢٣. Joined letter shapes are handled automatically. Jawi stays upright in the italic styles.
- Primary and secondary maths: × ÷ − ± = ≠ < > ≤ ≥ ≈ √ ∛ π ° % ½ ¼ ¾, ² ³ ₂ ₃, ∈ ∉ ⊂ ⊆ ∪ ∩ ∅ ξ, ∠ ⊥ ∥ △, ∝ ∞ ∑ ∫, ∴ ∵.
- Science: ℃ ℓ µ Ω Δ λ, ⇌ → ↑ ↓, the full Greek alphabet, H₂O-style subscripts.
- Worksheets: □ ■ ☐ ☑ ✓ ✔ ✗ ✘ ★ ☆ ● ○.

Each main style has 3,386 characters; the practice fonts have 338. Tamil and Chinese are not included. See [Character set support](documentation/charset.md) for the details.

### Character review page

The [character review page](https://p-n-ai.github.io/font-pandai-junior/documentation/review/) shows every character in all 12 faces: search by character, name or code, compare one character across every face, see it on handwriting-book guide lines, and type your own text in every face at once. It is also in this repository at [`documentation/review/index.html`](documentation/review/index.html), for use offline.

The [type specimen](https://p-n-ai.github.io/font-pandai-junior/documentation/specimen.html) ([`documentation/specimen.html`](documentation/specimen.html)) shows the styles and school subjects on one page.

## Using it on the web

To host the files yourself, copy [`web/`](web/) (the school subset) or [`web/full/`](web/full/) (every character) to your site. `pandai-junior.css` also sets up the two practice fonts:

```html
<link rel="stylesheet" href="web/pandai-junior.css">
<style>
  body { font-family: "Pandai Junior", sans-serif; }
  .trace { font-family: "Pandai Junior Dashed", "Pandai Junior", sans-serif; }
  .stroke-order { font-family: "Pandai Junior Outline", "Pandai Junior", sans-serif; }
</style>
```

**Jawi in Microsoft Word:** Word uses a separate font setting for Arabic script. Choose Pandai Junior under *Format → Font → Complex scripts* as well as under *Latin text*, or Jawi will appear in another font.

## Documentation

- [Documentation index](documentation/index.md)
- [About](documentation/about.md): the project, its sources and credits
- [Resources](documentation/resources.md): installing and using the fonts
- [FAQ](documentation/faq.md): common questions
- [Design](documentation/design.md): how the fonts were made
- [Character set support](documentation/charset.md): which characters are included
- [Font features](documentation/features.md): OpenType features and how to turn them on
- [Developer information](documentation/developer.md): building and changing the fonts
- [Support](documentation/support.md): reporting problems
- [Version history](documentation/history.md)

For a complete list of changes in this version see [FONTLOG.txt](FONTLOG.txt); [CHANGELOG.md](CHANGELOG.md) has a short summary.

## Licence

Pandai Junior is licensed under the SIL Open Font License, Version 1.1. You may use it, embed it in documents, apps and websites, and share it, free of charge. It may not be sold on its own, and modified versions must stay under the same licence and keep the copyright notices.

For copyright and licensing information, see [OFL.txt](OFL.txt), [AUTHORS.txt](AUTHORS.txt) and [CONTRIBUTORS.txt](CONTRIBUTORS.txt). For practical information about using, modifying and redistributing these fonts see [OFL-FAQ.txt](OFL-FAQ.txt).
