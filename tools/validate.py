"""Checks the profile before it goes live: every SVG is safe and readable, every local link works."""

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_KB = 150
SVG = "{http://www.w3.org/2000/svg}"


def check_svg(path):
    text = path.read_text(encoding="utf-8")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as error:
        return [f"not valid XML: {error}"]
    problems = []
    if root.find(f"{SVG}title") is None or root.find(f"{SVG}desc") is None:
        problems.append("needs a <title> and <desc> for screen readers")
    if "viewBox" not in root.attrib:
        problems.append("needs a viewBox to scale on small screens")
    for tag in ("script", "foreignObject", "image", "use"):
        if root.find(f".//{SVG}{tag}") is not None:
            problems.append(f"<{tag}> does not work, or is not safe, in a README image")
    links = set(re.findall(r"https?://[^\s\"'<)]+", text)) - {"http://www.w3.org/2000/svg"}
    if links:
        problems.append(f"loads or mentions outside addresses: {sorted(links)}")
    if "animation" in text and "prefers-reduced-motion" not in text:
        problems.append("moves, but ignores the reduced-motion setting")
    if len(text) > MAX_KB * 1024:
        problems.append(f"is {len(text) // 1024} KB; the limit is {MAX_KB} KB")
    return problems


def check_readme():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    problems = []
    targets = re.findall(r'(?:src|srcset|href)="([^"]+)"', text) + re.findall(r"\]\(([^)\s]+)\)", text)
    for target in targets:
        if not re.match(r"(https?:|#|mailto:)", target) and not (ROOT / target.split("#")[0]).exists():
            problems.append(f"links to a missing file: {target}")
    for image in re.findall(r"<img[^>]*>", text):
        if not re.search(r'alt="[^"]+"', image):
            problems.append(f"image without alt text: {image[:80]}")
    for light in re.findall(r'src="([^"]+-light\.svg)"', text):
        if light.replace("-light", "-dark") not in text:
            problems.append(f"no dark version for {light}")
    drawn = ET.parse(ROOT / "assets" / "skills-light.svg").getroot().findtext(f"{SVG}desc")
    for area, tools in re.findall(r"^\| ([^|]+) \| ([^|]+) \|$", text, re.M):
        if text.index(f"| {area} |") > text.index("## Skills") and set(area) != {"-"} and area != "Area":
            if f"{area}: {tools}." not in drawn:
                problems.append(f'the skills picture and the text list differ at "{area}"')
    return problems


def main():
    folders = [Path(p) for p in sys.argv[1:]] or [ROOT / "assets"]
    results = {str(f): check_svg(f) for folder in folders for f in sorted(folder.glob("*.svg"))}
    if not results:
        sys.exit(f"No SVG files in {', '.join(map(str, folders))}")
    results["README.md"] = check_readme()
    for name, problems in results.items():
        for problem in problems:
            print(f"{name}: {problem}")
    if any(results.values()):
        sys.exit(1)
    print(f"{len(results)} files checked, no problems.")


if __name__ == "__main__":
    main()
