#!/usr/bin/env python3
"""Build the press chart of the Superintelligence line from data/superintelligence-line.json.

Writes press/takeoff-line.svg (1200x630, for download and reprint) and replaces the block between
<!-- chart:start --> and <!-- chart:end --> in press/index.html with the same chart drawn for the page.
Every number on the chart comes from the JSON file: the latest value of each row, the threshold
named in its threshold text, the count of conditions met and the date of the data set.

Run from the repository root:  python3 tools/press_chart.py
"""
import json
import re
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "superintelligence-line.json"
PAGE = ROOT / "press" / "index.html"
SVG_OUT = ROOT / "press" / "takeoff-line.svg"

# Threshold of each condition, as a number in the unit of the row's value, and the exact words of the
# threshold text it is read from. The script stops if the threshold text no longer contains them.
THRESHOLDS = {
    "Autonomy": (2000, "2,000 hours", "2,000 hours"),
    "Remote work": (90, "90%", "90%"),
    "Research speed-up": (10, "10x", "10x"),
    "Economy": (1000, "$1 trillion", "$1 trillion"),
}
# Short label of the latest value; the number in it is the row's value, formatted below.
LATEST = {
    "Autonomy": lambda v: f"{v:g} hours",
    "Remote work": lambda v: f"{v:g}%",
    "Research speed-up": lambda v: f"{v:g}x",
    "Economy": lambda v: f"${v:g} billion",
}
NOTE = {
    "Autonomy": "task horizon, verifiable tasks",
    "Remote work": "best model, Remote Labor Index",
    "Research speed-up": "at one lab",
    "Economy": "OpenAI and Anthropic, annualised",
}


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')} {d.year}"


def rows():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    out = []
    for r in data["rows"]:
        name = r["condition"]
        limit, words, label = THRESHOLDS[name]
        if words not in r["threshold"]:
            raise SystemExit(f"threshold text of {name} no longer says {words!r}: {r['threshold']!r}")
        value = float(r["value"])
        out.append({
            "name": name,
            "latest": LATEST[name](value),
            "note": NOTE[name],
            "threshold": label,
            "fill": max(0.0, min(1.0, value / limit)),
        })
    return data, out


def bars(items, x, y, width, row_h, label_w, colors, font, size):
    """SVG rows: name and latest value on the left, a track to the threshold on the right."""
    ink, muted, track, accent = colors
    parts = []
    track_x = x + label_w
    track_w = width - label_w
    for i, it in enumerate(items):
        top = y + i * row_h
        fill_w = max(4.0, track_w * it["fill"])
        parts.append(
            f'<text x="{x}" y="{top + size}" font-family="{font}" font-size="{size}" font-weight="600" fill="{ink}">{escape(it["name"])}</text>'
            f'<text x="{x}" y="{top + size * 2.25}" font-family="{font}" font-size="{size * 0.8:g}" fill="{muted}">{escape(it["latest"])}, {escape(it["note"])}</text>'
            f'<rect x="{track_x}" y="{top + size * 0.55:g}" width="{track_w}" height="{size * 0.9:g}" rx="{size * 0.45:g}" fill="{track}"/>'
            f'<rect x="{track_x}" y="{top + size * 0.55:g}" width="{fill_w:.1f}" height="{size * 0.9:g}" rx="{size * 0.45:g}" fill="{accent}"/>'
            f'<text x="{track_x + track_w}" y="{top + size * 2.25}" text-anchor="end" font-family="{font}" font-size="{size * 0.8:g}" fill="{muted}">threshold {escape(it["threshold"])}</text>'
        )
    return "".join(parts)


def press_svg(data, items):
    font = "Instrument Sans, Helvetica, Arial, sans-serif"
    display = "Sofia Sans Condensed, Arial Narrow, Arial, sans-serif"
    met, total = data["conditions_met"], data["conditions_total"]
    when = long_date(data["date_modified"])
    body = bars(items, 72, 262, 1056, 78, 430, ("#14130f", "#6f6a60", "#ebe8e1", "#ff4a1c"), font, 24)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" role="img" '
        f'aria-labelledby="t d"><title id="t">Superintelligence line: {met} of {total} conditions met, data checked {when}</title>'
        f'<desc id="d">Latest reading of each condition against its threshold. Bar length is the latest reading divided by the threshold, linear scale. Data: Takeoff Index, CC BY 4.0.</desc>'
        '<rect width="1200" height="630" fill="#fbfaf7"/>'
        f'<text x="72" y="96" font-family="{font}" font-size="24" fill="#6f6a60">Takeoff Index · Superintelligence line</text>'
        f'<text x="72" y="196" font-family="{display}" font-size="112" font-weight="700" fill="#14130f">{met} of {total}</text>'
        f'<text x="400" y="160" font-family="{font}" font-size="30" font-weight="600" fill="#14130f">conditions met</text>'
        f'<text x="400" y="198" font-family="{font}" font-size="24" fill="#6f6a60">checked {when}; the line is crossed at 3 of 4</text>'
        f"{body}"
        f'<text x="72" y="594" font-family="{font}" font-size="18" fill="#6f6a60">Bar: latest reading divided by threshold, linear. takeoffindex.github.io/data · CC BY 4.0</text>'
        "</svg>\n"
    )


def page_chart(data, items):
    """The same chart as HTML for the page: text at body size, bars in CSS, readable at 375 px."""
    met, total = data["conditions_met"], data["conditions_total"]
    when = long_date(data["date_modified"])
    rows_html = "".join(
        '<li class="bar">'
        f'<div class="bar-head"><b>{escape(it["name"])}</b><span>{escape(it["latest"])}, {escape(it["note"])}</span></div>'
        f'<div class="bar-track" aria-hidden="true"><i style="width:{max(0.6, it["fill"] * 100):.2f}%"></i></div>'
        f'<div class="bar-limit">threshold {escape(it["threshold"])}</div>'
        "</li>"
        for it in items
    )
    return (
        f'<ul class="bars" aria-label="{met} of {total} conditions met, data checked {when}: latest reading of each condition against its threshold">'
        f"{rows_html}</ul>"
    )


def main():
    data, items = rows()
    SVG_OUT.write_text(press_svg(data, items), encoding="utf-8")
    html = PAGE.read_text(encoding="utf-8")
    # The headline and the citation on the page are written out in HTML; they must say what the data says.
    met, total = data["conditions_met"], data["conditions_total"]
    when = long_date(data["date_modified"])
    for words in (f"<b>{met} of {total}</b>", f"checked {when};", f"data checked {when}."):
        if words not in html:
            raise SystemExit(f"press/index.html does not say {words!r}; update it to match {DATA.name}")
    new, n = re.subn(r"(<!-- chart:start -->).*?(<!-- chart:end -->)",
                     lambda m: m.group(1) + page_chart(data, items) + m.group(2), html, flags=re.S)
    if n != 1:
        raise SystemExit("press/index.html needs exactly one chart:start/chart:end block")
    PAGE.write_text(new, encoding="utf-8")
    print(f"wrote {SVG_OUT.relative_to(ROOT)} and the chart in {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
