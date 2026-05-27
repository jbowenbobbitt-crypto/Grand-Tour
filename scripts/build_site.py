#!/usr/bin/env python3
"""Generate static HTML pages for the Art is Power Grand Tour site."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "site-data.json"
IMAGE_MAP_FILE = ROOT / "data" / "page-images.json"
IMAGE_DIR = ROOT / "images"
EXTRACT_SCRIPT = ROOT / "scripts" / "extract_pdf_images.py"

SECTIONS = [
    ("history", "History"),
    ("interpretation", "Interpretation/Analysis"),
    ("grand-tour", "Notes on Original Grand Tour"),
]

NAV_ITEMS = [
    ("Home", "index.html", "home"),
    ("Florence", "regions/florence.html", "florence"),
    ("Venice", "regions/venice.html", "venice"),
    ("Naples", "regions/naples.html", "naples"),
    ("Rome", "regions/rome.html", "rome"),
    ("Misc.", "regions/misc.html", "misc"),
    ("Gallery", "gallery/index.html", "gallery"),
]


def site_base() -> str:
    """Optional subpath prefix, e.g. SITE_BASE=my-repo for GitHub Pages project sites."""
    base = os.environ.get("SITE_BASE", "").strip().strip("/")
    return f"/{base}" if base else ""


def url(path: str) -> str:
    path = path.lstrip("/")
    base = site_base()
    return f"{base}/{path}" if base else f"/{path}"


def image_page_number(filename: str) -> int | None:
    match = re.search(r"page-(\d+)-", filename)
    return int(match.group(1)) if match else None


def image_slug(filename: str) -> str:
    return Path(filename).stem


def assign_images(regions: list, page_map: dict) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for region in regions:
        for loc in region["locations"]:
            start, end = loc["pdfPages"]
            files: list[str] = []
            for page in range(start, end + 1):
                for name in page_map.get(str(page), []):
                    if name not in files:
                        files.append(name)
            result[loc["id"]] = files
    return result


def build_registry(regions: list, location_images: dict[str, list[str]]) -> dict[str, dict]:
    lookup = {
        loc["id"]: (region, loc)
        for region in regions
        for loc in region["locations"]
    }
    registry: dict[str, dict] = {}
    for loc_id, files in location_images.items():
        region, loc = lookup[loc_id]
        for filename in files:
            registry[filename] = {
                "filename": filename,
                "slug": image_slug(filename),
                "regionId": region["id"],
                "regionName": region["name"],
                "locationId": loc["id"],
                "locationName": loc["name"],
                "pdfPage": image_page_number(filename),
            }
    return registry


def nav_html(current: str | None) -> str:
    links = []
    for label, path, key in NAV_ITEMS:
        attr = ' aria-current="page"' if current == key else ""
        links.append(f'<a href="{url(path)}"{attr}>{escape(label)}</a>')
    return "\n      ".join(links)


def breadcrumb_html(items: list[tuple[str, str | None]]) -> str:
    parts = []
    for label, path in items:
        if path:
            parts.append(f'<li><a href="{url(path)}">{escape(label)}</a></li>')
        else:
            parts.append(f'<li aria-current="page">{escape(label)}</li>')
    return f'<nav class="breadcrumb" aria-label="Breadcrumb"><ol>{"".join(parts)}</ol></nav>'


def gallery_html(images: list[str], registry: dict[str, dict]) -> str:
    if not images:
        return (
            '<p class="empty-note">No photographs were embedded for this location '
            "in the source document.</p>"
        )

    items = []
    for filename in images:
        meta = registry[filename]
        alt = (
            f'{meta["locationName"]} — photograph from PDF page {meta["pdfPage"]}'
        )
        items.append(
            f'<li><a href="{url(f"gallery/{meta["slug"]}.html")}">'
            f'<img src="{url(f"images/{filename}")}" alt="{escape(alt)}" loading="lazy" width="400" height="300">'
            f'<span class="photo-caption">{escape(meta["locationName"])} · Page {meta["pdfPage"]}</span>'
            f"</a></li>"
        )
    return f'<ul class="photo-gallery">{"".join(items)}</ul>'


def page_html(
    *,
    title: str,
    nav_current: str | None,
    breadcrumbs: list[tuple[str, str | None]],
    content: str,
    footer: str,
) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{escape(title)} | Art is Power</title>
  <link rel="stylesheet" href="{url("css/renaissance.css")}">
</head>
<body>
  <div class="skyline" aria-hidden="true"></div>
  <div class="data-veil" aria-hidden="true"></div>
  <div class="colonnade" aria-hidden="true"></div>
  <a class="skip-link" href="#main">Skip to main content</a>
  <header class="site-header">
    <div class="header-pediment" aria-hidden="true"><span class="pediment-tympanum"></span></div>
    <div class="triumphal-arch" aria-hidden="true">
      <span class="arch-pier arch-pier-left"></span>
      <span class="arch-vault"><span class="arch-keystone"></span></span>
      <span class="arch-pier arch-pier-right"></span>
    </div>
    <div class="header-frieze" aria-hidden="true"></div>
    <p class="site-title"><a href="{url("index.html")}">Art is Power</a></p>
    <p class="site-subtitle">Impressions from the Grand Tour</p>
    <nav class="site-nav" aria-label="Primary">
      {nav_html(nav_current)}
    </nav>
    <div class="header-dentils" aria-hidden="true"></div>
  </header>
  <div class="page-wrap">
    <div class="forum-column forum-column-left" aria-hidden="true"></div>
    <div class="forum-column forum-column-right" aria-hidden="true"></div>
    {breadcrumb_html(breadcrumbs)}
    <main id="main" class="content-panel">
      <div class="entablature entablature-top" aria-hidden="true"></div>
{content}
      <div class="mosaic-border" aria-hidden="true"></div>
    </main>
    <footer class="site-footer">
      <div class="footer-architrave" aria-hidden="true"></div>
      <p class="footer-inscription">{escape(footer)}</p>
    </footer>
  </div>
</body>
</html>
"""


def write_page(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def section_body(text: str) -> str:
    if text.strip():
        return f"<p>{escape(text.strip())}</p>"
    return '<p class="empty-note">No text was provided for this section in the source document.</p>'


def generate(data: dict, page_map: dict) -> int:
    footer = data["footer"]
    regions = data["regions"]
    location_images = assign_images(regions, page_map["pages"])
    registry = build_registry(regions, location_images)
    count = 0

    region_cards = "".join(
        f'<li class="card"><a href="{url(f"regions/{region["id"]}.html")}">'
        f'<h2 class="card-title">{escape(region["name"])}</h2>'
        f'<p class="card-desc">{len(region["locations"])} location{"s" if len(region["locations"]) != 1 else ""} on the Grand Tour</p>'
        f"</a></li>"
        for region in regions
    )

    write_page(
        ROOT / "index.html",
        page_html(
            title="Home",
            nav_current="home",
            breadcrumbs=[("Home", None)],
            content=f"""
      <h1>Art is Power</h1>
      <p class="lead">{escape(data["subtitle"])}</p>
      <p class="lead">A cybernetic Grand Tour through an eternal Italy — classical monuments reborn as luminous data-cathedrals, where imperial symmetry meets holographic memory.</p>
      <p>Traverse Florentine gates, Venetian pavilions, Neapolitan forums, and Roman ruins preserved within an uninterrupted civilization of stone, gold leaf, and living circuitry.</p>
      <h2>Regions</h2>
      <ul class="card-grid">{region_cards}</ul>
      <h2>Photograph Archive</h2>
      <p><a href="{url("gallery/index.html")}">Browse all {len(registry)} photographs</a> with region and location identifiers.</p>
""",
            footer=footer,
        ),
    )
    count += 1

    for region in regions:
        loc_cards = "".join(
            f'<li class="card"><a href="{url(f"locations/{region["id"]}/{loc["id"]}.html")}">'
            f'<h2 class="card-title">{escape(loc["name"])}</h2>'
            f'<p class="card-desc">{len(location_images[loc["id"]])} photographs · 3 sections</p>'
            f"</a></li>"
            for loc in region["locations"]
        )
        write_page(
            ROOT / "regions" / f"{region['id']}.html",
            page_html(
                title=region["name"],
                nav_current=region["id"],
                breadcrumbs=[("Home", "index.html"), (region["name"], None)],
                content=f"""
      <h1>{escape(region["name"])}</h1>
      <p>Explore the sites visited in {escape(region["name"])} during the Grand Tour.</p>
      <ul class="card-grid">{loc_cards}</ul>
""",
                footer=footer,
            ),
        )
        count += 1

        for loc in region["locations"]:
            loc_path = f"locations/{region['id']}/{loc['id']}.html"
            images = location_images[loc["id"]]
            section_links = "".join(
                f'<li><a href="{url(f"sections/{region["id"]}/{loc["id"]}/{key}.html")}">'
                f"{escape(label)}</a></li>"
                for key, label in SECTIONS
            )

            write_page(
                ROOT / loc_path,
                page_html(
                    title=loc["name"],
                    nav_current=region["id"],
                    breadcrumbs=[
                        ("Home", "index.html"),
                        (region["name"], f"regions/{region['id']}.html"),
                        (loc["name"], None),
                    ],
                    content=f"""
      <h1>{escape(loc["name"])}</h1>
      <p><strong>Region:</strong> <a href="{url(f"regions/{region["id"]}.html")}">{escape(region["name"])}</a></p>
      <h2>Sections</h2>
      <ul class="section-links">{section_links}</ul>
      <h2>Photographs</h2>
      {gallery_html(images, registry)}
""",
                    footer=footer,
                ),
            )
            count += 1

            for key, label in SECTIONS:
                write_page(
                    ROOT / "sections" / region["id"] / loc["id"] / f"{key}.html",
                    page_html(
                        title=f"{loc['name']} — {label}",
                        nav_current=region["id"],
                        breadcrumbs=[
                            ("Home", "index.html"),
                            (region["name"], f"regions/{region['id']}.html"),
                            (loc["name"], loc_path),
                            (label, None),
                        ],
                        content=f"""
      <h1>{escape(label)}</h1>
      <p><strong>Location:</strong> <a href="{url(loc_path)}">{escape(loc["name"])}</a></p>
      <p><strong>Region:</strong> <a href="{url(f"regions/{region["id"]}.html")}">{escape(region["name"])}</a></p>
      {section_body(loc["sections"].get(key, ""))}
      <h2>Photographs for {escape(loc["name"])}</h2>
      {gallery_html(images, registry)}
""",
                        footer=footer,
                    ),
                )
                count += 1

    gallery_cards = "".join(
        f'<li class="card card-photo"><a href="{url(f"gallery/{meta["slug"]}.html")}">'
        f'<img class="card-thumb" src="{url(f"images/{filename}")}" alt="{escape(meta["locationName"])}" loading="lazy" width="320" height="200">'
        f'<span class="photo-caption">{escape(meta["regionName"])} · {escape(meta["locationName"])} · Page {meta["pdfPage"]}</span>'
        f"</a></li>"
        for filename, meta in sorted(registry.items(), key=lambda item: item[1]["pdfPage"] or 0)
    )

    write_page(
        ROOT / "gallery" / "index.html",
        page_html(
            title="Gallery",
            nav_current="gallery",
            breadcrumbs=[("Home", "index.html"), ("Gallery", None)],
            content=f"""
      <h1>Photograph Archive</h1>
      <p class="lead">All embedded images from the Grand Tour document, identified by region and location.</p>
      <ul class="card-grid">{gallery_cards}</ul>
""",
            footer=footer,
        ),
    )
    count += 1

    for filename, meta in sorted(registry.items(), key=lambda item: item[1]["pdfPage"] or 0):
        loc_path = f"locations/{meta['regionId']}/{meta['locationId']}.html"
        write_page(
            ROOT / "gallery" / f"{meta['slug']}.html",
            page_html(
                title=f"Photo — {meta['locationName']}",
                nav_current="gallery",
                breadcrumbs=[
                    ("Home", "index.html"),
                    ("Gallery", "gallery/index.html"),
                    (meta["locationName"], None),
                ],
                content=f"""
      <h1>Photograph</h1>
      <div class="photo-showcase">
        <img src="{url(f"images/{filename}")}" alt="{escape(meta["locationName"])} — Grand Tour photograph, PDF page {meta["pdfPage"]}" width="1200" height="900">
      </div>
      <div class="photo-meta">
        <dl>
          <dt>Region</dt><dd><a href="{url(f"regions/{meta["regionId"]}.html")}">{escape(meta["regionName"])}</a></dd>
          <dt>Location</dt><dd><a href="{url(loc_path)}">{escape(meta["locationName"])}</a></dd>
          <dt>PDF Page</dt><dd>{meta["pdfPage"]}</dd>
          <dt>File</dt><dd>{escape(filename)}</dd>
        </dl>
      </div>
      <p><a href="{url("gallery/index.html")}">← Back to full gallery</a></p>
""",
                footer=footer,
            ),
        )
        count += 1

    (ROOT / "data" / "image-registry.json").write_text(
        json.dumps(list(registry.values()), indent=2),
        encoding="utf-8",
    )
    return count


def ensure_images() -> None:
    if IMAGE_MAP_FILE.is_file():
        page_map = json.loads(IMAGE_MAP_FILE.read_text(encoding="utf-8"))
        missing = [
            name
            for name in page_map.get("all_images", [])
            if not (IMAGE_DIR / name).is_file()
        ]
        if not missing:
            return

    subprocess.run([sys.executable, str(EXTRACT_SCRIPT)], check=True)


def main() -> int:
    ensure_images()
    if not DATA_FILE.is_file():
        raise SystemExit(f"Missing data file: {DATA_FILE}")
    if not IMAGE_MAP_FILE.is_file():
        raise SystemExit(f"Missing image map: {IMAGE_MAP_FILE}")

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    page_map = json.loads(IMAGE_MAP_FILE.read_text(encoding="utf-8"))
    total = generate(data, page_map)
    print(f"Generated {total} pages · assets at {url('images/')} and {url('css/renaissance.css')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
