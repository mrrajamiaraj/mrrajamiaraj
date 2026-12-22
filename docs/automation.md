# How this profile keeps itself up to date

| Workflow | When | What it does |
|---|---|---|
| [Update cards](../.github/workflows/update-cards.yml) | Daily at 01:17 Dhaka time, and when the generator changes | Asks GitHub's API for public activity, redraws the stats and snake, and saves them on the `output` branch if they changed |
| [Check](../.github/workflows/check.yml) | Every change, and on Mondays | Checks the images, tests the generator, checks Markdown style and looks for broken links |
| Dependabot | Monthly | Suggests updates for the actions used above |

## Good to know

- **The cards are commits by a bot, on a separate branch.** They do not count as your contributions and do not fill the history of `main`.
- **Only public data is shown.** The repository list is limited to public repositories. The yearly total also includes private contributions if you turn that on in your GitHub settings, as a number only.
- **If GitHub's API fails**, the job tries three times and then stops. The last good cards stay on the page.
- **GitHub pauses scheduled workflows** in a public repository after 60 days without activity. Open the Actions tab and enable them again.

## Common changes

| To | Do this |
|---|---|
| Update the cards now | Actions tab, **Update cards**, **Run workflow** |
| Change how often they update | Edit the `cron` line in `update-cards.yml` |
| Stop a workflow | Actions tab, choose it, open the **…** menu, **Disable workflow** |
| Change colours | Edit `THEMES` in `tools/generate.py` (cards) and `tools/build_assets.py` (banner) |
| Change the skills | Edit `SKILLS` in `tools/build_assets.py`, redraw as below, and change the text list in `README.md` to match |
| Change the rotating lines or banner text | Edit `tools/build_assets.py`, run it as described at the top of the file, and commit the new `assets/` |

## Files

- `assets/` holds the drawings that do not change by themselves, each in a dark and a light version. Names with `-small` are for screens up to 640 pixels wide
- `tools/glyphs.json` holds letter outlines, so the daily job needs no fonts and no packages

The lettering uses Bricolage Grotesque and JetBrains Mono, both under the SIL Open Font License 1.1.
