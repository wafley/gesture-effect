"""Gesture classification on MediaPipe hand landmarks (21 pixel points per hand)."""

from math import dist

WRIST, THUMB_MCP, THUMB_IP, THUMB_TIP, MIDDLE_MCP, PINKY_MCP = 0, 2, 3, 4, 9, 17
MCPS = (5, 9, 13, 17)
FINGERS = {"index": (6, 8), "middle": (10, 12), "ring": (14, 16), "pinky": (18, 20)}  # pip, tip
FADE_IN, FADE_OUT = 0.2, 0.5  # seconds


def _size(hand):
    return dist(hand[WRIST], hand[MIDDLE_MCP])


def _extended(hand):
    """Return the set of extended fingers, independent of hand rotation."""
    up = {
        name
        for name, (pip, tip) in FINGERS.items()
        if dist(hand[tip], hand[WRIST]) > 1.1 * dist(hand[pip], hand[WRIST])
    }
    if dist(hand[THUMB_TIP], hand[PINKY_MCP]) > 1.05 * dist(hand[THUMB_IP], hand[PINKY_MCP]):
        up.add("thumb")
    return up


def _thumbs_down(hand):
    # People hold it with the thumb angled inward, so test how far the tip hangs
    # below the knuckles rather than how steeply the thumb points down.
    tip_y = hand[THUMB_TIP][1]
    return (
        _extended(hand) == {"thumb"}
        and tip_y >= hand[THUMB_MCP][1]
        and tip_y - max(hand[i][1] for i in MCPS) > 0.3 * _size(hand)
    )


def _heart(a, b):
    size = (_size(a) + _size(b)) / 2
    index_y = (a[8][1] + b[8][1]) / 2
    thumb_y = (a[THUMB_TIP][1] + b[THUMB_TIP][1]) / 2
    return (
        dist(a[8], b[8]) < 0.7 * size
        and dist(a[THUMB_TIP], b[THUMB_TIP]) < 0.7 * size
        and thumb_y - index_y > 0.4 * size
        and dist(a[WRIST], b[WRIST]) > size  # rules out one hand detected twice
    )


def classify(hands):
    """Return "love", "rain", "disco" or None."""
    if len(hands) == 2 and _heart(*hands):
        return "love"
    if any(_thumbs_down(h) for h in hands):
        return "rain"
    if any(_extended(h) - {"thumb"} == {"index", "pinky"} for h in hands):
        return "disco"
    return None


class Stable:
    """Accept a new gesture, or its absence, only after it has lasted HOLD seconds."""

    HOLD = 0.15

    def __init__(self):
        self.current = self.candidate = None
        self.held = 0.0

    def update(self, gesture, dt):
        if gesture != self.candidate:
            self.candidate, self.held = gesture, 0.0
        else:
            self.held += dt
        if self.held >= self.HOLD - 1e-9:
            self.current = self.candidate
        return self.current


def fade(level, active, dt):
    """Move an effect's intensity (0..1) toward on or off."""
    return min(1.0, level + dt / FADE_IN) if active else max(0.0, level - dt / FADE_OUT)
