"""Webcam gesture effects: thumbs down = rain, two-hand heart = love, rock = disco."""

import argparse
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from gestures import Stable, classify, fade

TITLE = "Gesture Effects (q = quit, s = skeleton)"
MODEL = Path(__file__).with_name("hand_landmarker.task")
CHAINS = ((0, 1, 2, 3, 4), (0, 5, 6, 7, 8), (5, 9, 10, 11, 12),
          (9, 13, 14, 15, 16), (13, 17, 18, 19, 20), (0, 17))
CAPTIONS = {
    None: "Show a gesture: thumbs down / love / rock",
    "rain": "Thumbs down -> RAIN",
    "love": "Love -> LOVE",
    "disco": "Rock -> DISCO",
}


def blend(frame, layer, alpha):
    cv2.addWeighted(layer, alpha, frame, 1 - alpha, 0, dst=frame)


def draw_text(frame, text, origin, scale=0.8):
    for color, thickness in (((0, 0, 0), 5), ((255, 255, 255), 2)):
        cv2.putText(frame, text, origin, cv2.FONT_HERSHEY_DUPLEX, scale, color, thickness, cv2.LINE_AA)


class Rain:
    def __init__(self, width, height):
        self.size = np.array([width, height], dtype=float)
        self.pos = np.random.rand(250, 2) * self.size
        self.speed = np.random.uniform(0.9, 1.5, 250) * height

    def reset(self):
        pass

    def draw(self, frame, level, dt):
        self.pos += np.column_stack((-0.1 * self.speed, self.speed)) * dt
        self.pos %= self.size
        layer = cv2.addWeighted(frame, 0.7, np.full_like(frame, (90, 60, 40)), 0.3, 0)
        for (x, y), speed in zip(self.pos, self.speed):
            end = (int(x - 0.004 * speed), int(y + 0.04 * speed))
            cv2.line(layer, (int(x), int(y)), end, (255, 225, 200), 2, cv2.LINE_AA)
        blend(frame, layer, level)


class Hearts:
    """Hearts rise from the bottom edge and pile up while the gesture is held."""

    LIMIT, PER_SECOND = 220, 90
    COLORS = ((147, 20, 255), (180, 105, 255), (203, 150, 255), (110, 40, 230))
    _T = np.linspace(0, 2 * np.pi, 40)
    SHAPE = np.column_stack((
        16 * np.sin(_T) ** 3,
        -(13 * np.cos(_T) - 5 * np.cos(2 * _T) - 2 * np.cos(3 * _T) - np.cos(4 * _T)),
    )) / 16

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.reset()

    def reset(self):
        self.hearts, self.due = [], 0.0

    def draw(self, frame, level, dt):
        self.due += self.PER_SECOND * dt
        while self.due >= 1:
            self.due -= 1
            if len(self.hearts) < self.LIMIT:
                size = self.height * np.random.uniform(0.03, 0.07)
                pile = 0.3 * self.height * len(self.hearts) / self.LIMIT
                rest = self.height - np.random.rand() * pile
                x = np.random.rand() * self.width
                color = self.COLORS[np.random.randint(len(self.COLORS))]
                self.hearts.append([x, self.height + size, rest, size, color])
        layer = cv2.addWeighted(frame, 0.85, np.full_like(frame, (190, 130, 255)), 0.15, 0)
        for heart in self.hearts:
            x, y, rest, size, color = heart
            heart[1] = y = max(rest, y - 0.8 * self.height * dt)
            points = (self.SHAPE * size + (x, y)).astype(np.int32)
            cv2.fillPoly(layer, [points], color, cv2.LINE_AA)
        blend(frame, layer, level)


class Disco:
    COLORS = ((255, 0, 255), (0, 255, 255), (0, 255, 0), (255, 255, 0), (80, 80, 255), (255, 120, 0))

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.time = 0.0

    def reset(self):
        pass

    def draw(self, frame, level, dt):
        self.time += dt
        w, h = self.width, self.height
        for i, color in enumerate(self.COLORS):
            top = w * (i + 0.5) / len(self.COLORS)
            swing = top + 0.3 * w * np.sin(self.time * (1.2 + 0.2 * i) + i)
            beam = np.array([(top, 0), (swing - 0.08 * w, h), (swing + 0.08 * w, h)], np.int32)
            layer = frame.copy()
            cv2.fillConvexPoly(layer, beam, color, cv2.LINE_AA)
            blend(frame, layer, 0.35 * level)

        layer = frame.copy()
        rng = np.random.default_rng(int(self.time * 8))
        for x, y in rng.random((40, 2)) * (w, h):
            cv2.circle(layer, (int(x), int(y)), 3, (255, 255, 255), -1, cv2.LINE_AA)
        center, radius = (w // 2, int(0.13 * h)), int(0.08 * h)
        cv2.line(layer, (center[0], 0), center, (200, 200, 200), 2)
        cv2.circle(layer, center, radius, (110, 110, 110), -1, cv2.LINE_AA)
        tile = max(2, radius // 4)
        for dx in range(-radius, radius, tile):
            for dy in range(-radius, radius, tile):
                if np.hypot(dx + tile / 2, dy + tile / 2) < radius - tile / 2:
                    corner = (center[0] + dx, center[1] + dy)
                    cv2.rectangle(layer, corner, (corner[0] + tile - 2, corner[1] + tile - 2),
                                  (int(rng.integers(130, 256)),) * 3, -1)
        blend(frame, layer, level)


def make_effects(width, height):
    return {"rain": Rain(width, height), "love": Hearts(width, height), "disco": Disco(width, height)}


def make_landmarker():
    return vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=MODEL.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
    ))


def find_hands(landmarker, frame, timestamp_ms):
    """Return each detected hand as 21 (x, y) pixel points."""
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    height, width = frame.shape[:2]
    result = landmarker.detect_for_video(image, timestamp_ms)
    return [[(p.x * width, p.y * height) for p in hand] for hand in result.hand_landmarks]


def draw_skeleton(frame, hand):
    points = np.array(hand, np.int32)
    cv2.polylines(frame, [points[list(chain)] for chain in CHAINS], False, (0, 255, 0), 2, cv2.LINE_AA)
    for x, y in points:
        cv2.circle(frame, (int(x), int(y)), 4, (0, 0, 255), -1, cv2.LINE_AA)


def fail(message):
    """Show the error in a window too: packaged builds have no console."""
    print(message, file=sys.stderr)
    screen = np.zeros((200, 900, 3), np.uint8)
    draw_text(screen, message, (20, 80), 0.7)
    draw_text(screen, "Press any key to close.", (20, 140), 0.6)
    cv2.imshow(TITLE, screen)
    # Poll so that closing the window also ends the process.
    while cv2.waitKey(100) == -1 and cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) >= 1:
        pass
    sys.exit(1)


def selftest():
    """Load the model and render every effect without a camera (used by CI)."""
    frame = np.zeros((480, 640, 3), np.uint8)
    with make_landmarker() as landmarker:
        find_hands(landmarker, frame, 0)
    for name, effect in make_effects(640, 480).items():
        canvas = frame.copy()
        effect.draw(canvas, 1.0, 0.5)
        if not canvas.any():
            sys.exit(f"selftest: effect {name!r} drew nothing")
    print("selftest ok")


def run(camera):
    capture = cv2.VideoCapture(camera)
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    ok, frame = capture.read()
    if not ok:
        fail(f"Cannot read camera {camera}. Check that it is connected and allowed, or try --camera 1.")

    height, width = frame.shape[:2]
    effects = make_effects(width, height)
    levels = dict.fromkeys(effects, 0.0)
    skeleton, previous, timestamp = True, time.monotonic(), 0
    stable = Stable()

    with make_landmarker() as landmarker:
        while ok:
            frame = cv2.flip(frame, 1)
            now = time.monotonic()
            dt, previous = min(now - previous, 0.1), now
            timestamp = max(timestamp + 1, int(now * 1000))
            hands = find_hands(landmarker, frame, timestamp)
            gesture = stable.update(classify(hands), dt)

            for name, effect in effects.items():
                levels[name] = fade(levels[name], name == gesture, dt)
                if levels[name]:
                    effect.draw(frame, levels[name], dt)
                else:
                    effect.reset()
            if skeleton:
                for hand in hands:
                    draw_skeleton(frame, hand)
            draw_text(frame, CAPTIONS[gesture], (20, height - 24), height / 600)

            cv2.imshow(TITLE, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == ord("s"):
                skeleton = not skeleton
            ok, frame = capture.read()
        else:
            fail("The camera stopped sending frames.")

    capture.release()
    cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0, help="camera index (default: 0)")
    parser.add_argument("--selftest", action="store_true", help="check the build without a camera")
    args = parser.parse_args()
    if args.selftest:
        selftest()
    else:
        run(args.camera)


if __name__ == "__main__":
    main()
