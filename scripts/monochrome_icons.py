"""
Monochrome dashboard-icons SVGs so CSS `color` controls them.

- Strips <defs>, <linearGradient>, <radialGradient> blocks
- Replaces every fill="..." and stroke="..." with currentColor
- Rewrites inline style "fill:#xxx" / "stroke:#xxx" to currentColor
"""
import re
from pathlib import Path

ICONS_DIR = Path(__file__).resolve().parent.parent / "app" / "static" / "icons"

DEF_BLOCK = re.compile(r"<defs\b[^>]*>.*?</defs>", re.DOTALL | re.IGNORECASE)
GRAD_BLOCK = re.compile(
    r"<(linearGradient|radialGradient)\b[^>]*>.*?</\1>",
    re.DOTALL | re.IGNORECASE,
)
FILL_ATTR = re.compile(r'\bfill="[^"]*"')
STROKE_ATTR = re.compile(r'\bstroke="[^"]*"')
STYLE_FILL = re.compile(r"fill\s*:\s*[^;}\"']+")
STYLE_STROKE = re.compile(r"stroke\s*:\s*[^;}\"']+")


CIRCLE_BG = re.compile(r"<circle\b[^/]*cx=\"512\"[^/]*cy=\"512\"[^/]*r=\"496\"[^/]*/>")


def monochrome(svg: str) -> str:
    svg = DEF_BLOCK.sub("", svg)
    svg = GRAD_BLOCK.sub("", svg)
    svg = FILL_ATTR.sub('fill="currentColor"', svg)
    svg = STROKE_ATTR.sub('stroke="currentColor"', svg)
    svg = STYLE_FILL.sub("fill:currentColor", svg)
    svg = STYLE_STROKE.sub("stroke:currentColor", svg)
    return svg


def monochrome_qbittorrent(svg: str) -> str:
    """qBit has a full-size background circle behind the qB glyph.
    Drop it so the letters read on transparent bg."""
    svg = monochrome(svg)
    svg = CIRCLE_BG.sub("", svg)
    return svg


SPECIAL = {
    "qbittorrent": monochrome_qbittorrent,
}


def main():
    for svg_path in sorted(ICONS_DIR.glob("*.svg")):
        if svg_path.name.endswith(".mono.svg"):
            continue
        original = svg_path.read_text(encoding="utf-8")
        processor = SPECIAL.get(svg_path.stem, monochrome)
        out = processor(original)
        target = svg_path.with_suffix(".mono.svg")
        target.write_text(out, encoding="utf-8")
        print(f"{svg_path.name} -> {target.name}")


if __name__ == "__main__":
    main()
