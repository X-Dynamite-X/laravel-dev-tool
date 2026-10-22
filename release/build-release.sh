#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="$ROOT_DIR/dist"
VERSION="${1:-$(cat "$ROOT_DIR/VERSION")}"
APP_NAME="laravel-dev"
PKG_DIR_NAME="${APP_NAME}-${VERSION}"
TARBALL="$DIST_DIR/${PKG_DIR_NAME}.tar.gz"
SHA_FILE="$TARBALL.sha256"
INSTALLER="$DIST_DIR/${PKG_DIR_NAME}-installer.sh"
ROOT_INSTALLER="$ROOT_DIR/laravel-dev-installer.sh"
PUBLIC_RELEASE_DIR="$ROOT_DIR/github-release"

mkdir -p "$DIST_DIR"

WORK_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$WORK_DIR"
}
trap cleanup EXIT

STAGE_DIR="$WORK_DIR/$PKG_DIR_NAME"
mkdir -p "$STAGE_DIR"

cp -r \
  "$ROOT_DIR/bin" \
  "$ROOT_DIR/config" \
  "$ROOT_DIR/core" \
  "$ROOT_DIR/ui" \
  "$ROOT_DIR/assets" \
  "$ROOT_DIR/install.sh" \
  "$ROOT_DIR/uninstall.sh" \
  "$ROOT_DIR/VERSION" \
  "$STAGE_DIR/"

( cd "$WORK_DIR" && tar -czf "$TARBALL" "$PKG_DIR_NAME" )
sha256sum "$TARBALL" > "$SHA_FILE"

CHECKSUM="$(awk '{print $1}' "$SHA_FILE")"

cat > "$INSTALLER" <<'INSTALLER_EOF'
#!/usr/bin/env bash
set -euo pipefail

APP_NAME="__APP_NAME__"
VERSION="__VERSION__"
EXPECTED_SHA256="__CHECKSUM__"

if [[ ${EUID:-$UID} -eq 0 ]]; then
  echo "Please run as regular user (installer will use sudo when needed)."
  exit 1
fi

if ! command -v sudo >/dev/null 2>&1; then
  echo "sudo is required."
  exit 1
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

PAYLOAD_TGZ="$TMP_DIR/payload.tgz"
awk '/^__PAYLOAD_BELOW__$/ {found=1; next} found {print}' "$0" | base64 -d > "$PAYLOAD_TGZ"

ACTUAL_SHA256="$(sha256sum "$PAYLOAD_TGZ" | awk '{print $1}')"
if [[ "$ACTUAL_SHA256" != "$EXPECTED_SHA256" ]]; then
  echo "Checksum verification failed. Installer may be corrupted or modified."
  exit 1
fi

EXTRACT_DIR="$TMP_DIR/extracted"
mkdir -p "$EXTRACT_DIR"
tar -xzf "$PAYLOAD_TGZ" -C "$EXTRACT_DIR"

SRC_DIR="$EXTRACT_DIR/__PKG_DIR_NAME__"
if [[ ! -d "$SRC_DIR" ]]; then
  echo "Invalid payload content."
  exit 1
fi

cd "$SRC_DIR"
chmod +x install.sh
./install.sh

echo "Installed $APP_NAME v$VERSION successfully."
echo "Run: laravel-dev app"
exit 0

__PAYLOAD_BELOW__
INSTALLER_EOF

sed -i \
  -e "s#__APP_NAME__#$APP_NAME#g" \
  -e "s#__VERSION__#$VERSION#g" \
  -e "s#__CHECKSUM__#$CHECKSUM#g" \
  -e "s#__PKG_DIR_NAME__#$PKG_DIR_NAME#g" \
  "$INSTALLER"

base64 -w 0 "$TARBALL" >> "$INSTALLER"
echo >> "$INSTALLER"
chmod +x "$INSTALLER"
cp "$INSTALLER" "$ROOT_INSTALLER"
chmod +x "$ROOT_INSTALLER"

# macOS / Windows: a zip with just the desktop app (no Linux CLI): unzip and
# run start-macos.command or start-windows.bat.
DESKTOP_ZIP="$DIST_DIR/${PKG_DIR_NAME}-desktop.zip"
( cd "$ROOT_DIR" && python3 - "$DESKTOP_ZIP" "$PKG_DIR_NAME" <<'PY'
import os
import sys
import zipfile

out, prefix = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
    for root in ("ui", "assets"):
        for folder, _, files in os.walk(root):
            if "__pycache__" in folder:
                continue
            for name in files:
                path = os.path.join(folder, name)
                info = zipfile.ZipInfo.from_file(path, os.path.join(prefix, path))
                with open(path, "rb") as handle:
                    archive.writestr(info, handle.read(), zipfile.ZIP_DEFLATED)
    for name in ("VERSION", "requirements.txt", "start-windows.bat", "start-macos.command", "README.USER.md"):
        archive.write(name, os.path.join(prefix, name))
PY
)

mkdir -p "$PUBLIC_RELEASE_DIR"
cp "$DESKTOP_ZIP" "$PUBLIC_RELEASE_DIR/laravel-dev-desktop.zip"
cp "$INSTALLER" "$PUBLIC_RELEASE_DIR/laravel-dev-installer.sh"
cp "$INSTALLER" "$PUBLIC_RELEASE_DIR/${APP_NAME}-${VERSION}-installer.sh"
cp "$TARBALL" "$PUBLIC_RELEASE_DIR/laravel-dev-tool.tar.gz"
cp "$SHA_FILE" "$PUBLIC_RELEASE_DIR/${APP_NAME}-${VERSION}.tar.gz.sha256"

echo "Built: $TARBALL"
echo "Built: $SHA_FILE"
echo "Built: $INSTALLER"
echo "Built: $DESKTOP_ZIP (macOS / Windows)"
echo "Built: $ROOT_INSTALLER"
echo "Synced public release assets into: $PUBLIC_RELEASE_DIR"
echo "Run installer:"
echo "  ./laravel-dev-installer.sh"
