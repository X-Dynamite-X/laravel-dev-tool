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

if [[ -d "$ROOT_DIR/php" ]]; then
  cp -r "$ROOT_DIR/php" "$STAGE_DIR/"
fi
if [[ -f "$ROOT_DIR/LICENSE" ]]; then
  cp "$ROOT_DIR/LICENSE" "$STAGE_DIR/"
fi
find "$STAGE_DIR" -type d -name "__pycache__" -exec rm -rf {} +

( cd "$WORK_DIR" && tar -czf "$TARBALL" "$PKG_DIR_NAME" )
( cd "$DIST_DIR" && sha256sum "$(basename "$TARBALL")" ) > "$SHA_FILE"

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

# macOS / Windows: the desktop app (no Linux CLI) as a zip, embedded in a
# self-contained installer per OS, like the Linux one above.
DESKTOP_ZIP="$DIST_DIR/${PKG_DIR_NAME}-desktop.zip"
( cd "$ROOT_DIR" && python3 - "$DESKTOP_ZIP" "$PKG_DIR_NAME" <<'PY'
import io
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
    for name in ("VERSION", "requirements.txt", "README.USER.md", "LICENSE"):
        if os.path.isfile(name):
            archive.write(name, os.path.join(prefix, name))
    # Shortcut icon (Windows) and app bundle icon (macOS), when Pillow is available.
    try:
        from PIL import Image
    except ImportError:
        print("Pillow not found: the Windows / macOS installers will use the default icon.")
    else:
        image = Image.open("assets/laravel-dev.png").convert("RGBA")
        for ext, options in (("ico", {"sizes": [(s, s) for s in (16, 24, 32, 48, 64, 128, 256)]}), ("icns", {})):
            buffer = io.BytesIO()
            image.save(buffer, format=ext.upper(), **options)
            archive.writestr(os.path.join(prefix, "assets", f"laravel-dev.{ext}"), buffer.getvalue())
PY
)
DESKTOP_SHA="$(sha256sum "$DESKTOP_ZIP" | awk '{print $1}')"

build_desktop_installer() {
  local template="$1" output="$2"
  sed \
    -e "s#__VERSION__#$VERSION#g" \
    -e "s#__CHECKSUM__#$DESKTOP_SHA#g" \
    -e "s#__PKG_DIR_NAME__#$PKG_DIR_NAME#g" \
    "$template" > "$output"
  base64 -w 0 "$DESKTOP_ZIP" >> "$output"
  echo >> "$output"
}

WINDOWS_INSTALLER="$DIST_DIR/${PKG_DIR_NAME}-installer-windows.cmd"
MACOS_INSTALLER="$DIST_DIR/${PKG_DIR_NAME}-installer-macos.command"
build_desktop_installer "$ROOT_DIR/release/installer-windows.cmd" "$WINDOWS_INSTALLER"
sed -i 's/$/\r/' "$WINDOWS_INSTALLER"  # cmd.exe wants CRLF line endings
build_desktop_installer "$ROOT_DIR/release/installer-macos.command" "$MACOS_INSTALLER"
chmod +x "$MACOS_INSTALLER"

mkdir -p "$PUBLIC_RELEASE_DIR"
rm -f "$PUBLIC_RELEASE_DIR/laravel-dev-desktop.zip"
cp "$WINDOWS_INSTALLER" "$PUBLIC_RELEASE_DIR/laravel-dev-installer-windows.cmd"
cp "$MACOS_INSTALLER" "$PUBLIC_RELEASE_DIR/laravel-dev-installer-macos.command"
cp "$INSTALLER" "$PUBLIC_RELEASE_DIR/laravel-dev-installer.sh"
cp "$INSTALLER" "$PUBLIC_RELEASE_DIR/${APP_NAME}-${VERSION}-installer.sh"
cp "$TARBALL" "$PUBLIC_RELEASE_DIR/laravel-dev-tool.tar.gz"
cp "$SHA_FILE" "$PUBLIC_RELEASE_DIR/${APP_NAME}-${VERSION}.tar.gz.sha256"
cp "$ROOT_DIR/README.USER.md" "$PUBLIC_RELEASE_DIR/INSTALL.md"
if [[ -f "$ROOT_DIR/LICENSE" ]]; then
  cp "$ROOT_DIR/LICENSE" "$PUBLIC_RELEASE_DIR/LICENSE"
fi

# The public README is the project's own, without the developer section, next to its pictures.
for readme in README.md README.ar.md; do
  sed -e '/<!-- developers:start -->/,/<!-- developers:end -->/d' -e 's#docs/images/#images/#g' \
    "$ROOT_DIR/$readme" > "$PUBLIC_RELEASE_DIR/$readme"
done
mkdir -p "$PUBLIC_RELEASE_DIR/images"
cp "$ROOT_DIR"/docs/images/*.png "$PUBLIC_RELEASE_DIR/images/"

echo "Built: $TARBALL"
echo "Built: $SHA_FILE"
echo "Built: $INSTALLER"
echo "Built: $WINDOWS_INSTALLER"
echo "Built: $MACOS_INSTALLER"
echo "Built: $ROOT_INSTALLER"
echo "Synced public release assets into: $PUBLIC_RELEASE_DIR"
echo "Run installer:"
echo "  ./laravel-dev-installer.sh"
