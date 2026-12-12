import unittest

from gestures import Stable, classify, fade

# Synthetic upright right hand in pixels (y grows downward), wrist at (0, 0).
THUMB_OUT = [(-30, -25), (-50, -50), (-62, -75), (-72, -100)]
THUMB_IN = [(-30, -25), (-45, -55), (-40, -75), (-10, -80)]
THUMB_SIDE = [(-30, -25), (-50, -50), (-85, -55), (-120, -60)]  # across the fingers
MCPS = {"index": (-30, -95), "middle": (0, -100), "ring": (28, -95), "pinky": (52, -82)}


def hand(*extended, thumb=THUMB_IN):
    points = [(0, 0), *thumb]
    for name, (x, y) in MCPS.items():
        steps = (-45, -70, -95) if name in extended else (-35, -15, 15)
        points += [(x, y), *((x, y + dy) for dy in steps)]
    return points


def move(points, dx):
    return [(x + dx, y) for x, y in points]


def thumbs_down():
    return [(y, -x) for x, y in hand(thumb=THUMB_SIDE)]


def thumbs_up():
    return [(-y, x) for x, y in hand(thumb=THUMB_SIDE)]


def angled_thumbs_down():
    """Knuckles on top, thumb pointing inward and only slightly down, as people hold it."""
    return [
        (-60, 0),
        (-35, 20), (-10, 35), (20, 40), (55, 42),
        (20, -35), (45, -30), (30, -15), (10, -12),
        (15, -58), (42, -62), (25, -42), (5, -35),
        (2, -72), (28, -82), (12, -65), (-5, -55),
        (-18, -80), (5, -98), (-8, -80), (-25, -65),
    ]


def love_hands(gap=0):
    left = [
        (-100, 60),
        (-80, 60), (-55, 55), (-30, 50), (-4, 45),
        (-60, -30), (-40, -45), (-20, -40), (-4, -20),
        (-70, -25), (-50, -30), (-30, -20), (-20, -5),
        (-78, -10), (-60, -10), (-42, -2), (-32, 10),
        (-85, 5), (-70, 8), (-55, 15), (-45, 25),
    ]
    right = [(-x, y) for x, y in left]
    return [move(left, -gap), move(right, gap)]


class ClassifyTest(unittest.TestCase):
    def test_no_hands(self):
        self.assertIsNone(classify([]))

    def test_thumbs_down_is_rain(self):
        self.assertEqual(classify([thumbs_down()]), "rain")

    def test_thumb_angled_inward_is_still_rain(self):
        self.assertEqual(classify([angled_thumbs_down()]), "rain")

    def test_two_separate_thumbs_down_is_rain(self):
        hands = [move(thumbs_down(), -300), move(thumbs_down(), 300)]
        self.assertEqual(classify(hands), "rain")

    def test_index_and_pinky_is_disco(self):
        self.assertEqual(classify([hand("index", "pinky")]), "disco")

    def test_two_handed_heart_is_love(self):
        self.assertEqual(classify(love_hands()), "love")

    def test_heart_shape_with_hands_apart_is_nothing(self):
        self.assertIsNone(classify(love_hands(gap=150)))

    def test_everyday_poses_trigger_nothing(self):
        poses = {
            "thumbs up": thumbs_up(),
            "open palm": hand("index", "middle", "ring", "pinky", thumb=THUMB_OUT),
            "fist": hand(),
            "peace": hand("index", "middle"),
            "pointing": hand("index"),
            "thumb to the side": hand(thumb=THUMB_SIDE),
        }
        for name, pose in poses.items():
            with self.subTest(name):
                self.assertIsNone(classify([pose]))


class StableTest(unittest.TestCase):
    def feed(self, stable, *gestures):
        return [stable.update(g, 0.05) for g in gestures]

    def test_gesture_must_be_held_before_it_counts(self):
        self.assertEqual(self.feed(Stable(), *["rain"] * 5), [None, None, None, "rain", "rain"])

    def test_brief_blip_is_ignored(self):
        self.assertEqual(self.feed(Stable(), None, "disco", "disco", None, None), [None] * 5)

    def test_brief_dropout_keeps_the_current_gesture(self):
        stable = Stable()
        self.feed(stable, *["love"] * 5)
        self.assertEqual(self.feed(stable, None, "rain", "love"), ["love"] * 3)


class FadeTest(unittest.TestCase):
    def test_rises_while_active_and_caps_at_one(self):
        self.assertAlmostEqual(fade(0.0, True, 0.1), 0.5)
        self.assertEqual(fade(0.9, True, 1.0), 1.0)

    def test_falls_over_half_a_second_and_stops_at_zero(self):
        self.assertAlmostEqual(fade(1.0, False, 0.25), 0.5)
        self.assertEqual(fade(0.1, False, 1.0), 0.0)


if __name__ == "__main__":
    unittest.main()
