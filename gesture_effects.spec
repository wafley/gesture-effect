# PyInstaller build, the same file for Windows, Linux and macOS.
import sys

from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = collect_all("mediapipe")
datas += [("hand_landmarker.task", ".")]

analysis = Analysis(["gesture_effects.py"], datas=datas, binaries=binaries, hiddenimports=hiddenimports)
exe = EXE(PYZ(analysis.pure), analysis.scripts, exclude_binaries=True, name="GestureEffects", console=False)
folder = COLLECT(exe, analysis.binaries, analysis.datas, name="GestureEffects")

if sys.platform == "darwin":
    app = BUNDLE(
        folder,
        name="GestureEffects.app",
        bundle_identifier="io.github.gestureeffect",
        # macOS blocks camera access without this text.
        info_plist={"NSCameraUsageDescription": "Gesture Effects reads your hand gestures from the camera."},
    )
