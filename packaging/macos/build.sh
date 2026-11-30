#!/bin/bash
# Build Deskflow.app and install it to ~/Applications.
# Works outside the repo, so cloud-synced folders don't break code signing.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
WORK="$HOME/Library/Caches/deskflow-build"
VENV="$WORK/venv"
DEST="$HOME/Applications"

mkdir -p "$WORK" "$DEST"
[ -x "$VENV/bin/python" ] || "${PYTHON:-python3}" -m venv "$VENV"
"$VENV/bin/python" -m pip install -q --disable-pip-version-check -r "$ROOT/requirements.txt" pyinstaller

export DESKFLOW_ICNS="$WORK/Deskflow.icns"
"$VENV/bin/python" "$HERE/make_icns.py" "$DESKFLOW_ICNS"
"$VENV/bin/python" -m PyInstaller --noconfirm --clean --log-level WARN \
  --workpath "$WORK/build" --distpath "$WORK/dist" "$HERE/Deskflow.spec"

if pgrep -f "$DEST/Deskflow.app/Contents/MacOS/Deskflow" >/dev/null; then
  echo "Deskflow is running. Quit it from the menu bar, then run this again." >&2
  exit 1
fi
rm -rf "$DEST/Deskflow.app"
ditto "$WORK/dist/Deskflow.app" "$DEST/Deskflow.app"
codesign --verify --deep --strict "$DEST/Deskflow.app"
echo "Installed $DEST/Deskflow.app"
