#!/bin/sh
# Make the release ZIPs in dist/ from the built fonts.
#
#   tools/make_release_zip.sh
#
# dist/PandaiJunior-<version>.zip          for the GitHub release: fonts, web
#                                          fonts, documentation, licence files
# dist/PandaiJunior-<version>-catalog.zip  for font catalogues: the ten text
#                                          TTFs, licence files, sample images
set -eu
cd "$(dirname "$0")/.."
VERSION=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' tools/build_pandai_junior.py)
[ -n "$VERSION" ] || { echo "could not read VERSION" >&2; exit 1; }
NAME="PandaiJunior-$VERSION"
DOCS="README.md FONTLOG.txt OFL.txt OFL-FAQ.txt AUTHORS.txt CONTRIBUTORS.txt CHANGELOG.md"

rm -rf "dist/$NAME" "dist/$NAME-catalog" "dist/$NAME.zip" "dist/$NAME-catalog.zip"
mkdir -p "dist/$NAME" "dist/$NAME-catalog"

cp -R fonts web documentation $DOCS "dist/$NAME/"

cp fonts/ttf/PandaiJunior-*.ttf README.md FONTLOG.txt OFL.txt AUTHORS.txt CONTRIBUTORS.txt "dist/$NAME-catalog/"
cp documentation/assets/images/PandaiJunior-sample.png \
   documentation/assets/images/PandaiJunior-catalog-2400x1600.png "dist/$NAME-catalog/"

find dist -name .DS_Store -delete
(cd dist && zip -qrX "$NAME.zip" "$NAME" && zip -qrX "$NAME-catalog.zip" "$NAME-catalog")
rm -rf "dist/$NAME" "dist/$NAME-catalog"
shasum -a 256 "dist/$NAME.zip" "dist/$NAME-catalog.zip"
