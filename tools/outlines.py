"""Shortens SVG outlines, so the artwork stays small."""

import re


def compact(commands):
    """The same outline in relative steps, which takes about a third less space."""
    out, last, x, y, x0, y0 = [], "", 0.0, 0.0, 0.0, 0.0

    def number(value):
        text = f"{value:.1f}".rstrip("0").rstrip(".")
        text = "0" if text in ("-0", "") else text
        return text.replace("0.", ".", 1) if text.startswith(("0.", "-0.")) else text

    tokens = []
    for letter, rest in re.findall(r"([MLHVCQZ])([^MLHVCQZ]*)", commands):
        values = [float(v) for v in re.findall(r"-?[\d.]+", rest)]
        size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Q": 4, "Z": 0}[letter]
        tokens.append((letter, values[:size]))
        # More numbers than one command needs means the command repeats; after a move, as lines.
        for i in range(size, len(values), size or 1):
            tokens.append(("L" if letter == "M" else letter, values[i:i + size]))

    for letter, values in tokens:
        if letter == "Z":
            out.append("z")
            last, x, y = "z", x0, y0
            continue
        across = {"H": [True], "V": [False]}.get(letter, [True, False])
        steps = [number(v - (x if across[i % len(across)] else y)) for i, v in enumerate(values)]
        # Follow the rounded pen, not the exact one, so rounding never adds up along a glyph.
        for is_x, step in zip(across, steps[-len(across):]):
            if is_x:
                x = round(x + float(step), 1)
            else:
                y = round(y + float(step), 1)
        if letter == "M":
            x0, y0 = x, y
        joined = "".join(s if i == 0 or s[0] == "-" else f" {s}" for i, s in enumerate(steps))
        name = letter.lower()
        out.append(("" if joined[0] == "-" else " ") + joined if name == last != "m" else name + joined)
        last = name
    return "".join(out)
