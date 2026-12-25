"""Break a long story into chapters, so every chapter becomes an episode with its own scenes.

1. Headings: Bengali (পরিচ্ছেদ, অধ্যায়, পর্ব, খণ্ড), English (Chapter, Part), or a line that is just
   a number (১ / ২ / 1. / II).
2. No headings and the text is long: split at paragraph breaks into parts of about TARGET characters.
Short stories stay as one chapter.
"""
import re

TARGET = 12_000          # about a 10-15 minute episode of drama
MAX_CHAPTER = 40_000     # one chapter must fit the story-bible step comfortably

BN_DIGITS = "০১২৩৪৫৬৭৮৯"
NUM = rf"(?:[{BN_DIGITS}0-9]+|[IVXLC]+)"
HEADING = re.compile(
    rf"^\s*(?:(?:পরিচ্ছেদ|অধ্যায়|অধ্যায়|পর্ব|খণ্ড|Chapter|CHAPTER|Part|PART)\s*[:\-–—.]?\s*{NUM}?.*"
    rf"|{NUM}\s*[.।)]?\s*)$")


def _is_heading(line: str) -> bool:
    s = line.strip()
    return bool(s) and len(s) <= 60 and bool(HEADING.match(s))


def _by_length(text: str, title_prefix: str = "অংশ") -> list[dict]:
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    parts, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) > TARGET:
            parts.append(cur)
            cur = ""
        cur = f"{cur}\n\n{p}".strip()
    if cur:
        parts.append(cur)
    return [{"n": i, "title": f"{title_prefix} {_bn(i)}", "text": t} for i, t in enumerate(parts, start=1)]


def _bn(n: int) -> str:
    return "".join(BN_DIGITS[int(d)] for d in str(n))


def split_chapters(text: str) -> list[dict]:
    """Returns [{"n", "title", "text"}]; one item for a short story."""
    text = text.strip()
    lines = text.splitlines()
    heads = [i for i, l in enumerate(lines) if _is_heading(l)]
    chapters = []
    if len(heads) >= 2:
        if heads[0] > 0 and "\n".join(lines[:heads[0]]).strip():
            pre = "\n".join(lines[:heads[0]]).strip()
            if len(pre) > 400:  # a real opening section, not just a title line
                chapters.append({"title": "সূচনা", "text": pre})
        for k, h in enumerate(heads):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            body = "\n".join(lines[h + 1:end]).strip()
            if body:
                chapters.append({"title": lines[h].strip(), "text": body})
    elif len(text) > MAX_CHAPTER:
        return _by_length(text)
    else:
        chapters = [{"title": "", "text": text}]
    out = []
    for ch in chapters:  # a heading-defined chapter that is still too long is split further
        parts = _by_length(ch["text"], ch["title"] or "অংশ") if len(ch["text"]) > MAX_CHAPTER else [ch]
        for p in parts:
            out.append({"n": len(out) + 1, "title": p["title"], "text": p["text"]})
    return out
