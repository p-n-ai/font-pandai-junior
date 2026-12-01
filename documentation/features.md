# Font features

Pandai Junior uses OpenType features to join Jawi letters, place accents and vowel marks, and offer alternate letter shapes. The features that shape text work automatically. The optional ones have to be turned on in your app or CSS.

The handwriting-practice fonts, Pandai Junior Dashed and Pandai Junior Outline, have no OpenType features.

## Automatic features

| Feature | What it does |
| --- | --- |
| `ccmp`, `locl` | Composes and decomposes accented letters; language-specific forms |
| `mark`, `mkmk` | Places accents, and Jawi vowel marks, on their letters and on each other |
| `kern` | Adjusts spacing between letter pairs |
| `init`, `medi`, `fina`, `rlig`, `calt` | Joins Jawi letters (start, middle and end forms) and makes required ligatures such as lam-alef |
| `liga` | Standard Latin and Cyrillic ligatures |

## Optional features

| Feature | What it does | CSS |
| --- | --- | --- |
| `frac` | Fractions: 1/2 becomes a fraction like ½ | `font-variant-numeric: diagonal-fractions;` |
| `sups` | Superscript digits and letters | `font-variant-position: super;` |
| `subs` | Subscript digits and letters, such as H₂O | `font-variant-position: sub;` |
| `smcp` | Small capitals from lowercase | `font-variant-caps: small-caps;` |
| `c2sc` | Small capitals from capitals | `font-variant-caps: all-small-caps;` |
| `dlig` | Discretionary Jawi ligatures | `font-variant-ligatures: discretionary-ligatures;` |
| `salt` | Stylistic alternates for Jawi | `font-feature-settings: "salt";` |
| `aalt` | Lists every alternate, for design apps' glyph pickers | (used by apps, not CSS) |

### Stylistic sets

| Feature | Name |
| --- | --- |
| `ss01` | Double-storey a and g |
| `ss04` | Barred-bowl forms |
| `ss05` | Slanted italic specials |
| `ss06` | Open-top numeral four |
| `ss13` | Double-storey a |
| `ss14` | Double-storey g |

### Character variants

| Feature | Name | Feature | Name |
| --- | --- | --- | --- |
| `cv01` | One | `cv49` | Lowercase p hook |
| `cv04` | Four | `cv51` | Lowercase q |
| `cv06` | Six | `cv52` | Capital Q |
| `cv07` | Seven | `cv55` | Capital R tail |
| `cv09` | Nine | `cv56` | Lowercase t |
| `cv10` | Zero | `cv57` | Capital T hook |
| `cv13` | Capital B hook | `cv62` | V hook |
| `cv17` | Capital D hook | `cv67` | Lowercase y |
| `cv19` | Lowercase ezh curl | `cv68` | Capital Y hook |
| `cv20` | Capital Ezh | `cv69` | Clicks |
| `cv25` | Lowercase rams horn | `cv70` | Modifier apostrophe |
| `cv28` | Capital H stroke | `cv71` | Modifier colon |
| `cv30` | Capital I | `cv75` | Vietnamese diacritics |
| `cv31` | Lowercase i | `cv76` | Ogonek |
| `cv34` | Lowercase j | `cv77` | Caron |
| `cv35` | Capital J | `cv79` | Kayan diacritics |
| `cv37` | Lowercase J stroke hook | `cv80` | Cyrillic E |
| `cv39` | Lowercase l | `cv81` | Cyrillic lowercase shha |
| `cv43` | Capital Eng | `cv82` | Cyrillic breve |
| `cv44` | Capital N left hook | `cv84` | Serbian and Macedonian Cyrillic |
| `cv46` | Open O | `cv90` | Chinantec tones |
| `cv47` | OU | `cv91` | Tone letters |
| | | `cv92` | Tone contour staves |
| | | `cv98` | Empty set |

`cv25`, `cv43` and `cv62` have more than one alternate. Choose one by number, for example `font-feature-settings: "cv43" 2;`.

## Turning features on

**CSS:**

```css
.double-storey { font-feature-settings: "ss01"; }
.open-four { font-feature-settings: "ss06"; }
.fractions { font-variant-numeric: diagonal-fractions; }
```

The school-subset web fonts in [`web/`](../web/) keep the automatic features plus superscripts and subscripts. For stylistic sets, character variants and small capitals on the web, use the fonts in [`web/full/`](../web/full/).

**Microsoft Word:** *Format → Font → Advanced* has settings for ligatures, number forms and stylistic sets. Word doesn't offer character variants.

**LibreOffice:** add the feature after the font name, for example `Pandai Junior:ss01` or `Pandai Junior:cv43=2`.

**Adobe InDesign and Illustrator:** use the OpenType panel or menu for fractions, superscripts, small caps and stylistic sets.
