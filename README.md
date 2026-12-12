# Gesture Effects

Show a hand gesture to your webcam and get a live effect.

| Gesture | Effect |
| --- | --- |
| Thumbs down | Rain |
| Heart made with both hands | Rising hearts |
| Rock sign (index and pinky up) | Disco lights |

Press `s` to show or hide the hand skeleton and `q` to quit.

Camera frames are processed on your computer. Nothing is saved or sent anywhere.

## Download

Get the file for your system from the latest release, then unpack it.

| System | File | Start |
| --- | --- | --- |
| Windows 10/11 (64-bit) | `GestureEffects-windows-x64.zip` | Run `GestureEffects.exe` |
| Linux (64-bit, glibc 2.35+) | `GestureEffects-linux-x64.tar.gz` | Run `./GestureEffects` |
| macOS on Apple Silicon | `GestureEffects-macos-arm64.zip` | Open `GestureEffects.app` |

The apps are not code-signed, so your system warns you the first time:

- **Windows:** choose *More info*, then *Run anyway*.
- **macOS:** open the app once, then go to *System Settings > Privacy & Security* and choose
  *Open Anyway*. Allow camera access when asked, then open the app again.

On Linux, the app needs the system's OpenGL ES libraries. If it does not start on Debian or
Ubuntu, run `sudo apt install libegl1 libgles2`.

Intel Macs are not supported.

## Another camera

If the wrong camera opens, start the app from a terminal with `--camera 1`.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv run gesture_effects.py                              # run from source
uv run python -m unittest discover tests               # test the gesture rules
uv run --group build pyinstaller gesture_effects.spec  # build into dist/
```

To publish a release, push a tag such as `v0.1.0`.
