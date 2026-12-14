#!/bin/sh
# Build lumen_<version>_all.deb for local testing; the files land in the
# directory above the repository.
#
# Needs: sudo apt install build-essential debhelper dh-python devscripts lintian
set -e
cd "$(dirname "$0")/.."

VERSION=$(dpkg-parsechangelog -S Version)
DEB="../lumen_${VERSION}_all.deb"

dpkg-buildpackage -us -uc -b
debian/rules clean >/dev/null 2>&1 || true

echo
echo "== lintian =="
lintian -I "$DEB" || true

echo
echo "== contents =="
dpkg-deb --contents "$DEB"

echo
echo "Install / test:  sudo apt install $(realpath "$DEB")"
echo "Remove:          sudo apt purge lumen"
