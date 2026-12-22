#!/usr/bin/env bash
# Package the committed tree only. Use an empty destination for each build.
set -euo pipefail

tag=${1:?Usage: package_release.sh vVERSION DESTINATION}
dest=${2:?Missing destination}
version=$(git show HEAD:package.json | node -p 'JSON.parse(require("fs").readFileSync(0, "utf8")).version')
if [[ ! $version =~ ^[0-9]+\.[0-9]+\.[0-9]+(-rc\.[1-9][0-9]*)?$ || $tag != "v$version" ]]; then
  echo "Tag $tag must match the committed version v$version (stable or release candidate)." >&2
  exit 1
fi

name="circuit2dsp-$version"
mkdir "$dest"
git archive --format=tar.gz --prefix="$name/" HEAD > "$dest/$name.tar.gz"
# ZIP stores local wall time. Match the UTC release runner on every host.
TZ=UTC git archive --format=zip --prefix="$name/" HEAD > "$dest/$name.zip"
git show HEAD:web/monotron.html > "$dest/poc-00.html"
cd "$dest"
sha256sum "$name.tar.gz" "$name.zip" poc-00.html > SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt
