# PyInstaller: `pyinstaller packaging/TapNest.spec` (build-mac.sh bunu çağırır)
from pathlib import Path

root = Path(SPECPATH).parent

a = Analysis(
    [str(root / "packaging" / "entry.py")],
    pathex=[str(root)],
    datas=[(str(root / "tapnest" / "web"), "tapnest/web")],
    hiddenimports=["pynput.keyboard._darwin", "pynput.mouse._darwin", "rumps", "webview"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="TapNest", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="TapNest")
app = BUNDLE(
    coll,
    name="TapNest.app",
    icon=str(root / "build" / "TapNest.icns"),
    bundle_identifier="com.tapnest.app",
    info_plist={
        "CFBundleName": "TapNest",
        "CFBundleDisplayName": "TapNest",
        "CFBundleShortVersionString": "0.2.0",
        "LSUIElement": True,  # Dock'ta görünmez, yalnız menü çubuğunda durur
        "NSHighResolutionCapable": True,
    },
)
