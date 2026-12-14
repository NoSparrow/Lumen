#!/bin/bash
# Build signed source packages and upload them to the Launchpad PPA.
#
# Usage:  scripts/build-ppa.sh [series...]        (default: noble)
#         scripts/build-ppa.sh noble resolute
#
# Before running:
#   * commit everything and tag the release:  git tag -s v1.1.0
#   * the e-mail in debian/changelog must match your GPG key used on Launchpad
#   * optional: GPGKEY=<key id> to choose the signing key, PPA=ppa:user/name
#   * DRY_RUN=1 builds and signs but does not upload
#
# Needs: sudo apt install devscripts debhelper dh-python dput gnupg
set -euo pipefail
cd "$(dirname "$0")/.."

PPA=${PPA:-ppa:nosparrow/lumen}
SERIES=("${@:-noble}")
VERSION=$(dpkg-parsechangelog -S Version)
UPSTREAM=${VERSION%-*}
BASE_DIST=$(dpkg-parsechangelog -S Distribution)
OUT=$(realpath ..)
ORIG="$OUT/lumen_${UPSTREAM}.orig.tar.gz"
SIGN=()
[ -n "${GPGKEY:-}" ] && SIGN=(-k"$GPGKEY")

if [ -n "$(git status --porcelain)" ]; then
    echo "Commit or stash your changes first." >&2
    exit 1
fi
if ! git rev-parse -q --verify "refs/tags/v$UPSTREAM" >/dev/null; then
    echo "Tag the release first:  git tag -s v$UPSTREAM -m 'Lumen $UPSTREAM'" >&2
    exit 1
fi

# The upstream tarball is made once from the tag (without debian/) and reused:
# Launchpad rejects a second, different file with the same name.
if [ ! -f "$ORIG" ]; then
    git archive --format=tar --prefix="lumen-$UPSTREAM/" "v$UPSTREAM" -- . ':(exclude)debian' \
        | gzip -n -9 > "$ORIG"
    echo "Created $ORIG"
fi

for series in "${SERIES[@]}"; do
    work=$(mktemp -d)
    git archive --format=tar --prefix="lumen-$UPSTREAM/" HEAD | tar -x -C "$work"
    cp "$ORIG" "$work/"

    version=$VERSION
    if [ "$series" != "$BASE_DIST" ]; then
        version="$VERSION~${series}1"
        sed -i "1s/^lumen ([^)]*) [a-z-]*;/lumen ($version) $series;/" \
            "$work/lumen-$UPSTREAM/debian/changelog"
    fi

    echo "== $series: lumen $version =="
    (cd "$work/lumen-$UPSTREAM" && debuild -S -sa "${SIGN[@]}")

    changes="$work/lumen_${version}_source.changes"
    cp "$work"/lumen_"${version}"* "$OUT"/
    if [ -n "${DRY_RUN:-}" ]; then
        echo "DRY_RUN: not uploading $changes"
    else
        dput "$PPA" "$changes"
    fi
    rm -rf "$work"
done
