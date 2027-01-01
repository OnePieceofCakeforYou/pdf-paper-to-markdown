"""Shared risk checks for translated Markdown. No automatic text repairs."""
from __future__ import annotations

from decimal import Decimal
from html import unescape
from pathlib import Path
import re

HAN = r"[\u3400-\u9fff]"
SOURCE = re.compile(
    r"<\s*(?:details|summary)\b|(?:英文原文|原文对照|English original)\s*[·|｜:：]?\s*PDF\s*(?:第|p\.)", re.I
)
BIB = re.compile(r"(?:参考文献|參考文獻|引用文献|References|Bibliography)(?:\s*[（(]References[）)])?[:：]?$", re.I)
TECH = re.compile(r"计算机视觉|深度学习|神经网络|模型参数|推理服务|扩散模型|扩散流水线|\b(?:GPU|DiTs?|LLMs?|transformers?|diffusion|inference|neural networks?)\b", re.I)
CAP = re.compile(r"^(?:图|表|算法|代码清单|Fig(?:ure)?\.?|Table|Algorithm)\s*(?:[A-Z]?\d+|[IVX]+)", re.I)
RULES = {
    "unresolved translation or numeric artifact": re.compile(
        r"⁇|={3,}|\ufffd|\b(?:ZXMATH\d+XZ|MASK[A-Z]\d+|__MATH_?\d+__)\b|%\s*[-–—~至]\s*%"),
    "degenerate repeated translation": re.compile(r"(" + HAN + r")\1{4,}|(" + HAN + r"{2,8})\2{3,}"),
    "check billion (B) vs 亿; 1 B = 10 亿 parameters": re.compile(
        r"(?:以|单位[为是：:]?|按)\s*(?:一|1)?亿(?:个)?(?:参数)?(?:为单位|计)?\s*[(（]?\s*B(?![A-Za-z])"
        r"|(?<![A-Za-z])B\s*(?:表示|指|代表|=|即|为|[:：])\s*(?:一|1)?亿"
        r"|(?<![A-Za-z])B\s*[(（]\s*(?:一|1)?亿|(?<![0-9十])(?:一|1)亿\s*[(（]B[)）]"),
}
DRIFT = re.compile(r"《公约》|型机车|流水线机车|扩散号机车|第[一二三四五六七八九十\d]+条第\d+款有关的事项")
WORDS = re.compile(r"[A-Za-z][A-Za-z'-]*")
FUNCTIONS = re.compile(
    r"\b(?:the|we|our|this|these|their|where|which|that|it|its|is|are|was|were|has|have|using|uses|denotes?|represents?|updates?|given|can|for|with|from|under|through|between|into|and|of|to|in)\b"
)


def english_fragment(line: str) -> bool:
    # Allow acronym expansions, citations, proper names and inline mathematics.
    line = re.sub(r"[（(][^()（）]*[）)]", " ", line)
    for part in re.split(r"[\u3400-\u9fff。！？；]", line):
        words = WORDS.findall(part)
        grammar = FUNCTIONS.findall(part)
        if len(words) >= 3 and re.match(r"\s*(?:the|where|which|under|and|with|from|it|we)\b", part):
            return True
        if len(words) >= 5 and len(grammar) >= 2:
            return True
    return False


def translation_issues(path: Path, text: str, *, chinese: bool = False,
                       bilingual: bool = False) -> list[tuple[int, str, str]]:
    zh = chinese or bool(re.search(r"(?:^|[._-])zh(?:[-_](?:cn|hans|tw|hant|hk))?\.md$", path.name, re.I)
                         or re.search(r"^#{1,6}\s*(?:摘要|引言|绪论|参考文献)\s*$", text, re.M)
                         or len(re.findall(HAN, text)) >= 40)
    issues = []
    fence = ""
    display = False
    refs = 0
    body = False
    technical = bool(TECH.search(text[:8000]))
    for number, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        marker = re.match(r"^(\x60{3,}|~{3,})", s)
        if marker:
            if not fence:
                fence = marker[1]
            elif marker[1].startswith(fence):
                fence = ""
            continue
        if fence:
            continue
        if s == "$$":
            display = not display
            continue
        if display:
            continue
        visible = re.sub(r"\x60+[^\x60]*\x60+", "", unescape(s)).replace(r"\<", "<").replace(r"\>", ">")
        if not bilingual and SOURCE.search(visible):
            issues.append((number, "source HTML or PDF-page wrapper", visible[:140]))
            continue
        if not zh and not (CAP.match(visible.lstrip("* ")) and re.search(HAN, visible)):
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)", s)
        if heading:
            level = len(heading[1])
            label = heading[2].strip("* ")
            if BIB.fullmatch(label):
                refs = level
            elif level <= refs or re.match(r"^(?:附录|Appendix\b)", label, re.I):
                refs = 0
            if level > 1 or label in {"摘要", "引言"}:
                body = True
            continue
        if refs:
            continue
        t = re.sub(r"\$[^$\n]*\$|!\[[^\]]*\]\([^)]+\)|https?://\S+", " ", visible)
        t = re.sub(r"</?[A-Za-z][^>\n]*>|\[\d[\d, –—-]*\]|\*\*", "", t).strip(" \t>•-")
        if not t or re.fullmatch(r"=+", t):
            continue
        cap = bool(CAP.match(t))
        checks = RULES.copy()
        if technical or TECH.search(t) or cap and "型机车" in t:
            checks["possible unrelated domain insertion; compare PDF"] = DRIFT
        for label, pattern in checks.items():
            hit = pattern.search(t)
            if hit:
                start = max(0, hit.start() - 35)
                issues.append((number, label, t[start:start+140]))
        for number_pair in re.finditer(
                r"(?<![\d.])(\d+(?:\.\d+)?)\s*B\s*(?:相当于|等于|表示|即|=|为|[（(])\s*(\d+(?:\.\d+)?)\s*亿", t):
            if Decimal(number_pair[1]) * 10 != Decimal(number_pair[2]):
                issues.append((number, "inconsistent B-to-亿 conversion", number_pair[0]))
        if bilingual:
            continue
        if cap and not re.search(HAN, CAP.sub("", t)) and len(WORDS.findall(t)) >= 4:
            issues.append((number, "untranslated caption", t[:140]))
        elif (body or cap or s.startswith("<p>") or t[0].islower() or re.search(HAN, t)
              or t.endswith((".", "!", "?"))) and english_fragment(t):
            issues.append((number, "possible untranslated English prose", t[:140]))
    return issues
