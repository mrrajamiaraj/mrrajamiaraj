"""Shortened outlines must trace the same shape as the originals."""

import json
import re
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
from outlines import compact  # noqa: E402

SIZES = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "q": 4, "z": 0}


def points(path):
    """Every pen position in absolute terms, for absolute or relative commands."""
    x = y = x0 = y0 = 0.0
    found = []
    for letter, rest in re.findall(r"([MLHVCQZmlhvcqz])([^MLHVCQZmlhvcqz]*)", path):
        values = [float(v) for v in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", rest)]
        kind, relative = letter.lower(), letter.islower()
        if kind == "z":
            x, y = x0, y0
        for i in range(0, len(values), SIZES[kind] or 1):
            chunk = values[i:i + SIZES[kind]]
            if kind == "h":
                x = chunk[0] + (x if relative else 0)
            elif kind == "v":
                y = chunk[0] + (y if relative else 0)
            else:
                pairs = [(a + (x if relative else 0), b + (y if relative else 0)) for a, b in zip(chunk[::2], chunk[1::2])]
                found += pairs[:-1]
                x, y = pairs[-1]
            if kind == "m" and i == 0:
                x0, y0 = x, y
            found.append((x, y))
    return found


class Outlines(unittest.TestCase):
    def assertSameShape(self, before):
        after = compact(before)
        old, new = points(before), points(after)
        self.assertEqual(len(old), len(new), before[:60])
        for a, b in zip(old, new):
            self.assertAlmostEqual(a[0], b[0], delta=0.11)
            self.assertAlmostEqual(a[1], b[1], delta=0.11)

    def test_every_letter_keeps_its_shape(self):
        for face in json.loads((TOOLS / "glyphs.json").read_text()).values():
            for _, path in face.values():
                if path:
                    self.assertSameShape(path)

    def test_lines_that_follow_a_move_without_a_command(self):
        # Fonts write straight letters such as "w" and "A" this way.
        self.assertSameShape("M10,20 30,40 50,20ZM5,5 9,9H20V3Z")

    def test_it_is_shorter(self):
        path = "M100.04,200.51C110.22,210.33 120.41,220.07 130.96,230.18L131,231Z"
        self.assertLess(len(compact(path)), len(path))


if __name__ == "__main__":
    unittest.main()
