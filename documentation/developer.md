# Developer information

## Project structure

```
font-pandai-junior/
├── README.md, FONTLOG.txt, CHANGELOG.md, OFL.txt, OFL-FAQ.txt
├── AUTHORS.txt, CONTRIBUTORS.txt
├── package.json           The npm package (web fonts only)
├── fonts/                 Release fonts (built, committed)
│   ├── PandaiJunior-AllStyles.ttc
│   └── ttf/               12 TTF files
├── web/                   Web fonts (built, committed)
│   ├── *.woff2            School subset, with pandai-junior.css and pandai-junior-text.css
│   └── full/              Every character, with pandai-junior.css
├── documentation/         These pages, the specimen and the character review page
│   └── review/            index.html and chars.js (written by the build)
├── publishing/            Draft package files for other registries (Homebrew, AUR, Fontsource)
├── tools/
│   ├── build_pandai_junior.py
│   ├── make_sample_images.py
│   └── make_release_zip.sh
├── tests/
│   └── check_fonts.py
└── requirements.txt
```

The starting files the build reads are not kept in this repository. They are a `source/` folder with three parts: `base/` (the nine Latin, Greek and Cyrillic base fonts), `jawi/` (the four Jawi base fonts) and `practice/` (the hand-traced practice fonts). To build the fonts, ask Pandai Education for a copy (see [Support](support.md)) and put it at `source/`, or name its folder in `PANDAI_JUNIOR_SOURCE`.

## Setting up

You need Python 3.11, 3.12 or 3.13 and the `ttfautohint` program. Python 3.14 can't install the pinned `skia-pathops`.

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
brew install ttfautohint        # macOS; on Linux use your package manager
```

`skia-pathops` is pinned to 0.8.0.post2 because 0.9.x crashes on macOS 26.

## Building

```bash
.venv/bin/python tools/build_pandai_junior.py
```

A full build takes about a minute and a half. It deletes and rewrites `fonts/` and `web/`, and rewrites `documentation/review/chars.js`. It never changes `source/`. A log of what it did is written to `tools/build-log.txt`.

The starting files are read from `source/`. To build from a copy kept somewhere else, name the folder in `PANDAI_JUNIOR_SOURCE`:

```bash
PANDAI_JUNIOR_SOURCE=/path/to/source .venv/bin/python tools/build_pandai_junior.py
```

While trying out changes, `--fast` skips hinting, the web fonts and the TTC:

```bash
.venv/bin/python tools/build_pandai_junior.py --fast
```

## What the build does

For each of the ten styles, `tools/build_pandai_junior.py`:

1. Opens the base font from `source/base/`. Light is built from `PandaiJunior-Thin.ttf`.
2. Rebuilds the accented e's on Pandai's own e (`fix_accented_e`), then every other accented or barred letter on Pandai's own Basic Latin letter (`match_accented_letters`, `match_barred_letters`).
3. Adds the school maths, science, Greek and worksheet characters (`add_missing`).
4. Makes Light Italic by slanting Light 14° (`make_light_italic`).
5. Adds Jawi from the IBM base fonts in `source/jawi/`, scaled, matched to the weight and given round stroke ends (`prepare_jawi`, `round_jawi`, `add_jawi`).
6. Turns every contour to run clockwise, so accents and letters get the same weight on screen (`fix_winding`).
7. Sets the names, version, copyright, licence and vendor (`set_metadata`).
8. Hints with ttfautohint and writes the TTF, the full WOFF2 and the school-subset WOFF2.

Then it:

9. Converts the solid leftovers in the Dashed and Outline practice faces to match their traced letters (`convert_practice`), turns their contours clockwise too, and writes them unhinted.
10. Writes the CSS files, the all-styles TTC and the review page's character data.

## Checking a build

```bash
.venv/bin/python tests/check_fonts.py
```

This checks every font in `fonts/` and `web/` for the right version, copyright, licence and vendor, makes sure all the school characters are present, and checks that the practice faces have no solid shapes left and that their traced letters are unchanged. The practice checks compare the fonts with `source/`; without that folder they are skipped and the script says so. It exits with an error if anything fails.

To look at the result, open [`documentation/review/index.html`](review/index.html) in a browser. If the fonts don't load from a local file, serve the repository folder with a local web server instead:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000/documentation/review/>.

## Making a release

1. Change `VERSION` (and `YEAR` if needed) in `tools/build_pandai_junior.py`.
2. Add an entry at the top of the ChangeLog in [FONTLOG.txt](../FONTLOG.txt) and in [history.md](history.md).
3. Build, run the checks, and look over the review page.
4. Change `version` in `package.json` and add an entry to [CHANGELOG.md](../CHANGELOG.md). Tags and npm use three-part numbers: font version 1.000 is tag `v1.0.0` and npm version `1.0.0`.
5. Run `tools/make_sample_images.py` if the letters changed, then `tools/make_release_zip.sh`. It writes `dist/PandaiJunior-<version>.zip` (fonts, web fonts, documentation and licence files, for the GitHub release) and `dist/PandaiJunior-<version>-catalog.zip` (the ten text TTFs, licence and sample images, for font catalogues), and prints their SHA-256 sums.
6. Commit, tag the commit and create a GitHub release with `PandaiJunior-<version>.zip` attached.
7. Put the new versions and SHA-256 in the drafts in `publishing/` (each takes both the tag number, such as 1.0.0, and the font version, such as 1.000), and run `npm publish`.

## Changing the fonts

Pandai Junior is licensed under the [SIL Open Font License](../OFL.txt). If you make and share a modified version:

- Keep it under the SIL Open Font License, and keep the copyright notices and `OFL.txt`.
- Record your changes in `FONTLOG.txt`.

See [OFL-FAQ.txt](../OFL-FAQ.txt) for more about modifying and redistributing.

To suggest a change to Pandai Junior itself, open an issue or a pull request on [GitHub](https://github.com/p-n-ai/font-pandai-junior).
