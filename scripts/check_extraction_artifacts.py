"""Flag PDF/OCR token debris in translated paper Markdown.

This is a review gate, not an automatic repair tool: a hit must be checked
against the source PDF before the Markdown can be called final.
"""

from __future__ import annotations

from translation_quality import translation_issues

import argparse
from pathlib import Path
import re
import sys


RULES = {
    "broken subscript/superscript extraction": re.compile(r"_\[[^\]]+\]|\*\*\[[^\]]+\]"),
    "adjacent bracketed tokens": re.compile(r"\]\s*\["),
    "bracketed translated/OCR word": re.compile(
        r"\[(?:[A-Za-z]{2,}|[\u4e00-\u9fff]{1,8})\]"
    ),
    "Unicode replacement character": re.compile("\ufffd"),
    "embedded control character": re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]"),
    "OCR-split decimal point": re.compile(r"__?\s*\.\s*_"),
    "OCR-split ellipsis": re.compile(r"。\s*。\s*。"),
}


def check(path: Path, *, chinese: bool = False, bilingual: bool = False) -> list[tuple[int, str, str]]:
    issues: list[tuple[int, str, str]] = []
    in_fence = False
    in_display = False
    in_references = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or stripped.startswith("![") or re.match(r"^\[\d+\]\s", stripped):
            continue
        if stripped == "$$":
            in_display = not in_display
            continue
        if in_display:
            continue
        heading = re.fullmatch(r"#{1,6}\s+(.+)", stripped)
        if heading:
            in_references = heading[1].casefold() in {"references", "bibliography", "参考文献"}
        for label, pattern in RULES.items():
            # Unnumbered bibliography entries can contain official bracketed
            # model names, e.g. FLUX.2 [klein]. Keep checking other artifacts.
            if (label == "bracketed translated/OCR word" and in_references
                    and re.search(r"\b(?:https?://|doi:\s*10\.)", stripped, re.I)):
                prose_title = re.sub(r"(?<=\d) \[[a-zA-Z]{2,}\]", "", stripped)
                if not pattern.search(prose_title):
                    continue
            # Check the visible label without treating valid Markdown links as OCR brackets.
            prose = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
            if pattern.search(prose):
                issues.append((number, label, stripped[:170]))
    issues.extend(translation_issues(path, path.read_text(encoding='utf-8'), chinese=chinese, bilingual=bilingual))
    return sorted(issues)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path)
    parser.add_argument("--chinese", action="store_true", help="Check Chinese translation even with a custom filename")
    parser.add_argument("--bilingual", action="store_true", help="Only for explicitly requested bilingual editions")
    args = parser.parse_args()
    path = args.markdown
    if not path.is_file():
        parser.error(f"Markdown does not exist: {path}")
    issues = check(path, chinese=args.chinese, bilingual=args.bilingual)
    sys.stdout.reconfigure(encoding="utf-8")
    for number, label, excerpt in issues:
        print(f"{path}:{number}: {label}: {excerpt}")
    print(f"extraction_artifact_issues={len(issues)}")
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
