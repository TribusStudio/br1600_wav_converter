#!/bin/zsh
# Builds "BR1600 Converter.app" (Apple Silicon) into ./dist using PyInstaller.
# Requires Homebrew Python 3.14 with Tk:  brew install python@3.14 python-tk@3.14
set -euo pipefail
cd "$(dirname "$0")"

PY=/opt/homebrew/bin/python3.14
"$PY" -c "import tkinter" || { echo "Tk missing: run 'brew install python-tk@3.14'"; exit 1; }

[[ -d .venv ]] || "$PY" -m venv .venv
.venv/bin/pip install --quiet --upgrade pip pyinstaller

.venv/bin/pyinstaller --noconfirm --clean --windowed \
  --name "BR1600 Converter" \
  --target-arch arm64 \
  --osx-bundle-identifier studio.tribus.br1600converter \
  convert.py

echo
echo "Built: dist/BR1600 Converter.app"
echo "Install: cp -R \"dist/BR1600 Converter.app\" /Applications/"
