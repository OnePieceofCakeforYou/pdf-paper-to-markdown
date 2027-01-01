#!/usr/bin/env python3
"""Build reusable PDF/Markdown baselines for paper translation and repair."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import fitz


CAPTION_RE = re.compile(
    r"(?:^|\s)(?:Fig(?:ure)?\.?|Table|Algorithm|Procedure|Scheme)\s*[A-Z0-9]+[A-Z0-9.-]*\s*[:.]",
    re.IGNORECASE,
)
IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)|<img\s+[^>]*src=[\"']([^\"']+)", re.I)


def run_pdftotext(pdf: Path, output: Path, layout: bool) -> None:
    command = ["pdftotext"]
    if layout:
        command.append("-layout")
    command.extend(["-enc", "UTF-8", str(pdf), str(output)])
    result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"pdftotext failed with code {result.returncode}")


def normalized(text: str) -> str:
    return " ".join(text.replace("ﬁ", "fi").replace("ﬂ", "fl").split())


def markdown_inventory(markdown: Path) -> dict:
    text = markdown.read_text(encoding="utf-8")
    refs = [a or b for a, b in IMAGE_RE.findall(text)]
    missing = [ref for ref in refs if not (markdown.parent / ref).is_file()]
    headings = [line for line in text.splitlines() if re.match(r"^#{1,6}\s+", line)]
    bibliography = [int(n) for n in re.findall(r"^\[(\d+)\]\s+", text, re.M)]
    return {
        "path": str(markdown.resolve()),
        "headings": headings,
        "image_references": refs,
        "missing_images": missing,
        "bibliography_numbers": bibliography,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()

    pdf = args.pdf.resolve()
    work = args.work_dir.resolve()
    if not pdf.is_file():
        parser.error(f"PDF does not exist: {pdf}")
    if args.markdown and not args.markdown.is_file():
        parser.error(f"Markdown does not exist: {args.markdown}")

    work.mkdir(parents=True, exist_ok=True)
    raw_path = work / "raw.txt"
    layout_path = work / "layout.txt"
    run_pdftotext(pdf, raw_path, layout=False)
    run_pdftotext(pdf, layout_path, layout=True)

    document = fitz.open(pdf)
    pages = []
    captions = []
    for page_index, page in enumerate(document):
        blocks = []
        for block in page.get_text("blocks", sort=True):
            text = normalized(block[4])
            if not text:
                continue
            item = {
                "bbox": [round(value, 2) for value in block[:4]],
                "text": text,
            }
            blocks.append(item)
            if CAPTION_RE.search(text):
                captions.append({"page": page_index + 1, **item})
        pages.append(
            {
                "page": page_index + 1,
                "width": round(page.rect.width, 2),
                "height": round(page.rect.height, 2),
                "word_count": len(page.get_text("words")),
                "block_count": len(blocks),
            }
        )

    inventory = {
        "pdf": str(pdf),
        "page_count": document.page_count,
        "pages": pages,
        "captions": captions,
        "markdown": markdown_inventory(args.markdown.resolve()) if args.markdown else None,
    }
    inventory_path = work / "inventory.json"
    inventory_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")

    sys.stdout.reconfigure(encoding="utf-8")
    print(f"pages={document.page_count} captions={len(captions)}")
    print(f"raw={raw_path}")
    print(f"layout={layout_path}")
    print(f"inventory={inventory_path}")
    if inventory["markdown"]:
        md = inventory["markdown"]
        print(
            f"headings={len(md['headings'])} image_refs={len(md['image_references'])} "
            f"missing_images={len(md['missing_images'])} references={len(md['bibliography_numbers'])}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
