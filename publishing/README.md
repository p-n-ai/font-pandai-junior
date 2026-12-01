# Publishing drafts

Draft package files for registries outside this repository. Nothing here is used by the build, and nothing here has been submitted.

| File | For | Where it goes |
| --- | --- | --- |
| `homebrew-font-pandai-junior.rb` | Homebrew Cask | A pull request to [Homebrew/homebrew-cask](https://github.com/Homebrew/homebrew-cask), as `Casks/font/font-p/font-pandai-junior.rb` |
| `aur/PKGBUILD` | Arch Linux AUR | A new AUR package, `ttf-pandai-junior` |
| `fontsource-metadata.json` | Fontsource | Values for `bunx fontsource create` in a fork of [fontsource/font-files](https://github.com/fontsource/font-files) |

Tags use three-part numbers and the ZIP uses the font version: tag `v1.0.0` holds `PandaiJunior-1.000.zip`. In the Homebrew file, `version` is the tag number (so its update check, which reads the latest release tag, matches), and the font version is written out in the ZIP name and the font paths. In the AUR file, `pkgver` is the font version and `_tag` is the tag number.

The Homebrew and AUR files hold the SHA-256 of the release ZIP. It must be the sum of the ZIP attached to the GitHub release: after `tools/make_release_zip.sh`, copy the sum it prints for `PandaiJunior-<version>.zip` into both files, and attach that same ZIP to the release.

The text for font catalogues is in [`documentation/DESCRIPTION.en_us.md`](../documentation/DESCRIPTION.en_us.md).
