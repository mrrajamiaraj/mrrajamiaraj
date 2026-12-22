"""The cards are drawn from made-up numbers here; nothing in this file is published."""

import datetime
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import generate  # noqa: E402
import validate  # noqa: E402


def sample(active_every=5, stars=0, languages=(("TypeScript", 600), ("Python", 300), ("HTML", 5000))):
    names, day, weeks, count = list(generate.LEVELS), datetime.date(2025, 12, 21), [], 0
    for w in range(53):
        days = []
        for r in range(7):
            level = (w + r) % 5 if active_every and (w * 7 + r) % active_every == 0 else 0
            count += level
            days.append({"date": str(day), "contributionCount": level, "contributionLevel": names[level], "weekday": r})
            day += datetime.timedelta(1)
        weeks.append({"contributionDays": days})
    edges = [{"size": size, "node": {"name": name}} for name, size in languages]
    return {
        "contributionsCollection": {"contributionCalendar": {"totalContributions": count, "weeks": weeks}},
        "pullRequests": {"totalCount": 12},
        "repositories": {"totalCount": 3, "nodes": [{"stargazerCount": stars, "languages": {"edges": edges}}]},
    }


class Cards(unittest.TestCase):
    def check(self, svg):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "card.svg"
            path.write_text(svg, encoding="utf-8")
            self.assertEqual(validate.check_svg(path), [])

    def test_both_cards_are_valid_in_both_themes(self):
        for theme in generate.THEMES.values():
            for small in (False, True):
                self.check(generate.draw_stats(sample(), theme, small))
                self.check(generate.draw_snake(sample(), theme, small))

    def test_empty_account_still_draws(self):
        user = sample(active_every=0, languages=())
        self.check(generate.draw_stats(user, generate.THEMES["dark"]))
        self.check(generate.draw_snake(user, generate.THEMES["dark"]))

    def test_same_data_gives_the_same_file(self):
        # Otherwise the workflow would commit every day for no reason.
        for draw in (generate.draw_stats, generate.draw_snake):
            self.assertEqual(draw(sample(), generate.THEMES["dark"]), draw(sample(), generate.THEMES["dark"]))

    def test_phone_cards_keep_every_label_inside_the_frame(self):
        user = sample(stars=1234, languages=[(name, 10) for name in ("Jupyter Notebook", "TypeScript", "PLpgSQL", "JavaScript", "C++", "C")])
        svg = generate.draw_stats(user, generate.THEMES["dark"], small=True)
        width, height = map(float, re.search(r'viewBox="0 0 (\S+) (\S+)"', svg).groups())
        for x, y, size, glyphs in re.findall(r'translate\((\S+) (\S+)\) scale\((\S+)\)">(.*?)</g>', svg):
            start = max([float(v) for v in re.findall(r"translate\((\d+)\)", glyphs)] or [0])
            self.assertLess(float(x) + (start + 600) * float(size), width)
            self.assertLess(float(y), height)

    def test_phone_calendar_covers_the_last_26_weeks(self):
        user = sample(active_every=1)
        recent = user["contributionsCollection"]["contributionCalendar"]["weeks"][-26:]
        active = sum(d["contributionLevel"] != "NONE" for w in recent for d in w["contributionDays"])
        self.assertEqual(generate.draw_snake(user, generate.THEMES["dark"], small=True).count("@keyframes e"), active)

    def test_markup_is_left_out_of_the_language_shares(self):
        shares = dict(generate.language_shares(sample()))
        self.assertEqual({name: round(share, 3) for name, share in shares.items()}, {"TypeScript": 0.667, "Python": 0.333})

    def test_shares_beyond_the_top_five_become_other(self):
        shares = generate.language_shares(sample(languages=[(f"L{i}", 10) for i in range(8)]))
        self.assertEqual(shares[-1][0], "Other")
        self.assertAlmostEqual(sum(share for _, share in shares), 1)

    def test_stars_appear_only_when_there_are_some(self):
        self.assertNotIn("stars", generate.draw_stats(sample(), generate.THEMES["dark"]))
        self.assertIn("7 stars received", generate.draw_stats(sample(stars=7), generate.THEMES["dark"]))

    def test_every_active_day_is_drawn_and_eaten_once(self):
        user = sample()
        active = sum(d["contributionLevel"] != "NONE" for w in
                     user["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"])
        svg = generate.draw_snake(user, generate.THEMES["dark"])
        self.assertEqual(svg.count("@keyframes e"), active)
        ET.fromstring(svg)


if __name__ == "__main__":
    unittest.main()
