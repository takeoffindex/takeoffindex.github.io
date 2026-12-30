#!/usr/bin/env python3
"""Build the press chart of the Superintelligence line from data/superintelligence-line.json.

Writes press/takeoff-line.svg (1200x630, for download and reprint), renders it to press/takeoff-line.png
(tools/press_png.cjs, site fonts) and stamps the PNG with the sha256 of that SVG, and replaces the block between
<!-- chart:start --> and <!-- chart:end --> in press/index.html with the same chart drawn for the page.
It stops with an error when the page says a different count or date anywhere (headline, meta description,
og:image:alt, JSON-LD caption, citation) or when the PNG was not rendered from the current SVG.
Every number on the chart comes from the JSON file: the latest value of each row, the threshold
named in its threshold text, the count of conditions met and the date of the data set.

Run from the repository root:  python3 tools/press_chart.py
Check only, without rendering (fails if anything is stale):  python3 tools/press_chart.py --check
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import zlib
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "superintelligence-line.json"
PAGE = ROOT / "press" / "index.html"
SVG_OUT = ROOT / "press" / "takeoff-line.svg"
PNG_OUT = ROOT / "press" / "takeoff-line.png"
PNG_KEY = b"svg-sha256"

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


def png_stamp(path, value):
    """Add or replace a tEXt chunk PNG_KEY=value right before IEND."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    out, pos = [data[:8]], 8
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos:pos + 12 + length]
        pos += 12 + length
        if kind == b"tEXt" and chunk[8:8 + length].split(b"\0", 1)[0] == PNG_KEY:
            continue
        if kind == b"IEND":
            body = PNG_KEY + b"\0" + value.encode()
            out.append(struct.pack(">I", len(body)) + b"tEXt" + body + struct.pack(">I", zlib.crc32(b"tEXt" + body)))
        out.append(chunk)
    path.write_bytes(b"".join(out))


def png_stamped(path):
    data = path.read_bytes() if path.exists() else b""
    pos = 8
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        if data[pos + 4:pos + 8] == b"tEXt":
            key, _, val = data[pos + 8:pos + 8 + length].partition(b"\0")
            if key == PNG_KEY:
                return val.decode()
        pos += 12 + length
    return None


def check_page(html, data):
    """Every place on the page that states the count of conditions or the check date must match the data."""
    met, total = data["conditions_met"], data["conditions_total"]
    when = long_date(data["date_modified"])
    places = {
        "headline": r"<b>(\d+) of (\d+)</b>",
        "meta description": r'name="description" content="[^"]*?(\d+) of (\d+) Superintelligence line conditions met',
        "og:image:alt": r'property="og:image:alt" content="Superintelligence line: (\d+) of (\d+) conditions met',
        "JSON-LD caption": r'"caption": "Superintelligence line: (\d+) of (\d+) conditions met',
    }
    errors = []
    for name, rx in places.items():
        m = re.search(rx, html)
        if not m:
            errors.append(f"{name}: not found")
        elif (int(m.group(1)), int(m.group(2))) != (met, total):
            errors.append(f"{name} says {m.group(1)} of {m.group(2)}, data says {met} of {total}")
    # any other "N of M" on the page is the rule of the line (crossed at 3 of 4) or the count itself
    for m in re.finditer(r"(\d+)(?:\s|&nbsp;)of(?:\s|&nbsp;)(\d+)", html):
        pair = (int(m.group(1)), int(m.group(2)))
        if pair not in ((met, total), (3, 4)) and pair[1] == total:
            errors.append(f"page says {m.group(0)!r}, data says {met} of {total}")
    for words in (f"checked {when};", f"data checked {when}.", f"conditions met, data checked {when}\""):
        if words not in html:
            errors.append(f"date: page does not say {words!r}")
    dates = set(re.findall(r"checked (\d{1,2} [A-Z][a-z]{2} \d{4})", html))
    if dates - {when}:
        errors.append(f"page has other check dates {sorted(dates - {when})}, data says {when}")
    if errors:
        raise SystemExit("press/index.html does not match " + DATA.name + ":\n  " + "\n  ".join(errors))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify only, write nothing, do not render")
    a = ap.parse_args()
    data, items = rows()
    svg = press_svg(data, items)
    html = PAGE.read_text(encoding="utf-8")
    new, n = re.subn(r"(<!-- chart:start -->).*?(<!-- chart:end -->)",
                     lambda m: m.group(1) + page_chart(data, items) + m.group(2), html, flags=re.S)
    if n != 1:
        raise SystemExit("press/index.html needs exactly one chart:start/chart:end block")
    check_page(new, data)
    sha = hashlib.sha256(svg.encode("utf-8")).hexdigest()
    if a.check:
        stale = [p.name for p, want in ((SVG_OUT, svg), (PAGE, new)) if p.read_text(encoding="utf-8") != want]
        if png_stamped(PNG_OUT) != sha:
            stale.append(PNG_OUT.name)
        if stale:
            raise SystemExit("stale, run python3 tools/press_chart.py: " + ", ".join(stale))
        print("press files match the data")
        return
    SVG_OUT.write_text(svg, encoding="utf-8")
    PAGE.write_text(new, encoding="utf-8")
    if png_stamped(PNG_OUT) != sha:
        subprocess.run(["node", str(ROOT / "tools" / "press_png.cjs"), str(SVG_OUT), str(PNG_OUT)], check=True)
        png_stamp(PNG_OUT, sha)
    if png_stamped(PNG_OUT) != sha:
        raise SystemExit("press/takeoff-line.png was not rendered from the current SVG")
    print(f"wrote {SVG_OUT.relative_to(ROOT)}, {PNG_OUT.relative_to(ROOT)} and the chart in {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
