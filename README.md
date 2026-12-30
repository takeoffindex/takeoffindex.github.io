# takeoffindex.github.io

Website of Takeoff Index: an open-method index of how fast AI is taking off, measured against the pace of 2025, with every forecast scored in public.

- `index.html`: what we publish, method, forecast rules, superintelligence line, sourcing and corrections.
- `about.html`: who runs the project and how to reach us.
- `method/`: the method, forecast rules, sourcing and corrections on their own page.
- `data/`: published numbers as CSV and JSON, with a schema.org Dataset description.
- `press/`: page for the press: the main number, the chart (PNG 1200x630 and SVG), files, how to cite, licence.
- `tools/press_chart.py`: rebuilds the press chart from `data/superintelligence-line.json`: `press/takeoff-line.svg`, `press/takeoff-line.png` (rendered by `tools/press_png.cjs` with the site fonts and stamped with the SVG's sha256) and the chart in `press/index.html`. It stops with an error if the page states another count of conditions or check date anywhere (headline, meta description, og:image:alt, JSON-LD caption, citation). Run `python3 tools/press_chart.py` after every data change; `--check` only verifies. Needs Node with the `playwright` package (`NODE_PATH`) and a Chromium (`PLAYWRIGHT_CHROMIUM`).
- `LICENSE-DATA`: licence of the data and charts (CC BY 4.0 for our compilation, thresholds and charts; source rows keep their terms).
- `assets/`: stylesheet, mark and logo.
- `robots.txt`, `sitemap.xml`, `og.png`: search and link-preview files.
- `google31937e1ad62f4e8b.html`: Google Search Console ownership file. Never delete or edit it.
- `BingSiteAuth.xml`: Bing Webmaster Tools ownership file. Never delete or edit it.
- `1a5407e3a191c1f54674fcbda1ac1432.txt`: IndexNow key for Bing and other IndexNow engines. Never delete or edit it.

Static site, no build step. Served by GitHub Pages at https://takeoffindex.github.io.

Run by Dmitrii Voroshilov. Contact: @takeoffindex on Threads.

Data: Epoch AI (CC BY 4.0) and METR reports. The index itself is published after an independent review of the method; code and data snapshots will live in this organisation.
