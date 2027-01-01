#!/usr/bin/env python3
"""Run deterministic final checks for an academic-paper Markdown file."""

from __future__ import annotations

from translation_quality import translation_issues

import argparse
import re
import sys
from pathlib import Path


IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)|<img\s+[^>]*src=[\"']([^\"']+)", re.I)
NEURIPS_CHECKLIST_HEADING = re.compile(
    r"^ {0,3}#{1,6}\s+[*_]*(?:(?:(?:Appendix|附录)\s*)?(?:[A-Z]|\d+(?:\.\d+)*)[.:：]?\s+)?"
    r"NeurIPS(?:\s+20\d{2})?(?:\s+(?:Paper\s+)?Checklist|\s*论文检查清单)[:：]?[*_]*(?:\s+#+)?\s*$",
    re.I,
)
PLACEHOLDER_RE = re.compile(
    r"picture intentionally omitted|Start of picture text|End of picture text|"
    r"formula-not-decoded|<!--\s*image\s*-->|(?<![a-z])(?:TODO|TBD)(?![a-z])|conversion failed",
    re.I,
)
DISPLAY_MATH_RE = re.compile(r"\$\$(.*?)\$\$", re.S)
TAG_RE = re.compile(r"\\tag\{([^}]+)\}")
MARKDOWN_PROOF_LABEL_RE = re.compile(r"\*\*(?:证明[：:]|Proof:)\*\*", re.I)
MARKDOWN_PROOF_AT_COLUMN_ONE_RE = re.compile(r"^\*\*(?:证明[：:]|Proof:)\*\*", re.I)
DISPLAY_PROOF_LABEL_RE = re.compile(
    r"\\(?:textbf|text|mathrm|mathbf)\s*\{\s*(?:Proof|证明)\s*[:：]?\s*\}"
    r"|(?:Proof|证明)\s*[:：]",
    re.I,
)


def adjacent_tagged_displays(text: str) -> list[tuple[str, str]]:
    """Find individually tagged displays separated by whitespace only.

    These are not always wrong, but they commonly indicate that one source
    equation group was split merely to attach separate Markdown tags.
    """
    displays = list(DISPLAY_MATH_RE.finditer(text))
    suspicious: list[tuple[str, str]] = []
    for left, right in zip(displays, displays[1:]):
        if text[left.end() : right.start()].strip():
            continue
        left_tags = TAG_RE.findall(left.group(1))
        right_tags = TAG_RE.findall(right.group(1))
        if len(left_tags) == 1 and len(right_tags) == 1:
            suspicious.append((left_tags[0], right_tags[0]))
    return suspicious


def proof_layout_issues(text: str) -> tuple[list[int], list[int], list[int]]:
    """Return line numbers for proof labels in displays, misplaced labels, and missing gaps."""
    display_lines = []
    for display in DISPLAY_MATH_RE.finditer(text):
        body = display.group(1)
        if DISPLAY_PROOF_LABEL_RE.search(body) or MARKDOWN_PROOF_LABEL_RE.search(body):
            display_lines.append(text.count("\n", 0, display.start()) + 1)

    misplaced_lines = []
    missing_blank_lines = []
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if not MARKDOWN_PROOF_LABEL_RE.search(line):
            continue
        line_number = index + 1
        if not MARKDOWN_PROOF_AT_COLUMN_ONE_RE.match(line):
            misplaced_lines.append(line_number)
            continue
        if index > 0 and lines[index - 1].strip():
            missing_blank_lines.append(line_number)

    return display_lines, misplaced_lines, missing_blank_lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("markdown", type=Path)
    parser.add_argument("--allow-unreferenced-assets", action="store_true")
    parser.add_argument("--chinese", action="store_true", help="Check Chinese translation even with a custom filename")
    parser.add_argument("--include-neurips-checklist", action="store_true",
                        help="Only when the user explicitly requests the NeurIPS Paper Checklist")
    parser.add_argument("--bilingual", action="store_true", help="Only for explicitly requested bilingual editions")
    args = parser.parse_args()

    markdown = args.markdown.resolve()
    if not markdown.is_file():
        parser.error(f"Markdown does not exist: {markdown}")
    text = markdown.read_text(encoding="utf-8")
    refs = [a or b for a, b in IMAGE_RE.findall(text)]
    missing = sorted({ref for ref in refs if not (markdown.parent / ref).is_file()})

    linked_dirs = {str(Path(ref).parent).replace("\\", "/") for ref in refs if Path(ref).parent != Path(".")}
    assets = set()
    for relative in linked_dirs:
        directory = markdown.parent / relative
        if directory.is_dir():
            assets.update(
                path.relative_to(markdown.parent).as_posix()
                for path in directory.iterdir()
                if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".svg"}
            )
    unreferenced = sorted(assets - set(refs))

    bibliography = [int(number) for number in re.findall(r"^\[(\d+)\]\s+", text, re.M)]
    bad_bibliography = bool(bibliography) and bibliography != list(range(1, max(bibliography) + 1))
    delimiter_hits = re.findall(r"\\\(|\\\)|\\\[|\\\]", text)
    placeholders = [match.group(0) for match in PLACEHOLDER_RE.finditer(text)]
    split_display_candidates = adjacent_tagged_displays(text)
    proof_display_lines, misplaced_proof_lines, proof_missing_blank_lines = proof_layout_issues(text)

    failures = []
    if not args.include_neurips_checklist:
        for n, line in enumerate(text.splitlines(), 1):
            if NEURIPS_CHECKLIST_HEADING.fullmatch(line):
                failures.append(f"line {n}: omit the entire NeurIPS Paper Checklist section")
    risks = translation_issues(markdown, text, chinese=args.chinese, bilingual=args.bilingual)
    if risks:
        failures.append(f"translation risks={len(risks)}; first examples follow")
        failures.extend(f"line {n}: {kind}: {excerpt}" for n, kind, excerpt in risks[:6])
    if missing:
        failures.append(f"missing images: {missing}")
    if unreferenced and not args.allow_unreferenced_assets:
        failures.append(f"unreferenced assets: {unreferenced}")
    if bad_bibliography:
        failures.append("bibliography numbering is not sequential from 1")
    if delimiter_hits:
        failures.append(f"unsupported math delimiters: {len(delimiter_hits)}")
    if placeholders:
        failures.append(f"placeholders: {sorted(set(placeholders))}")
    if proof_display_lines:
        failures.append(f"proof labels inside display math at lines: {proof_display_lines}")
    if misplaced_proof_lines:
        failures.append(
            "proof labels must begin a standalone paragraph at column 1; "
            f"bad lines: {misplaced_proof_lines}"
        )
    if proof_missing_blank_lines:
        failures.append(
            "proof paragraphs must be preceded by a blank line; "
            f"bad lines: {proof_missing_blank_lines}"
        )

    sys.stdout.reconfigure(encoding="utf-8")
    print(
        f"images={len(refs)} unique_images={len(set(refs))} missing={len(missing)} "
        f"assets={len(assets)} unreferenced={len(unreferenced)} references={len(bibliography)} "
        f"split_display_candidates={len(split_display_candidates)} "
        f"proof_layout_issues={len(proof_display_lines) + len(misplaced_proof_lines) + len(proof_missing_blank_lines)}"
    )
    if split_display_candidates:
        pairs = ", ".join(f"({left})/({right})" for left, right in split_display_candidates)
        print(
            "WARN: adjacent individually tagged displays require source-grouping review: "
            f"{pairs}"
        )
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
