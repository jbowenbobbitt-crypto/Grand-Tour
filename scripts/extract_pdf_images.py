#!/usr/bin/env python3
"""Extract embedded images from the Art and Power PDF."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parent.parent
PDF_PATH = Path(r"C:\Users\Jbowe\Downloads\Art and Power.pdf")
OUT_DIR = ROOT / "images"
MAPPING_PATH = ROOT / "data" / "page-images.json"
PREFIX = "art-and-power"


def main() -> int:
    errors: list[str] = []
    extracted: list[str] = []
    page_to_images: dict[str, list[str]] = {}

    if not PDF_PATH.is_file():
        print(f"PDF not found: {PDF_PATH}", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MAPPING_PATH.parent.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(PDF_PATH)
    seen_xref: dict[int, str] = {}

    for page_index in range(doc.page_count):
        page_num = page_index + 1
        page_key = str(page_num)
        page_to_images[page_key] = []
        page = doc[page_index]

        for img_index, img in enumerate(page.get_images(full=True), start=1):
            xref = img[0]
            try:
                if xref in seen_xref:
                    filename = seen_xref[xref]
                else:
                    payload = doc.extract_image(xref)
                    ext = payload.get("ext", "png")
                    if ext == "jpeg":
                        ext = "jpg"
                    filename = f"{PREFIX}-page-{page_num:03d}-image-{img_index:02d}.{ext}"
                    (OUT_DIR / filename).write_bytes(payload["image"])
                    seen_xref[xref] = filename
                    extracted.append(filename)

                if filename not in page_to_images[page_key]:
                    page_to_images[page_key].append(filename)
            except Exception as exc:
                errors.append(f"Page {page_num}, image {img_index}: {exc}")

    doc.close()

    unique_files = sorted(set(extracted))
    mapping = {
        "source_pdf": str(PDF_PATH),
        "output_directory": str(OUT_DIR),
        "page_count": len(page_to_images),
        "pages": page_to_images,
        "all_images": unique_files,
        "errors": errors,
    }
    MAPPING_PATH.write_text(json.dumps(mapping, indent=2), encoding="utf-8")

    print(f"Extracted {len(unique_files)} images to {OUT_DIR}")
    if errors:
        for err in errors:
            print(f"  error: {err}", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
