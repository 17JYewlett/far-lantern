# Far Lantern

## How to run

You need Python 3.12 and a computer whose graphics support OpenGL 3.3.

### macOS and Linux

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

### Windows

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Playing the packaged build

The packaged build needs no Python, only graphics that support OpenGL 3.3.
Download the zip for your computer.

### macOS (Apple silicon)

1. Unzip `Far-Lantern-macOS-arm64.zip` to get `Far Lantern.app`.
2. Open it. The first time, macOS stops it, because the app is not signed.
3. Open System Settings, then Privacy & Security. Scroll down to Security
   and click Open Anyway beside Far Lantern, then confirm. It opens.

Or, in Terminal, in the folder that holds the app:

```bash
xattr -dr com.apple.quarantine "Far Lantern.app"
```

### Windows

1. Unzip `Far-Lantern-Windows-x64.zip`. Keep the `Far Lantern` folder
   together: `Far Lantern.exe` needs the `_internal` folder beside it.
2. Run `Far Lantern.exe`. If Windows SmartScreen says it protected your PC,
   click More info, then Run anyway.
