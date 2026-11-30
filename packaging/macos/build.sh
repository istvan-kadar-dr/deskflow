#!/bin/bash
# Build Deskflow.app.
#   build.sh            install it to ~/Applications
#   build.sh --dmg DIR  write DIR/Deskflow-<version>-macOS-<arch>.dmg instead
# Works outside the repo, so cloud-synced folders don't break code signing.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
WORK="$HOME/Library/Caches/deskflow-build"
VENV="$WORK/venv"
DEST="$HOME/Applications"

DMG_DIR=""
if [ "${1:-}" = "--dmg" ]; then
  mkdir -p "${2:?--dmg needs a folder}"
  DMG_DIR="$(cd "$2" && pwd)"
fi

mkdir -p "$WORK"
[ -x "$VENV/bin/python" ] || "${PYTHON:-python3}" -m venv "$VENV"
"$VENV/bin/python" -m pip install -q --disable-pip-version-check -r "$ROOT/requirements.txt" pyinstaller

export DESKFLOW_VERSION
DESKFLOW_VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/deskflow/__init__.py")"
export DESKFLOW_ICNS="$WORK/Deskflow.icns"
"$VENV/bin/python" "$HERE/make_icns.py" "$DESKFLOW_ICNS"
"$VENV/bin/python" -m PyInstaller --noconfirm --clean --log-level WARN \
  --workpath "$WORK/build" --distpath "$WORK/dist" "$HERE/Deskflow.spec"
APP="$WORK/dist/Deskflow.app"
codesign --verify --deep --strict "$APP"
"$APP/Contents/MacOS/Deskflow" --self-test

if [ -n "$DMG_DIR" ]; then
  STAGE="$WORK/dmg"
  DMG="$DMG_DIR/Deskflow-$DESKFLOW_VERSION-macOS-$(uname -m).dmg"
  rm -rf "$STAGE"
  mkdir -p "$STAGE"
  ditto "$APP" "$STAGE/Deskflow.app"
  cp "$ROOT/LICENSE" "$STAGE/LICENSE.txt"
  ln -s /Applications "$STAGE/Applications"
  hdiutil create -quiet -ov -volname Deskflow -format UDZO -srcfolder "$STAGE" "$DMG"
  echo "Built $DMG"
  exit 0
fi

if pgrep -f "$DEST/Deskflow.app/Contents/MacOS/Deskflow" >/dev/null; then
  echo "Deskflow is running. Quit it from the menu bar, then run this again." >&2
  exit 1
fi
mkdir -p "$DEST"
rm -rf "$DEST/Deskflow.app"
ditto "$APP" "$DEST/Deskflow.app"
echo "Installed $DEST/Deskflow.app"
