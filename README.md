# Boss BR-1600 .VR8 converter in Python

Boss BR-1600 .VR8 to .WAV converter, packaged as a small macOS (Apple Silicon) app.

## Usage

1. Open **BR1600 Converter.app**.
2. Click **File…** to pick a single `.VR8` file, or **Folder…** to convert every `.VR8` file in a folder (any case of the extension works). Tick **Include subfolders** to also convert files in folders inside it.
3. Click **OK** (or press Return). Each `.wav` file is written next to its original, e.g. `TAKE001.VR8` → `TAKE001.wav`.
4. A "Conversion successful" message appears, the field clears, and you can convert more.
5. Click **Cancel** (or press Esc) to quit.

Output format: 16-bit mono PCM, 44.1 kHz. If a `.wav` already exists you'll be asked before it's overwritten; for a folder you can overwrite them all, skip the existing ones, or stop. If some files in a folder fail, the rest are still converted and the failures are listed at the end.

## Building the app

Requirements: Homebrew Python 3.14 with Tk.

```sh
brew install python@3.14 python-tk@3.14
./build_app.sh
cp -R "dist/BR1600 Converter.app" /Applications/
```

The build script creates a local `.venv`, installs PyInstaller, and produces a standalone app in `dist/`. Python does not need to be installed on a Mac you copy the app to.

You can also run it without building: `/opt/homebrew/bin/python3.14 convert.py`

![Screenshot_21](https://user-images.githubusercontent.com/2189038/180068555-f7d65dc7-01e9-4e4e-a327-bdf0d8f169cb.png)
