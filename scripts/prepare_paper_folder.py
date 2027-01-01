#!/usr/bin/env python3
"""Create a title-named paper package and rename its PDF and Markdown from the title."""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path


INVALID_WINDOWS_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED_WINDOWS_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def safe_component(value: str, fallback: str) -> str:
    value = INVALID_WINDOWS_CHARS.sub("-", value)
    value = re.sub(r"\s+", " ", value).strip().rstrip(".")
    if not value or value in {".", ".."}:
        value = fallback
    if value.upper() in RESERVED_WINDOWS_NAMES:
        value = f"_{value}"
    return value[:120].rstrip(" .") or fallback


def next_package_dir(output_root: Path, base_name: str) -> Path:
    candidate = output_root / base_name
    suffix = 2
    while candidate.exists():
        candidate = output_root / f"{base_name}-{suffix}"
        suffix += 1
    return candidate


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create a unique paper-title-named folder, move the source PDF into it, "
            "and rename the PDF and Markdown from the authoritative paper title."
        )
    )
    parser.add_argument("pdf", type=Path, help="Source academic PDF to move")
    parser.add_argument(
        "--output-root",
        type=Path,
        help="Parent directory for the new paper folder (default: source PDF parent)",
    )
    parser.add_argument(
        "--language",
        default="zh-CN",
        help="Language tag used in the default Markdown filename (default: zh-CN)",
    )
    parser.add_argument(
        "--paper-title",
        required=True,
        help="Authoritative paper title used for the folder, PDF, Markdown, and assets",
    )
    parser.add_argument("--markdown-name", help="Markdown filename inside the new folder")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = args.pdf.expanduser().resolve(strict=True)
    if not source.is_file() or source.suffix.lower() != ".pdf":
        raise SystemExit(f"Source is not a PDF file: {source}")

    output_root = (
        args.output_root.expanduser().resolve()
        if args.output_root
        else source.parent
    )
    output_root.mkdir(parents=True, exist_ok=True)

    if not args.paper_title.strip() or args.paper_title.strip() in {".", ".."}:
        raise SystemExit("--paper-title must contain a non-empty paper title")
    title_stem = safe_component(args.paper_title, "Untitled paper")
    package_dir = next_package_dir(output_root, title_stem)

    if args.markdown_name:
        markdown_name = safe_component(
            Path(args.markdown_name).name, f"{title_stem}.md"
        )
        if not markdown_name.lower().endswith(".md"):
            markdown_name += ".md"
    else:
        language = safe_component(args.language, "translated")
        markdown_name = f"{title_stem}.{language}.md"

    asset_stem = safe_component(title_stem.replace(" ", "-"), "paper-assets")
    pdf_target = package_dir / f"{title_stem}.pdf"
    markdown_target = package_dir / markdown_name
    asset_dir = package_dir / "assets" / asset_stem

    package_dir.mkdir()
    asset_dir.mkdir(parents=True)
    try:
        shutil.move(str(source), str(pdf_target))
    except Exception:
        asset_dir.rmdir()
        asset_dir.parent.rmdir()
        package_dir.rmdir()
        raise

    result = {
        "package_dir": str(package_dir.resolve()),
        "pdf": str(pdf_target.resolve()),
        "markdown": str(markdown_target.resolve()),
        "assets": str(asset_dir.resolve()),
        "source_original": str(source),
        "source_moved": True,
        "files_renamed_from_title": True,
    }
    # ASCII-escaped JSON survives Windows console code pages; ConvertFrom-Json
    # restores the original Unicode paths for subsequent PowerShell commands.
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
