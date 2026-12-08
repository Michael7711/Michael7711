"""Render the signed-out GitHub contribution calendar with a decorative name sweep."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
import re

USER = "Michael7711"
ROOT = Path(__file__).resolve().parents[1]
FONT = {
    "M": ("10001", "11011", "10101", "10001", "10001"),
    "I": ("111", "010", "010", "010", "111"),
    "C": ("0111", "1000", "1000", "1000", "0111"),
    "H": ("1001", "1001", "1111", "1001", "1001"),
    "A": ("0110", "1001", "1111", "1001", "1001"),
    "E": ("1111", "1000", "1110", "1000", "1111"),
    "L": ("1000", "1000", "1000", "1000", "1111"),
}

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in ("td", "rect") or not a.get("data-date") or not a.get("data-level"):
            return
        if not re.fullmatch(r"[0-4]", a["data-level"]):
            return
        day = date.fromisoformat(a["data-date"])
        level = int(a["data-level"])
        if day in self.days and self.days[day] != level:
            raise ValueError("Conflicting contribution levels")
        self.days[day] = level

def fetch_days():
    # No credentials: never retrieve private contribution details.
    req = Request(f"https://github.com/users/{USER}/contributions",
                  headers={"User-Agent": "PublicContributionCalendar/1.0",
                           "Accept": "text/html"})
    with urlopen(req, timeout=30) as response:
        html = response.read(4_000_000).decode("utf-8")
    parser = Calendar()
    parser.feed(html)
    days = parser.days
    if not 350 <= len(days) <= 371:
        raise ValueError(f"Unexpected calendar length: {len(days)}; keeping previous image")
    start, end = min(days), max(days)
    if (end - start).days + 1 != len(days):
        raise ValueError("Calendar has missing dates")
    if abs((date.today() - end).days) > 7:
        raise ValueError("Calendar is stale")
    return days

def render(days, dark):
    palette = (("#26312b", "#385843", "#507c56", "#79a87a", "#acd2a9")
               if dark else ("#ebefe8", "#c9ddc5", "#95bd95", "#528364", "#285640"))
    ink = "#eeeede" if dark else "#222720"
    name = "#eeeede" if dark else "#222720"
    outline = "#191e1b" if dark else "#f6f3eb"
    first, last = min(days), max(days)
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    weeks = (last - sunday).days // 7 + 1
    step, cell = 13, 10
    width = weeks * step
    height = 7 * step - 3
    margin, top = 9, 28
    name_pixels = []
    col = 0
    for char in "MICHAEL":
        rows = FONT[char]
        for y, row in enumerate(rows):
            for x, bit in enumerate(row):
                if bit == "1":
                    name_pixels.append(f'<rect x="{(col+x)*step}" y="{(y+1)*step}" width="{cell}" height="{cell}" rx="2"/>')
        col += len(rows[0]) + 1
    name_width = col * step
    span = name_width + width
    total_width = width + margin * 2
    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_width} {top+height+21}" role="img" aria-labelledby="title desc">',
        '<title id="title">Michael Cheung — public GitHub contribution calendar</title>',
        '<desc id="desc">Actual public contribution levels, with a decorative pixel-letter animation spelling MICHAEL. Animation is not contribution data.</desc>',
        '<style>',
        f'@keyframes sweep {{0%,8%{{transform:translateX(-{name_width}px)}} 86%,100%{{transform:translateX({width}px)}}}}',
        f'.name {{animation:sweep 19s steps({span//step},end) infinite;transform:translateX(-{name_width}px)}}',
        '@media (prefers-reduced-motion:reduce){.name{display:none}}',
        '</style>',
        f'<defs><clipPath id="grid"><rect width="{width}" height="{height}"/></clipPath></defs>',
        f'<g transform="translate({margin} {top})">',
    ]
    months = set()
    for day, level in sorted(days.items()):
        offset = (day - sunday).days
        x, y = offset // 7 * step, offset % 7 * step
        if day.day <= 7 and day.month not in months:
            months.add(day.month)
            pieces.append(f'<text x="{x}" y="-10" font-family="system-ui,sans-serif" font-size="10" fill="{ink}">{day:%b}</text>')
        pieces.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{palette[level]}"/>')
    pieces.extend([
        '<g clip-path="url(#grid)">',
        f'<g class="name" fill="{name}" stroke="{outline}" stroke-width="1.2">',
        *name_pixels, '</g></g></g>',
        f'<text x="{margin}" y="{top+height+15}" font-family="system-ui,sans-serif" font-size="10" fill="{ink}">Public activity · decorative animation</text>',
        '</svg>',
    ])
    return "\n".join(pieces) + "\n"

def main():
    days = fetch_days()
    images = {theme: render(days, theme == "dark") for theme in ("light", "dark")}
    # Generate both before replacing either. Failed fetching leaves the old assets intact.
    for theme, svg in images.items():
        (ROOT / "assets" / f"contributions-{theme}.svg").write_text(svg, encoding="utf-8")
    readme = ROOT / "README.md"
    old = readme.read_text(encoding="utf-8")
    new = old.replace("https://ghchart.xqsit94.in/dark:acd2a9/Michael7711",
                      "assets/contributions-dark.svg").replace(
                      "https://ghchart.xqsit94.in/light:285640/Michael7711",
                      "assets/contributions-light.svg")
    if new != old:
        readme.write_text(new, encoding="utf-8")

if __name__ == "__main__":
    main()
