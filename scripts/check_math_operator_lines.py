#!/usr/bin/env python3
"""Find fragile display-math operator line breaks in Markdown files.

The checker tracks lines inside $$ display-math blocks, including blockquoted
math, and reports rows whose math content starts with a bare =, +, or -.
Those rows often render poorly in Markdown/CSDN previews and should be rewritten
as aligned rows such as "&= ..." or "&\\quad+ ...".
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


BAD_OPERATOR = re.compile(r"^\s*(?:>\s*)?(?P<op>[=+\-])")
DISPLAY_DELIM = re.compile(r"^\s*(?:>\s*)?\$\$\s*$")


def check_file(path: Path) -> list[tuple[int, str]]:
    text = path.read_text(encoding="utf-8")
    in_display = False
    bad: list[tuple[int, str]] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if DISPLAY_DELIM.match(line):
            in_display = not in_display
            continue
        if in_display and BAD_OPERATOR.match(line):
            bad.append((lineno, line))
    return bad


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Report display-math rows that begin with bare =, +, or -."
    )
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()

    total = 0
    for path in args.paths:
        bad = check_file(path)
        if bad:
            print(f"{path}: {len(bad)} fragile operator line(s)")
            for lineno, line in bad:
                print(f"  {lineno}: {line}")
            total += len(bad)

    if total:
        print(
            "\nRewrite reported rows so the operator and expression share a row, "
            "for example `&= ...` or `&\\quad+ ...`."
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
