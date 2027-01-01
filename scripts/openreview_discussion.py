"""Export OpenReview source Markdown and check aligned discussion files. No translation."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import urlopen

from bs4 import BeautifulSoup
from markdownify import markdownify

BASE = "https://openreview.net"
FORUM = BASE + "/forum?id="


@dataclass
class Post:
    id: str
    parent: str
    title: str
    author: str
    date: str
    fields: list[tuple[str, str]]
    kind: str = ""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def valid_id(value):
    require(re.fullmatch(r"[\w-]+", value or ""), f"Missing or invalid OpenReview ID: {value!r}")
    return value


def forum_id(url):
    return parse_qs(urlsplit(url).query).get("id", [""])[0]


def pandoc(text, source, target):
    result = subprocess.run(
        ["pandoc", "-f", source, "-t", target, "--wrap=none", "--mathjax"],
        input=text, encoding="utf-8", capture_output=True, check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60,
    )
    require(result.returncode == 0, result.stderr)
    return result.stdout.strip()


def html_md(value):
    # Protect TeX from HTML conversion and use one accessible copy per rendered formula.
    math = {}
    for elem in value.select("mjx-container, .katex, math"):
        if elem.parent is None:
            continue
        annotation = elem.select_one('annotation[encoding="application/x-tex"]')
        display = (elem.get("display") in ("true", "block") or
                   "katex-display" in elem.parent.get("class", []))
        if annotation:
            tex = annotation.get_text().strip()
        else:
            mml = elem if elem.name == "math" else elem.find("math")
            require(mml, "Rendered math lacks MathML or TeX. Check the original note.")
            raw = pandoc(str(mml), "html", "markdown")
            require(raw.startswith("$") and raw.endswith("$"), "Cannot recover math: " + raw)
            display |= raw.startswith("$$")
            tex = raw.strip("$").strip()
        token = f"ORFORMULA{len(math)}TOKEN"
        require(token not in value.get_text(), "Formula token conflict")
        math[token] = "\n\n$$\n" + tex + "\n$$\n\n" if display else "$" + tex + "$"
        elem.replace_with(token)
    for link in value.select("a[href], img[src]"):
        attr = "href" if link.name == "a" else "src"
        if link[attr].startswith("/"):
            link[attr] = urljoin(BASE, link[attr])
    text = markdownify(value.decode_contents(), bullets="-", heading_style="ATX",
                       escape_asterisks=False, escape_underscores=False, escape_misc=False)
    for key, tex in math.items():
        text = text.replace(key, tex)
    return text.strip()


def html_source(path, expected):
    data = path.read_bytes()
    if path.suffix.lower() in (".mhtml", ".mht"):
        mail = BytesParser(policy=policy.default).parsebytes(data)
        html = mail.get_body(preferencelist=("html",))
        require(html, "No HTML part in saved page")
        data = html.get_content()
    page = BeautifulSoup(data, "html.parser")
    main = page.select_one("main, #content") or page
    head = main.select_one(".forum-note")
    require(head, "No rendered forum. Check for a login page or an empty app shell.")
    pdf = head.select_one('a.citation_pdf_url, a[href*="/pdf?id="]')
    fid = valid_id((forum_id(pdf["href"]) if pdf else "") or expected)
    title = head.select_one(".citation_title, h2")
    require(title, "Missing submission title")
    meta = [html_md(a) for a in head.select(".forum-authors h3, .forum-meta .item")
            if not a.select_one('a[href*="revisions"], a[href*="/forum?"]')]

    def own(node, selector):
        return next((tag for tag in node.select(selector)
                     if tag.find_parent(class_="note") is (None if node is head else node)), None)

    def fields(node):
        body = own(node, ".note-content")
        require(body, f"Missing content for {node.get('data-id', fid)}")
        pairs = []
        for row in body.find_all(recursive=False):
            key, val = row.select_one(".note-content-field"), row.select_one(".note-content-value")
            if not key and not val and not row.get_text(strip=True):
                continue
            require(key and val, "Incomplete field in " + node.get("data-id", fid))
            pairs.append((key.get_text(strip=True).rstrip(":"), html_md(val)))
        return pairs

    paper = Post(fid, "", title.get_text(strip=True), " · ".join(filter(None, meta)),
                 "", fields(head))
    posts, threads = [], {}
    count = re.search(r"([\d,]+)\s*/\s*([\d,]+)\s*repl(?:ies|y) shown", main.get_text(" ", strip=True), re.I)
    for node in main.select(".note"):
        def label(sel):
            tag = own(node, sel)
            return tag.get_text(" ", strip=True) if tag else ""

        nid = valid_id(node.get("data-id"))
        container = node.find_parent(class_="note")
        parent = container["data-id"] if container else fid
        thread = threads[nid] = threads[parent] if container else nid
        hint = label(".parent-title").removeprefix("Replying to ").strip()
        if hint:
            # Deep threads may be rendered as siblings. Never guess between identical titles.
            candidates = [p.id for p in posts if threads[p.id] == thread and p.title == hint]
            require(len(candidates) == 1, f"Ambiguous reply for {nid}: {hint}. Use API replyto.")
            parent = candidates[0]
        posts.append(Post(nid, parent, label(".heading h4, h4"),
                          label(".signatures").removeprefix("by "), label(".created-date"),
                          fields(node), label(".invitation")))
    if count:
        shown, total = (int(n.replace(",", "")) for n in count.groups())
        require(shown == total == len(posts), f"Incomplete forum: {len(posts)} extracted, {shown}/{total} shown")
    else:
        print("No visible reply count. Verify coverage independently.", file=sys.stderr)
    return paper, posts


def public_notes(url):
    parts = urlsplit(url)
    require(parts.hostname in ("openreview.net", "www.openreview.net") and parts.path == "/forum",
            "Expected an OpenReview forum URL")
    fid = valid_id(forum_id(url))
    notes = []
    while True:
        endpoint = f"https://api2.openreview.net/notes?forum={fid}&limit=100&offset={len(notes)}"
        with urlopen(endpoint, timeout=25) as response:
            page = json.load(response)
        batch = page["notes"]
        notes.extend(batch)
        if len(notes) >= page["count"] or not batch:
            require(len(notes) == page["count"], "Incomplete API response")
            # Some endpoints omit the forum root from the replies.
            if not any(row["id"] == fid for row in notes):
                with urlopen(f"https://api2.openreview.net/notes?id={fid}", timeout=25) as response:
                    notes.extend(json.load(response)["notes"])
            return {"notes": notes, "count": len(notes)}, fid


def api_source(data, fid):
    rows = data["notes"] if isinstance(data, dict) else data
    if isinstance(data, dict) and "count" in data:
        require(len(rows) == data["count"], "Incomplete API export. Collect all pages.")
    require(rows, "Empty API response")
    fid = valid_id(fid or rows[0].get("forum"))
    paper, posts = None, []

    def stamp(ms):
        return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    for row in rows:
        nid = valid_id(row["id"])
        require(row.get("forum", nid) == fid, f"Wrong forum for {nid}")
        fields = []
        for name, item in row["content"].items():
            v = item.get("value") if isinstance(item, dict) and "value" in item else item
            if v is not None:
                fields.append((name, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)))
        title = dict(fields).get("title", "")
        fields = [(k, v) for k, v in fields if k != "title"]
        invite = (row.get("invitations") or [row.get("invitation", "")])[0]
        kind = invite.split("/")[-1].replace("_", " ")
        author = ", ".join(s.rsplit("/", 1)[-1].replace("_", " ") for s in row.get("signatures", []))
        date = stamp(row["cdate"]) if row.get("cdate") else ""
        if row.get("mdate") and row["mdate"] != row.get("cdate"):
            date += " (modified: " + stamp(row["mdate"]) + ")"
        post = Post(nid, row.get("replyto"), title or kind, author, date, fields, kind)
        if nid == fid:
            require(paper is None, "Duplicate submission")
            paper = post
        else:
            posts.append(post)
    require(paper, "Missing submission. Include the forum root in the JSON export.")
    posts.sort(key=lambda p: p.date)
    return paper, posts


def render(paper, posts):
    require(posts, "No replies found. Verify the source and the selected forum.")
    url = FORUM + paper.id
    children = defaultdict(list)
    ids = {paper.id}
    for p in posts:
        require(p.id not in ids, f"Duplicate note {p.id}")
        require(p.title and any(v.strip() for _, v in p.fields), f"Empty note {p.id}")
        ids.add(p.id)
        children[p.parent].append(p)
    require(set(children) <= ids, "Missing reply parent. Check the export for gaps.")

    def link(nid, text):
        return f"[{text}]({url}&noteId={nid})"

    def body(post):
        return [f"**{k}**\n\n{v}" for k, v in post.fields]

    out = ["# " + paper.title + " · OpenReview discussion", f"[Discussion]({url}#discussion)",
           paper.author, paper.date, f"**{len(posts)} replies**"]
    reviews = [p for p in posts if p.kind.lower() in ("official review", "review")]
    scores = ["rating", "recommendation", "confidence", "quality", "clarity", "significance", "originality"]
    fields = [{k.lower(): v for k, v in p.fields} for p in reviews]
    columns = [k for k in scores if any(k in f for f in fields)]
    if columns:
        rows = [["Reviewer"] + [k.title() for k in columns], ["---"] * (len(columns) + 1)]
        for post, values in zip(reviews, fields):
            # Keep full rating explanations in the original form below.
            row = [link(post.id, post.author or post.id)]
            for key in columns:
                v = values.get(key, "—")
                parts = v.split(": ", 2)
                short = " · ".join(parts[:2]) if key in ("rating", "recommendation") else parts[0]
                row.append(short.replace("|", r"\|").replace("\n", " "))
            rows.append(row)
        out.append("\n".join("| " + " | ".join(row) + " |" for row in rows))
    out.extend(["## Submission", *body(paper)])
    numbers = {}

    def write(post, number, sub=False):
        numbers[post.id] = number
        out.append(("### " if sub else "## ") + number + " " + post.title)
        byline = [post.author, post.date, link(post.id, "OpenReview")]
        if post.parent != paper.id:
            byline.append(link(post.parent, "Reply to " + numbers[post.parent]))
        out.append(" · ".join(filter(None, byline)))
        out.extend(body(post))

    priority = {"decision": 0, "paper decision": 0, "meta review": 1, "metareview": 1}
    roots = sorted(children[paper.id], key=lambda post: priority.get(post.kind.lower(), 2))
    for index, root in enumerate(roots, 1):
        if not children[root.id] and root not in reviews:
            write(root, f"{index}.")
            continue
        out.append(f"## {index}. " + (root.author or root.title))
        stack = [root]
        n = 0
        while stack:
            current = stack.pop()
            n += 1
            write(current, f"{index}.{n}", True)
            stack.extend(reversed(children[current.id]))
    require(len(numbers) == len(posts), "Unreachable replies. Check for cycles in replyto.")
    return "\n\n".join(filter(None, out)) + "\n"


def inventory(md, fid):
    # Read only primary byline links. Score links and parent links repeat note IDs.
    pattern = re.compile(r"(?m)^(?![>|\s]).*?\[(?:OpenReview|原帖)\]\(([^)\n]+)\)([^\n]*)$")
    marks = list(pattern.finditer(md))
    notes = []
    for i, m in enumerate(marks):
        url, tail = m.groups()
        require(forum_id(url) == fid, "Wrong forum in " + url)
        nid = valid_id(parse_qs(urlsplit(url).query).get("noteId", [""])[0])
        parent = re.search(r"\[(?:Reply to|回复)[^]]*\]\(([^)]+)\)", tail)
        pid = None
        if parent:
            require(forum_id(parent[1]) == fid, f"Wrong parent forum for {nid}")
            pid = valid_id(parse_qs(urlsplit(parent[1]).query).get("noteId", [""])[0])
        body = md[m.end():marks[i+1].start() if i + 1 < len(marks) else len(md)]
        require(any(line.strip() and not line.startswith(("#", ">")) for line in body.splitlines()),
                "Empty post " + nid)
        notes.append((nid, pid))
    # Exclude reader annotations from the comparison, including their HTML tables.
    doc = BeautifulSoup(pandoc(md, "markdown", "html"), "html.parser")
    tables = defaultdict(list)
    current = None
    for element in doc.select("a,table"):
        if element.find_parent("blockquote"):
            continue
        if element.name == "a":
            if element.get_text(strip=True) in ("OpenReview", "原帖"):
                current = parse_qs(urlsplit(element.get("href", "")).query).get("noteId", [current])[0]
        elif current:
            cells = [[re.findall(r"[+−-]?\d+(?:\.\d+)?%?", cell.get_text(strip=True))
                      for cell in row.select("th,td")] for row in element.select("tr")]
            tables[current].append(cells)
    return notes, tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Forum URL, rendered HTML/MHTML, or complete API v2 notes JSON")
    parser.add_argument("--forum", help="Verify or supply the forum ID")
    parser.add_argument("--output", type=Path, help="New source Markdown path (never overwritten)")
    parser.add_argument("--check", nargs="+", type=Path, help="Check aligned source/translation files")
    args = parser.parse_args()
    require(args.output or args.check, "Specify --output and/or --check")
    require(not args.output or not args.output.exists(), f"Output already exists: {args.output}")
    if args.source.startswith(("https://", "http://")):
        data, fid = public_notes(args.source)
        paper, posts = api_source(data, fid)
    else:
        source = Path(args.source)
        if source.suffix.lower() == ".json":
            paper, posts = api_source(json.loads(source.read_text(encoding="utf-8-sig")), args.forum)
        else:
            paper, posts = html_source(source, args.forum)
    require(not args.forum or paper.id == args.forum, "Forum ID mismatch")
    md = render(paper, posts)
    if args.check:
        notes, tables = inventory(md, paper.id)
        require(len(notes) == len(posts), "Unrecognized source bylines")
        seen = set()
        for path in args.check:
            text = path.read_text(encoding="utf-8-sig")
            require(text not in seen, f"{path.name}: duplicate Markdown content")
            seen.add(text)
            observed, actual = inventory(text, paper.id)
            require(notes == observed, f"{path.name}: post IDs, order or reply links differ")
            for nid, _ in notes:
                require(tables.get(nid) == actual.get(nid), f"{path.name}: check tables in {nid}")
            print(f"{path.name}: {len(notes)} posts, {sum(map(len, tables.values()))} post tables checked")
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(md)
        print(f"{paper.id}: {len(posts)} posts exported to {args.output}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"OpenReview: {error}")
