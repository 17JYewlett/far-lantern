# PyInstaller spec for Far Lantern: a windowed --onedir build (macOS .app, Windows folder).
# Build:  pyinstaller --clean --noconfirm far_lantern.spec   (pyinstaller is a build tool only:
# it is not in requirements.txt; CI installs it, see .github/workflows/build.yml)
import sys
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules

datas = [
    ("assets/fonts", "assets/fonts"),
    ("assets/music", "assets/music"),
    ("game/render/shaders", "game/render/shaders"),
    ("game/content/story/scripts", "game/content/story/scripts"),
]

hiddenimports = [
    # the scenes game/app.py imports by name (SCENES)
    "game.scenes.flight",
    "game.scenes.build",
    "game.scenes.menu",
    "game.scenes.story",
    "game.scenes.story_flow",
    "game.scenes.controls",
] + collect_submodules("game") + collect_submodules("glcontext") + collect_submodules("moderngl")

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=collect_dynamic_libs("pygame"),
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "_pytest", "tkinter", "unittest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Far Lantern",
    debug=False,
    strip=False,
    upx=False,
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Far Lantern")

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Far Lantern.app",
        bundle_identifier="com.farlantern.game",
        info_plist={"NSHighResolutionCapable": True, "CFBundleShortVersionString": "1.0.0"},
    )
