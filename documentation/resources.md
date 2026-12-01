# Resources

## Requirements

The fonts work on Windows, macOS, Linux, ChromeOS, iOS and Android, and in all modern web browsers. Jawi needs an app that supports OpenType Arabic shaping, which all current operating systems and browsers do.

## Installation

Download the ZIP from the [latest release](https://github.com/p-n-ai/font-pandai-junior/releases/latest) and unzip it. It has the fonts, the web fonts and this documentation.

| You want | Install |
| --- | --- |
| Everything | [`fonts/PandaiJunior-AllStyles.ttc`](../fonts/PandaiJunior-AllStyles.ttc): all ten styles plus Dashed and Outline in one file. |
| Some styles, or an app that only takes `.ttf` | The matching files in [`fonts/ttf/`](../fonts/ttf/). |

**Windows:** double-click the file and choose **Install**, or right-click it and choose **Install for all users**.

**macOS:** double-click the file and choose **Install** in Font Book.

**Linux:** copy the files to `~/.local/share/fonts/` and run `fc-cache -f`.

**iOS and iPadOS:** install the fonts with a font-installer app from the App Store. They then appear in apps that support custom fonts, such as Pages, Keynote and Word.

**Android and ChromeOS:** most apps can't use installed fonts. Use the fonts in apps or websites that accept font files, such as Canva.

**Canva and other design tools:** upload the `.ttf` files from `fonts/ttf/` (Canva needs a plan that allows font uploads). Google Docs and Google Slides only offer Google's own fonts and can't use uploaded fonts.

## Using the fonts in apps

**Microsoft Word:** Regular, Italic, Bold and Bold Italic are one family called **Pandai Junior**, so the B and I buttons work. Light, Medium and SemiBold are separate entries (**Pandai Junior Light** and so on). The practice fonts are **Pandai Junior Dashed** and **Pandai Junior Outline**.

**Jawi in Word:** Word keeps a separate font for Arabic script. Open *Format → Font* (Windows: *Home → Font* dialog) and set Pandai Junior under **Complex scripts** as well as under **Latin text**. Otherwise Word shows Jawi in its default Arabic font.

**Worksheets:** use Pandai Junior Dashed or Pandai Junior Outline at 48 pt or larger so the dashes and guides are easy to see. Both fonts have extra letter spacing for small hands.

**PDFs:** the licence lets you embed the fonts in PDFs and other documents.

## Keyboards

The fonts don't include keyboards. To type Jawi, add an Arabic keyboard layout in your operating system's language settings; the Jawi letters ڠ ڤ چ ݢ ڽ ۏ are on most Arabic layouts or can be entered with a character picker. To type maths and science symbols, use your app's symbol menu (Word: *Insert → Symbol*) or copy them from the [character review page](review/index.html).

See [Character set support](charset.md) for the characters in the fonts.

## Web fonts

The [`web/`](../web/) folder has WOFF2 web fonts and a ready-made stylesheet:

- `web/*.woff2` is a **school subset**: Rumi and English with accents, Jawi, Greek, punctuation, superscripts and subscripts, currency, fractions, arrows, maths, shapes and worksheet symbols. Each file is about 115–130 KB (the practice fonts are 35–80 KB).
- `web/full/*.woff2` has every character, at about 420–500 KB each.
- `pandai-junior.css` in each folder sets up the families **Pandai Junior** (weights 300–700, normal and italic), **Pandai Junior Dashed** and **Pandai Junior Outline**.
- `web/pandai-junior-text.css` sets up **Pandai Junior** only, without the two practice fonts. It is the stylesheet in the npm package.

To load the fonts from a CDN, with nothing to download:

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/p-n-ai/font-pandai-junior@v1.0.1/web/pandai-junior-text.css">
```

To install them from npm, run `npm install pandai-junior`. The package has the ten text styles and `pandai-junior-text.css`.

To host the files yourself, copy the `web/` folder to your site:

```html
<link rel="stylesheet" href="web/pandai-junior.css">
<style>
  body { font-family: "Pandai Junior", sans-serif; }
  h1 { font-weight: 700; }
  .jawi { font-family: "Pandai Junior", sans-serif; direction: rtl; }
  .trace { font-family: "Pandai Junior Dashed", "Pandai Junior", sans-serif; font-size: 64px; }
  .stroke-order { font-family: "Pandai Junior Outline", "Pandai Junior", sans-serif; font-size: 64px; }
</style>
```

For pages that mix in Tamil or Chinese, list a font for those scripts after Pandai Junior, for example `font-family: "Pandai Junior", "Noto Sans Tamil", "Noto Sans SC", sans-serif;`.

## Font features

The fonts have OpenType features such as fractions, superscripts and alternate letter shapes (for example double-storey a and g). See [Font features](features.md).
