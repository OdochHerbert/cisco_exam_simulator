"""Import a chapter from Markdown.

Markdown is the *recommended* input for importing. A PDF has to be reverse
engineered — font sizes, margins, running headers, diagram labels that look like
headings — and a chapter full of ASCII topology diagrams (``+-----+``, ``|``,
``[ R1 ]``) poisons any typographic guess. Markdown states its structure
explicitly, so the parse is exact:

    # Chapter title            -> chapter
    ## Section                 -> level 1 note
    ### Sub-section            -> level 2, nested under the section
    #### Deeper                -> level 3, nested
    ```...```, tables, indented code blocks
                               -> kept verbatim as a diagram/preformatted block,
                                  never mistaken for a heading
    - item / * item / 1. item  -> bullet in the node's detail list
    > quote                    -> detail bullet
    plain paragraph            -> body prose

Paragraphs are then split into `body` (the plain explanation), `detail` (the
remaining points) and `keys` (the short, fact-like lines), which is exactly the
shape `engine/chapters.py` uses, so an imported chapter renders and quizzes
through the same code path as the shipped ones.
"""
from __future__ import annotations

import hashlib
import random
import re

from .pdfimport import ImportReport, _walk

# ---------------------------------------------------------------- block model
FENCE = re.compile(r"^\s*(```|~~~)")
ATX = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
SETEXT = re.compile(r"^\s*(=+|-{2,})\s*$")
BULLET = re.compile(r"^\s{0,3}(?:[-*+]|\d+[.)])\s+(.*)$")
QUOTE = re.compile(r"^\s{0,3}>\s?(.*)$")
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
HRULE = re.compile(r"^\s*(?:\*\s*){3,}$|^\s*(?:-\s*){3,}$|^\s*(?:_\s*){3,}$")

# lines that are diagram ASCII or indented code: never headings, never prose
ASCII_ART = re.compile(r"^\s*(?:[|+\-=/\\<>^v*#.()\[\]{}:_s'`~]{3,}|\[[^\]]*\]|\|.*)$")


def _strip_md(text: str) -> str:
    """Drop inline markup so headings and prose read cleanly in the UI."""
    t = text.strip()
    t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", t)      # image -> alt
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)       # link -> text
    t = re.sub(r"(\*\*|__)(.+?)\1", r"\2", t)            # bold
    t = re.sub(r"(?<!\w)([*_])(.+?)\1(?!\w)", r"\2", t)  # italics
    t = t.replace("`", "")
    return re.sub(r"\s+", " ", t).strip()


def _is_furniture(text: str) -> bool:
    """Book front/back matter, or a page header leaked into the export."""
    t = _strip_md(text).lower().rstrip(":")
    if t in {
        "brief", "deep dive", "deep-dive", "what the exam asks for",
        "foundation topics", "review all the key topics",
        "key terms you should know", "command references", "chapter review",
        "summary", "introduction", "objectives", "references",
    }:
        return True
    if t.startswith("do i know this already"):
        return True
    if re.fullmatch(r"page \d+( of \d+)?", t):
        return True
    if re.fullmatch(r"\d{1,4}", t):                      # stray page number
        return True
    return False


class _Node:
    __slots__ = ("heading", "level", "body", "bullets", "blocks")

    def __init__(self, heading: str, level: int):
        self.heading = heading
        self.level = level
        self.body: list[str] = []
        self.bullets: list[str] = []
        self.blocks: list[str] = []                      # verbatim code/diagram


HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


def _parse(md: str) -> tuple[list[_Node], ImportReport]:
    report = ImportReport(method="markdown")
    # HTML comments are notes to the author, not content: strip them first so a
    # commented-out heading or a header block cannot become a chapter.
    md = HTML_COMMENT.sub("", md)
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    # YAML front matter at the top of a file (--- key: value ---) is metadata
    if lines and lines[0].strip() == "---":
        for j in range(1, min(len(lines), 40)):
            if lines[j].strip() == "---":
                lines = lines[j + 1:]
                break

    nodes: list[_Node] = []
    current: _Node | None = None
    fence: str | None = None
    code_buf: list[str] = []
    para: list[str] = []
    prev_text = ""

    def flush_para():
        nonlocal para
        if para and current is not None:
            joined = _strip_md(" ".join(para))
            if joined:
                current.body.append(joined)
        para = []

    def flush_code():
        nonlocal code_buf
        if code_buf and current is not None:
            block = "\n".join(code_buf).rstrip("\n")
            if block.strip():
                current.blocks.append(block)
        code_buf = []

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip("\n")

        # ---- fenced code: capture verbatim, never look inside for headings
        m = FENCE.match(line)
        if m:
            if fence is None:
                flush_para()
                fence = m.group(1)
            elif line.strip().startswith(fence):
                flush_code()
                fence = None
            else:
                code_buf.append(line)
            i += 1
            continue
        if fence is not None:
            code_buf.append(line)
            i += 1
            continue

        # ---- blank line ends a paragraph
        if not line.strip():
            flush_para()
            prev_text = ""
            i += 1
            continue

        # ---- ATX heading
        h = ATX.match(line)
        if h:
            flush_para()
            level = len(h.group(1))
            title = _strip_md(h.group(2))
            if title and not _is_furniture(title):
                current = _Node(title, level)
                nodes.append(current)
            i += 1
            continue

        # ---- setext heading: the PREVIOUS line is the title, this one is the
        #      ==== / ---- underline. The title line is still sitting in `para`
        #      because no blank line has arrived yet, so consume it from there.
        s = SETEXT.match(line)
        if s and len(para) == 1 and len(para[0]) <= 90:
            title = _strip_md(para[0])
            para = []
            level = 1 if line.strip().startswith("=") else 2
            if title and not _is_furniture(title):
                current = _Node(title, level)
                nodes.append(current)
            i += 1
            continue
        if HRULE.match(line):
            flush_para()
            i += 1
            continue

        # ---- verbatim block: a table, an ASCII diagram, or indented code
        if TABLE_ROW.match(line) or (raw.startswith("    ") and current is not None):
            flush_para()
            buf = []
            while i < len(lines) and lines[i].strip() and (
                    TABLE_ROW.match(lines[i]) or lines[i].startswith("    ")):
                buf.append(lines[i])
                i += 1
            flush_code_buf(buf, current)
            continue

        # ---- bullets and quotes become detail
        b = BULLET.match(line)
        if b:
            flush_para()
            item = _strip_md(b.group(1))
            if item and current is not None:
                current.bullets.append(item)
            i += 1
            continue
        q = QUOTE.match(line)
        if q:
            flush_para()
            item = _strip_md(q.group(1))
            if item and current is not None:
                current.bullets.append(item)
            i += 1
            continue

        # ---- ASCII diagram block: three or more art lines in a row
        if current is not None and ASCII_ART.match(line):
            look = i
            art = []
            while look < len(lines) and lines[look].strip() and (
                    ASCII_ART.match(lines[look]) or not _looks_prose(lines[look])):
                art.append(lines[look])
                look += 1
            if len(art) >= 2:
                flush_para()
                flush_code_buf(art, current)
                i = look
                continue

        # ---- ordinary prose
        para.append(line.strip())
        prev_text = line.strip()
        i += 1

    flush_para()
    flush_code()

    if not nodes:
        report.warnings.append(
            "No Markdown headings found. Use # for the chapter, ## for sections "
            "and ### for sub-sections — see PDF_FORMAT_GUIDE.md.")
    return nodes, report


def _looks_prose(line: str) -> bool:
    t = line.strip()
    return bool(re.search(r"[a-z]{3,}\s+[a-z]{3,}\s+[a-z]{3,}", t, re.I))


def flush_code_buf(buf, current):
    if current is not None and buf:
        block = "\n".join(buf).rstrip()
        if block.strip():
            current.blocks.append(block)


# ---------------------------------------------------------------- node build
def _split_prose(node: _Node) -> dict:
    """body = the plain explanation; detail = the rest; keys = short facts."""
    paras = [p for p in node.body if p]
    body = paras[0] if paras else ""
    detail: list[str] = []

    for p in paras[1:]:
        detail.extend(_sentences(p))

    detail.extend(node.bullets)

    keys = []
    for item in list(detail):
        # a short, fact-like line makes a better chip than a full sentence
        if len(item) <= 70 and not item.endswith((".", "?", "!")) or len(item) <= 42:
            keys.append(item.rstrip("."))
    keys = _dedupe(keys)[:8]
    detail = [d for d in detail if d not in keys]

    if not body and detail:
        body = detail.pop(0)
    if not body:
        body = f"This heading is covered in this chapter: {node.heading}."
    return {"body": body, "detail": _dedupe(detail), "keys": keys}


def _sentences(text: str, limit: int = 8) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[(])", text)
    return [p.strip() for p in parts if len(p.strip()) > 20][:limit]


def _dedupe(items):
    seen, out = set(), []
    for it in items:
        k = it.lower().strip()
        if k and k not in seen:
            seen.add(k)
            out.append(it)
    return out


def _mk(heading: str, data: dict, blocks=None) -> dict:
    return {
        "heading": heading,
        "body": data["body"],
        "keys": data["keys"],
        "detail": data["detail"],
        "deep": [],
        "blocks": blocks or [],
    }


def build_chapters(md: str, fallback_title: str = "Imported document"):
    """Markdown -> (chapters, ImportReport), shaped exactly like chapters.py."""
    raw_nodes, report = _parse(md)
    report.words = len(md.split())
    if not raw_nodes:
        return [], report

    # level 1 headings start chapters; if there are none, everything is one
    h1 = [n for n in raw_nodes if n.level == 1]
    if h1:
        groups: list[list[_Node]] = []
        for n in raw_nodes:
            if n.level == 1:
                groups.append([n])
            elif groups:
                groups[-1].append(n)
        multi = len(groups) > 1
    else:
        groups = [raw_nodes]
        multi = False

    chapters = []
    for gi, group in enumerate(groups, start=1):
        title_node = group[0] if group[0].level == 1 else None
        title = title_node.heading if title_node else fallback_title
        rest = group[1:] if title_node else group
        number = gi
        # A title with no sub-headings is still a chapter: its prose belongs to
        # the title itself, so give it one synthetic node.
        if not rest and title_node:
            rest = [_Node(title, 2)]
            rest[0].body = list(title_node.body)
            rest[0].bullets = list(title_node.bullets)
            rest[0].blocks = list(title_node.blocks)
        ch = _assemble(title, number, rest, fallback_title)
        if ch:
            chapters.append(ch)

    report.chapters = len(chapters)
    allnodes = [n for c in chapters for n in _walk(c["summary"])]
    report.headings = len(allnodes)
    report.sub_headings = len(allnodes) - sum(len(c["summary"]) for c in chapters)
    if multi:
        report.notes.append(
            f"Found {len(chapters)} level-1 headings, so each became its own chapter.")
    else:
        report.notes.append(
            "No level-1 headings, so the whole file was imported as one chapter.")
    if any(n.get("blocks") for c in chapters for n in _walk(c["summary"])):
        report.notes.append(
            "Diagram / code blocks were kept verbatim and shown as preformatted text.")
    return chapters, report


def _assemble(title: str, number: int, nodes: list[_Node], fallback: str) -> dict | None:
    # Nest by heading level, flattening gaps so a level-4 under a level-2 still
    # lands under the level-2 rather than floating loose.
    used = sorted({n.level for n in nodes})
    remap = {lvl: i + 1 for i, lvl in enumerate(used)} if used else {}

    top: list[dict] = []
    stack: list[tuple[int, dict]] = []
    for n in nodes:
        lvl = remap[n.level]
        node = _mk(n.heading, _split_prose(n), n.blocks)
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        if stack:
            stack[-1][1]["deep"].append(node)
        else:
            top.append(node)
        stack.append((lvl, node))

    if not top:
        return None

    return {
        "id": f"ch{number}", "number": number, "title": title,
        "part": "Imported", "tab": "Imported", "source": "Imported Markdown",
        "exam_topics": [], "summary": top, "lab_ids": [], "imported": True,
    }


def build_one(title: str, md: str, fallback: str = "My chapter") -> dict:
    """One chapter's worth of Markdown -> the chapter dict the app renders.

    This is the editor's parser. It accepts the same input as a bulk import but
    never splits on level-1 headings: whatever the author typed is *this*
    chapter. A leading ``#`` line, if present, is treated as the chapter title
    and stripped from the body so it does not become a duplicate section.
    """
    md = md or ""
    raw_nodes, _report = _parse(md)
    if raw_nodes and raw_nodes[0].level == 1:
        title = raw_nodes[0].heading or title
        raw_nodes = raw_nodes[1:]
    if not raw_nodes or all(not (n.body or n.bullets or n.blocks) for n in raw_nodes):
        # No headings at all: put the prose under one card of its own so the
        # chapter still renders instead of coming out empty. ``_parse`` keeps
        # heading-less prose on a synthetic level-0 node, so re-read it here.
        prose = "\n\n".join(p.strip() for p in re.split(r"\n\s*\n", md) if p.strip())
        seeded = _Node(title or fallback, 2)
        seeded.body = [prose] if prose else []
        raw_nodes = [seeded]

    built = _assemble(title or fallback, 1, raw_nodes, fallback)
    if not built:
        built = {"summary": []}
    out = {
        "id": "ch1", "number": 1, "title": title or fallback,
        "part": "My library", "tab": "My library", "source": "My library",
        "exam_topics": [], "summary": built["summary"], "lab_ids": [],
        "imported": True,
    }
    return out


# ------------------------------------------------------------------ one-shot
def import_markdown(raw: bytes | str, fallback_title: str = "Uploaded document") -> dict:
    """Markdown bytes -> chapters + drafted quizzes + a lab plan."""
    from .pdfimport import _lab_templates_for, questions_from_nodes

    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    chapters, report = build_chapters(text, fallback_title)
    token = hashlib.sha1(text.encode("utf-8", "replace")[:4096]).hexdigest()[:8]
    for ch in chapters:
        ch["id"] = f"imp{token}-{ch['id']}"
        ch["doc"] = fallback_title
        ch["tab"] = fallback_title[:28]

    questions, lab_plan = {}, {}
    for ch in chapters:
        # markdown gives us enough structure for real questions; fall back to
        # the generic "which sentence belongs here" draft only if none emerge
        qs = draft_questions(ch) or questions_from_nodes([ch])
        questions[ch["id"]] = qs
        lab_plan[ch["id"]] = list(_lab_templates_for(ch, qs))
    return {
        "chapters": chapters,
        "questions": questions,
        "lab_plan": lab_plan,
        "report": report.as_dict(),
        "token": token,
    }


# --------------------------------------------------------------- better quiz
# A markdown source is structured enough to draft *real* questions instead of
# "which sentence belongs to this heading". Three patterns cover most textbook
# prose: a term defined in a sentence, a number stated in a sentence, and a list
# whose members are all the answer.
DEF_PATTERNS = [
    re.compile(r"^(?P<term>[A-Z][\w ()/.,'\-]{2,60}?)\s+(?:is|are)\s+(?P<def>.{20,200})$"),
    re.compile(r"^(?P<term>[A-Z][\w ()/.,'\-]{2,60}?)\s+operates\s+(?P<def>.{20,200})$"),
    re.compile(r"^(?P<term>[A-Z][\w ()/.,'\-]{2,60}?)\s+(?:refers to|means)\s+(?P<def>.{20,200})$"),
]
NUM_PATTERN = re.compile(r"\b(?:port|AD|TTL|distance|sessions?|routers?|hops?)\D{0,24}?(\d{1,5})", re.I)


def _clean_term(t: str) -> str:
    t = t.strip(" ,;:-")
    t = re.sub(r"^(?:the|a|an)\s+", "", t, flags=re.I)
    return t


def _sentences_of(node: dict) -> list[str]:
    out = []
    for text in [node.get("body") or ""] + list(node.get("detail") or []):
        out.extend(p.strip() for p in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text) if len(p.strip()) > 30)
    return out


def draft_questions(chapter: dict, max_q: int = 12) -> list[dict]:
    """Draft multiple-choice questions from a chapter's own prose and lists."""
    rng = random.Random(f"mq-{chapter['id']}")
    nodes = [n for n in _walk(chapter["summary"]) if _usable(n)]
    pool_sentences = [s for n in nodes for s in _sentences_of(n)]
    if not pool_sentences:
        return []

    out: list[dict] = []
    n = 0

    # 1. definitions: "X is ..." -> which of these describes X?
    for node in nodes:
        for sent in _sentences_of(node):
            term = definition_term(sent)
            if not term:
                continue
            wrong = _other_sentences(pool_sentences, sent, 3, rng)
            if len(wrong) < 3:
                continue
            out.append(_q(chapter, n, f"Which statement best describes {term}?",
                          [sent] + wrong, sent, node["heading"], "definition"))
            n += 1
            break

    # 2. numbers: "TCP port 179" -> which number?
    for node in nodes:
        for sent in _sentences_of(node):
            m = NUM_PATTERN.search(sent)
            if not m:
                continue
            value = m.group(1)
            others = {str(int(value) + d) for d in (1, 7, 10, 90, 110, 179, 200)}
            others = [o for o in others if o != value]
            rng.shuffle(others)
            opts = [value] + others[:3]
            if len(set(opts)) < 4:
                continue
            out.append(_q(chapter, n, f"According to the chapter: {_blank(sent, value)}",
                          opts, value, node["heading"], "number"))
            n += 1
            break

    # 3. lists: all members are the answer (multi-select when >= 3 items)
    for node in nodes:
        items = [d for d in (node.get("keys") or []) if 2 < len(d) <= 70]
        if len(items) < 3 or len(items) > 5:
            continue
        wrong = _other_sentences(pool_sentences, " ".join(items), 3, rng)
        if len(wrong) < 3:
            continue
        opts = items + wrong
        rng.shuffle(opts)
        answers = sorted(opts.index(i) for i in items)
        out.append({
            "chapter": chapter["id"], "id": f"{chapter['id']}-md{n}",
            "q": f"Which of these belong to \u201c{node['heading']}\u201d? (select all that apply)",
            "options": opts, "answers": answers, "answer": answers[0],
            "why": f"All of these come from \u201c{node['heading']}\u201d.",
            "topic": node["heading"], "kind": "imported", "auto": True, "multi": True,
        })
        n += 1

    rng.shuffle(out)
    return out[:max_q]


def draft_from_notes(chapter: dict, max_q: int = 10) -> list[dict]:
    """Questions that work even when the author wrote only a line or two.

    ``draft_questions`` needs a definition, a number or a list of five bullets
    to build a real multiple choice. Notes someone types by hand are often much
    shorter than that, and an empty quiz under a chapter you just wrote reads
    like a bug. This fallback asks about the one thing every note has — which
    section does a fact belong to — using the chapter's own headings and key
    facts as both the question and the distractors.
    """
    rng = random.Random(f"nq-{chapter['id']}")
    nodes = [n for n in _walk(chapter["summary"]) if (n.get("heading") or "").strip()]
    if not nodes:
        return []
    if len(nodes) == 1:
        return _draft_true_false(chapter, nodes[0], rng, max_q)

    heads = [n["heading"] for n in nodes]
    # Distractors may be other headings or other facts from the chapter; a short
    # note often has only two headings, and one true option still needs three
    # wrong ones to make a four-way multiple choice.
    everything = []
    for node in nodes:
        everything += [f for f in list(node.get("keys") or []) + list(node.get("detail") or [])
                       if 12 < len(f) <= 90]

    out, n = [], 0
    for node in nodes:
        facts = [f for f in list(node.get("keys") or []) + list(node.get("detail") or [])
                 if 12 < len(f) <= 90]
        if not facts:
            body = (node.get("body") or "").strip()
            facts = [x.strip() for x in re.split(r"(?<=[.!?])\s+", body)
                     if 12 < len(x.strip()) <= 90]
        if not facts:
            continue
        fact = rng.choice(facts)
        others = [h for h in heads if h != node["heading"]]
        rng.shuffle(others)
        opts = [node["heading"]] + others[:3]
        if len(opts) < 4:
            extra = [f for f in everything if f != fact and f not in opts]
            rng.shuffle(extra)
            opts += extra[:4 - len(opts)]
        if len(opts) < 4:
            continue
        rng.shuffle(opts)
        out.append({
            "chapter": chapter["id"], "id": f"{chapter['id']}-note{n}",
            "q": f"Under which heading does this belong: \u201c{fact}\u201d?",
            "options": opts, "answer": opts.index(node["heading"]),
            "why": f"That line comes from \u201c{node['heading']}\u201d.",
            "topic": node["heading"], "kind": "imported", "auto": True, "multi": False,
        })
        n += 1
        if n >= max_q:
            break
    return out


def _draft_true_false(chapter: dict, node: dict, rng, max_q: int) -> list[dict]:
    """Last resort for a one-section chapter: is this line from the chapter?

    With one heading there is no "which section" question to ask, so quote the
    chapter's own lines and ask the student to recognise the real ones. Options
    are built from the note's own wording, not invented.
    """
    body = (node.get("body") or "").strip()
    lines = list(node.get("keys") or []) + [s.strip() for s in re.split(r"(?<=[.!?])\s+", body)]
    lines = [x for x in lines if 15 <= len(x) <= 120]
    if len(lines) < 2:
        return []
    # Whole lines make the cleanest options; only split into clauses when a
    # thin chapter has too few of them, because a clause is a giveaway when it
    # is a substring of an option sitting beside it.
    pool_ = list(lines)
    if len(pool_) < 4:
        for line in lines:
            for part in re.split(r",\s+|;\s+|\s+(?:and|but|so)\s+", line):
                part = part.strip(" .")
                if 15 <= len(part) <= 90 and part not in pool_:
                    pool_.append(part)
    seen = set()

    def key(x):
        return re.sub(r"[^a-z0-9]+", "", x.lower())

    asks = list(lines[:max_q])            # never ask about a bare clause
    out = []
    for i, line in enumerate(asks):
        mine = key(line)
        # A distractor must not contain the answer, nor be contained by it:
        # either way the option is a giveaway.
        other = [x for x in pool_
                 if key(x) != mine and mine not in key(x) and key(x) not in mine]
        rng.shuffle(other)
        opts = [line] + other[:3]
        if len(opts) < 4 or mine in seen:
            continue
        seen.add(mine)
        rng.shuffle(opts)
        out.append({
            "chapter": chapter["id"], "id": f"{chapter['id']}-tf{i}",
            "q": f"Which of these comes from \u201c{node['heading']}\u201d?",
            "options": opts, "answer": opts.index(line),
            "why": f"\u201c{line}\u201d is a line from that section.",
            "topic": node["heading"], "kind": "imported", "auto": True, "multi": False,
        })
    return out


# --------------------------------------------------- a bank, not a sampler
# draft_questions() asks one question per heading — good questions, but only a
# handful. These builders use *every* fact in the chapter so a 20-question quiz
# is possible from notes of a single page. Each one is deterministic given a
# seed, so the same notes give a stable bank while a fresh draw still varies.
def _facts(node: dict, _into: list | None = None, _seen: set | None = None) -> list[str]:
    """Every quotable line in one section, including its subsections.

    Notes vary a lot: a bullet list of short facts, one long paragraph, or a mix.
    To build a large bank the extractor takes all three levels — bullets, whole
    sentences, and then the clauses inside long sentences — because a 40-word
    sentence often holds two or three separate testable statements.

    Subsections count too. A chapter written as ``## 2. Scaling iBGP`` holding
    ``### 2.1``, ``### 2.2``, ``### 2.3`` kept all of its material in the
    children, and only the parents' own sparse text was ever mined — which is
    why an added chapter stalled around 50 questions when its text could
    support 129.
    """
    out = _into if _into is not None else []
    seen = _seen if _seen is not None else set()

    def push(text, lo=12, hi=120):
        text = " ".join(text.split()).strip(" .;,-")
        if lo < len(text) <= hi and text.lower() not in seen:
            seen.add(text.lower())
            out.append(text)

    for f in list(node.get("keys") or []) + list(node.get("detail") or []):
        push(f)
    body = (node.get("body") or "").strip()
    for sent in re.split(r"(?<=[.!?])\s+", body):
        push(sent, 20, 140)
    # Clause level: split long sentences on commas/semicolons/"so"/"but". These
    # fragments are useful as search material but read badly as answer options
    # ("it discards the route", "contains its own global ASN."), so they are
    # recorded separately and never offered to the student as a standalone
    # statement.
    whole = list(out)
    for sent in whole:
        if len(sent) <= 90:
            continue
        for part in re.split(r"[,;]\s+|\s+(?:so|but|because|which|while)\s+", sent):
            push(part, 18, 110)
    FRAGMENTS.update(x.lower() for x in out if x not in whole)
    for kid in (node.get("deep") or []):
        _facts(kid, out, seen)
    return out


_BLANK_RE = re.compile(r"____")

_RE_ACRONYM = re.compile(r"^[A-Z]{2,}")
_RE_DIGIT = re.compile(r"\d")
_RE_WORD = re.compile(r"\b[A-Za-z][A-Za-z0-9_.-]{2,}\b")

# Every distinct word in the chapter, collected once per bank build. The cloze
# shape draws distractors from here instead of rescanning the whole chapter for
# each question.
_WORD_BUCKETS: dict[str, list[str]] = {}


# Clauses cut out of longer sentences. They are still facts, but a question that
# shows one as an option reads like a sentence someone truncated — because it is.
FRAGMENTS: set[str] = set()


_FRAGMENT_START = re.compile(
    r"^(?:and|but|so|because|which|while|it|its|they|this|that)\b", re.I)
_STATEMENT_CACHE: dict[str, bool] = {}


def _statement(text: str) -> bool:
    """True when ``text`` can stand on its own as an answer option.

    Memoised: the same facts are tested repeatedly while a bank is built, and
    the check is a string strip plus a regex.
    """
    cached = _STATEMENT_CACHE.get(text)
    if cached is not None:
        return cached
    t = (text or "").strip()
    ok = True
    if t.lower() in FRAGMENTS:
        ok = False
    elif _FRAGMENT_START.match(t):
        ok = False
    elif not t[:1].isupper():
        ok = False
    else:
        ok = len(t) >= 20
    _STATEMENT_CACHE[text] = ok
    return ok


def _numbers(sent: str) -> list[str]:
    return [m.group(0) for m in re.finditer(r"\b\d{1,5}\b", sent)]


def build_question_bank(chapter: dict, max_q: int = 250) -> list[dict]:
    """Generate as many questions as the chapter's own text can support.

    Seven kinds, in rough order of quality:

    1. **definition** — "Which statement best describes eBGP?"
    2. **number** — "... carries BGP over TCP port ____."
    3. **list membership** — "Which of these belong to <heading>?"
    4. **which section** — "Under which heading does this belong?"
    5. **true/false about a fact** — "Is this true of <heading>?"
    6. **which is NOT a fact** — one real fact hidden among three from elsewhere
    7. **cloze** — a key term blanked out of its own sentence

    The bank is deduplicated by question text, so a chapter that supports 30
    distinct questions yields 30 and never pads with repeats.
    """
    rng = random.Random(f"bank-{chapter['id']}")
    nodes = [n for n in _walk(chapter["summary"]) if (n.get("heading") or "").strip()]
    if not nodes:
        return []

    heads = [n["heading"] for n in nodes]
    by_node = {n["heading"]: _facts(n) for n in nodes}
    all_facts = [(h, f) for h in heads for f in by_node[h]]
    # One pass over every fact, reused by every cloze question below. Rebuilding
    # this per question is what made a 250-question bank take 15 seconds.
    _WORD_BUCKETS["all"] = _RE_WORD.findall(" ".join(f for _, f in all_facts))

    seen_q, out = set(), []

    seen_stems = set()

    def add(q, options, answer_index, why, topic, multi=False, answers=None):
        if q in seen_q or len(options) < 3:
            return
        # Two cloze questions with the same stem and different blanks are
        # effectively one question, so compare the stem with the blank removed.
        # This is kept in a set rather than re-derived from every earlier
        # question: the old loop was O(n^2) and dominated the build once a
        # chapter could produce 250 questions.
        stem = _BLANK_RE.sub("", q).strip().lower()
        if stem in seen_stems:
            return
        dupes = {o.lower() for o in options}
        if len(dupes) != len(options):
            return                                   # two identical options
        seen_q.add(q)
        seen_stems.add(stem)
        item = {"chapter": chapter["id"], "id": f"{chapter['id']}-bk{len(out)}",
                "q": q, "options": options, "answer": answer_index,
                "why": why, "topic": topic, "kind": "generated", "auto": True,
                "multi": multi}
        if answers is not None:
            item["answers"] = answers
        out.append(item)

    def distractors(correct, pool, k=3, whole=False):
        """k options from `pool` that are not the answer and not a substring.

        ``whole`` keeps only lines that read as complete statements. When every
        option in a question is a full sentence, one truncated clause among them
        is a giveaway — it is visibly not the same kind of thing.
        """
        c = correct.lower()
        cand = [x for x in pool
                if x.lower() != c and c not in x.lower() and x.lower() not in c]
        if whole:
            cand = [x for x in cand if _statement(x)]
        rng.shuffle(cand)
        return cand[:k]

    # 1. definitions: "X is ..." / "X runs ..." / "X operates ..."
    for node in nodes:
        for sent in by_node[node["heading"]]:
            term = definition_term(sent)
            if not term:
                continue
            wrong = distractors(sent, [f for _, f in all_facts], 3, whole=True)
            if len(wrong) < 3:
                continue
            opts = [sent] + wrong
            rng.shuffle(opts)
            add(f"Which statement best describes {term}?", opts, opts.index(sent),
                f"\u201c{sent}\u201d is the chapter's own description of {term}.",
                node["heading"])
            break

    # 2. numbers: keep the sentence, blank the figure.
    # Mark EVERY figure, not just the first: a sentence holding two numbers is
    # two questions, and blanking only the first wasted half of them.
    for node in nodes:
        for sent in by_node[node["heading"]]:
            for value in _numbers(sent):
                if value not in sent:
                    continue
                pool_n = {str(int(value) + d) for d in (1, 2, 5, 10, 60, 90, 110, 179, 200)}
                pool_n = [x for x in pool_n if x != value]
                rng.shuffle(pool_n)
                opts = [value] + pool_n[:3]
                if len(opts) < 4:
                    continue
                rng.shuffle(opts)
                add(f"According to the chapter: {_blank(sent, value)}", opts,
                    opts.index(value), f"The chapter states {value}.", node["heading"])

    # 3. list membership
    for node in nodes:
        items = [f for f in (node.get("keys") or []) if 3 < len(f) <= 70]
        if not (3 <= len(items) <= 5):
            continue
        wrong = distractors(" ".join(items), [f for _, f in all_facts], 3)
        if len(wrong) < 3:
            continue
        opts = items + wrong
        rng.shuffle(opts)
        idx = sorted(opts.index(i) for i in items)
        add(f"Which of these belong to \u201c{node['heading']}\u201d? (select all that apply)",
            opts, idx[0], f"All of these come from \u201c{node['heading']}\u201d.",
            node["heading"], multi=True, answers=idx)

    # 4. which section does this fact belong to
    if len(heads) >= 2:
        for host, fact in all_facts:
            if len(fact) > 100:
                continue
            others = [h for h in heads if h != host]
            rng.shuffle(others)
            opts = [host] + others[:3]
            if len(opts) < 4:
                continue
            rng.shuffle(opts)
            add(f"Under which heading does this belong: \u201c{fact}\u201d?", opts,
                opts.index(host), f"That line comes from \u201c{host}\u201d.", host)

    # 5. which of these is NOT from this section
    for node in nodes:
        mine = by_node[node["heading"]]
        if len(mine) < 1:
            continue
        foreign = [f for h, f in all_facts if h != node["heading"]]
        if len(foreign) < 3:
            continue
        whole_mine = [f for f in mine if _statement(f)]
        if not whole_mine:
            continue
        keep = whole_mine[0]
        wrong = distractors(keep, foreign, 3, whole=True)
        if len(wrong) < 3:
            continue
        opts = [keep] + wrong
        rng.shuffle(opts)
        add(f"Which of these is NOT part of \u201c{node['heading']}\u201d?", opts,
            opts.index(keep), f"The other three come from elsewhere in the chapter.",
            node["heading"])

    # 6. cloze on a term worth knowing — a protocol name, an acronym, a
    #    hyphenated IOS keyword. Blanking "runs" would test nothing.
    STOP = set("""about above after again against because been before being below
        between both carry carries could does doing down during each either
        every from further having here into itself just like made make many
        more most must only other over same should since some such than that
        their them then there these they this those through under until very
        were what when where which while with within without would your""".split())
    KEYISH = re.compile(r"^(?:[A-Z]{2,}[A-Za-z_.\d-]*|[A-Za-z]+-[A-Za-z-]+"
                        r"|[A-Za-z]*\d[A-Za-z\d./]*)$")
    for host, fact in all_facts:
        words = [w for w in re.findall(r"\b[A-Za-z][A-Za-z0-9_.-]{2,}\b", fact)
                 if w.lower() not in STOP and KEYISH.match(w)]
        if not words:
            continue
        target = rng.choice(words)
        # Distractors should look like the answer: an acronym competes with
        # acronyms, a hyphenated keyword with other keywords. Pulling any word
        # from the chapter gives options like "its" and "prepends", which is a
        # giveaway and tests nothing.
        #
        # The candidate words are bucketed ONCE per chapter rather than
        # rescanned per question: the old version re-ran findall over every fact
        # for every cloze question, which is why a 250-question bank took 15s.
        want_acronym = bool(_RE_ACRONYM.match(target))
        want_hyphen = "-" in target
        want_digit = bool(_RE_DIGIT.search(target))
        pool_words = [w for w in _WORD_BUCKETS["all"]
                      if w.lower() != target.lower() and w.lower() not in STOP
                      and ((_RE_ACRONYM.match(w) and want_acronym) if want_acronym
                           else ("-" in w if want_hyphen
                                 else (_RE_DIGIT.search(w) if want_digit
                                       else w[0].isupper())))]
        seen_w = {target.lower()}
        opts = [target]
        for other in pool_words:
            if other.lower() not in seen_w:
                seen_w.add(other.lower())
                opts.append(other)
            if len(opts) == 4:
                break
        if len(opts) < 4:
            continue
        rng.shuffle(opts)
        blanked = re.sub(rf"\b{re.escape(target)}\b", "____", fact, count=1)
        add(f"Fill the gap: {blanked}", opts, opts.index(target),
            f"The chapter's wording is: \u201c{fact}\u201d", host)

    # 7. pairing: which option correctly pairs two things the chapter mentions
    for host, fact in all_facts:
        halves = re.split(r"\s+(?:uses|is|are|means|carries|runs|requires|"
                          r"gets|leaves|prepends|needs)\s+", fact, maxsplit=1)
        if len(halves) != 2:
            continue
        left, right = halves[0].strip(" .,"), halves[1].strip(" .")
        if not (6 <= len(left) <= 60 and 12 <= len(right) <= 110):
            continue
        want = f"{left} -> {right}"
        wrong_right = distractors(right, [f.split(" -> ")[-1] for f in [] ] or
                                  [r for h, f in all_facts for r in
                                   (re.split(r"\s+(?:uses|is|are|means|carries|runs|requires|"
                                             r"gets|leaves|prepends|needs)\s+", f, maxsplit=1))[1:]],
                                  3)
        if len(wrong_right) < 3:
            continue
        opts = [want] + [f"{left} -> {r}" for r in wrong_right[:3]]
        rng.shuffle(opts)
        add(f"Which pairing is correct?", opts, opts.index(want),
            f"The chapter states: \u201c{fact}\u201d", host)

    # 8. "which of these appears in the section" — the positive twin of shape 5
    for node in nodes:
        mine = by_node[node["heading"]]
        if not mine:
            continue
        foreign = [f for h, f in all_facts if h != node["heading"]]
        if len(foreign) < 3:
            continue
        # the answer itself must read as a statement, or the odd option out is
        # the broken-looking one and the question answers itself
        whole_mine = [f for f in mine if _statement(f)]
        if not whole_mine:
            continue
        keep = whole_mine[0]
        wrong = distractors(keep, foreign, 3, whole=True)
        if len(wrong) < 3:
            continue
        opts = [keep] + wrong
        rng.shuffle(opts)
        add(f"Which statement belongs to \u201c{node['heading']}\u201d?", opts,
            opts.index(keep), f"Only that line comes from \u201c{node['heading']}\u201d.",
            node["heading"])

    # 9. "which statement is FALSE" — three of the chapter's own lines and one
    #    that has been quietly altered. Different question from shape 5 (which
    #    asks you to place a *true* line) and it reuses the fact text rather
    #    than needing anything new.
    for node in nodes:
        mine = by_node[node["heading"]]
        if len(mine) < 2:
            continue
        for true_line in mine:
            if not _statement(true_line):
                continue
            lie = _corrupt(true_line)
            if not lie:
                continue
            wrong = distractors(true_line, [f for _, f in all_facts], 3, whole=True)
            if len(wrong) < 3:
                continue
            opts = [lie] + wrong
            rng.shuffle(opts)
            add(f"Which of these is NOT stated in \u201c{node['heading']}\u201d?",
                opts, opts.index(lie),
                f"The chapter says \u201c{true_line}\u201d — the option marked here was altered.",
                node["heading"])

    # 10. section summary: "which heading covers X?" — the same facts as shape 4
    #     but asked the other way round, with the heading as the answer instead
    #     of the question. Cheap, and it reads completely differently.
    if len(heads) >= 3:
        for head, fact in all_facts:
            wrong = [h for h in heads if h != head]
            rng.shuffle(wrong)
            if len(wrong) < 3:
                continue
            opts = [head] + wrong[:3]
            rng.shuffle(opts)
            add(f"Which section covers this: \u201c{_clip(fact, 240)}\u201d?",
                opts, opts.index(head), f"That line is from \u201c{head}\u201d.", head)

    # Cap each shape so no single pattern floods the bank: a 40-question quiz
    # that is 19 "which heading" questions is technically varied and practically
    # repetitive.
    # How many questions each shape may contribute. These scale with the amount
    # of material: a one-page note yields ~20 questions, a chapter-length import
    # yields ~100+. The floors keep short notes useful; the ceilings stop one
    # shape dominating a long chapter.
    F = max(len(all_facts), 1)
    # Shapes compete for the same facts, and a reader notices a repeated *shape*
    # long before a repeated fact. Keep any one shape to roughly its share so the
    # draw stays varied — but let the ceiling grow with the material, or a rich
    # note stops at ~100 questions purely because of the cap rather than because
    # it had nothing left to ask.
    per = max(8, min(40, -(-F * 3 // 4)))
    # A heading question's options are the section titles, so it is bounded by
    # the number of sections as well as by the fact count.
    CAPS = {"Under which heading": min(per, max(8, len(heads) * 4)),
            "Fill the gap": per,
            "Which of these is NOT": max(6, per // 2),
            "According to the chapter": per,
            "Which of these belong": max(6, per // 2),
            "Which statement best describes": max(6, per),
            "Which pairing": max(6, per),
            "Which statement belongs": per,
            "Which of these is NOT stated": max(6, per // 2),
            "Which section covers this": min(per, max(6, len(heads) * 5))}
    kept, used = [], {}
    for q in out:
        shape = next((k for k in CAPS if q["q"].startswith(k)), None)
        if shape and used.get(shape, 0) >= CAPS[shape]:
            continue
        if shape:
            used[shape] = used.get(shape, 0) + 1
        kept.append(q)
    rng.shuffle(kept)
    return kept[:max_q]


def _usable(node: dict) -> bool:
    body = (node.get("body") or "").strip()
    return len(body) >= 40 and not re.match(r"^\s*[|+\-=/\\<>^v*#.()\[\]{}:_~]+", body)


def definition_term(sent: str) -> str | None:
    for pat in DEF_PATTERNS:
        m = pat.match(sent.strip())
        if m:
            term = _clean_term(m.group("term"))
            if 2 < len(term) < 60 and " " in term or term.isupper():
                return term
    return None


def _clip(text: str, n: int) -> str:
    """Shorten to n characters on a word boundary."""
    text = (text or "").strip()
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0]
    return (cut or text[:n]).rstrip(" ,;:.") + "\u2026"


# Swaps that turn a true statement into a false one while keeping it readable.
# Reversing or negating a sentence wholesale produces obvious nonsense ("not
# eBGP prepends its own ASN"), which tests nothing; swapping one term for its
# opposite is the kind of error a student actually makes.
_OPPOSITES = [
    (r"\bprepends?\b", "removes"), (r"\bremoves?\b", "prepends"),
    (r"\blocal\b", "global"), (r"\bglobal\b", "local"),
    (r"\binside\b", "outside"), (r"\boutside\b", "inside"),
    (r"\binternal\b", "external"), (r"\bexternal\b", "internal"),
    (r"\bhighest\b", "lowest"), (r"\blowest\b", "highest"),
    (r"\bbefore\b", "after"), (r"\bafter\b", "before"),
    (r"\bnever\b", "always"), (r"\balways\b", "never"),
    (r"\bonly\b", "also"), (r"\baccepts?\b", "drops"),
    (r"\bdrops?\b", "accepts"), (r"\bdo(?:es)? not\b", "always"),
    (r"\bincreas(e|es)\b", "decrease"), (r"\bdecreas(e|es)\b", "increase"),
    # short technical lines ("Learned from eBGP: advertised to everyone")
    (r"\beveryone\b", "nobody"), (r"\bnobody\b", "everyone"),
    (r"\bany\b", "no"), (r"\ball\b", "none"), (r"\bnone\b", "all"),
    (r"\bsafe\b", "unsafe"), (r"\bmanual(?:ly)?\b", "automatic"),
    (r"\bautomatic(?:ally)?\b", "manual"), (r"\bconfigured by hand\b", "learned dynamically"),
    (r"\brequires?\b", "avoids"), (r"\bavoids?\b", "requires"),
    (r"\bdiscards?\b", "keeps"), (r"\bkeeps?\b", "discards"),
    (r"\badvertised\b", "withheld"), (r"\bwithheld\b", "advertised"),
    (r"\btoward\b", "away from"), (r"\bselects?\b", "rejects"),
    (r"\bprimary\b", "backup"), (r"\bbackup\b", "primary"),
    (r"\bsolves?\b", "creates"), (r"\bcreates?\b", "solves"),
    (r"\bwithout\b", "with"), (r"\bwith\b", "without"),
]


def _corrupt(sent: str) -> str | None:
    """Return a version of ``sent`` with one term swapped for its opposite.

    Returns None when nothing sensible can be swapped, so the caller can skip
    the fact rather than emit a nonsense option.
    """
    sent = (sent or "").strip().rstrip(".")
    for pattern, repl in _OPPOSITES:
        m = re.search(pattern, sent, flags=re.I)
        if not m:
            continue
        # keep the original casing when the swap only changes the word
        word = m.group(0)
        new = repl
        if word[0].isupper():
            new = repl[0].upper() + repl[1:]
        out = sent[:m.start()] + new + sent[m.end():]
        if out.lower() != sent.lower() and len(out) > 12:
            return out + "."
    # no antonym to swap: flip a figure if there is one
    nums = _numbers(sent)
    if nums:
        value = nums[0]
        try:
            bumped = str(int(value) + 1)
        except ValueError:
            bumped = None
        if bumped and bumped not in sent:
            return (sent.replace(value, bumped, 1) + ".")
    return None


def _blank(sent: str, value: str) -> str:
    return re.sub(rf"\b{re.escape(value)}\b", "____", sent, count=1)


def _other_sentences(pool, answer, k, rng) -> list[str]:
    cands = [s for s in pool if s != answer and s not in answer]
    rng.shuffle(cands)
    picked, seen = [], set()
    for s in cands:
        key = s[:60].lower()
        if key in seen:
            continue
        seen.add(key)
        picked.append(s)
        if len(picked) == k:
            break
    return picked


def _q(chapter, n, question, options, answer, topic, kind) -> dict:
    opts = list(dict.fromkeys(options))[:4]
    return {
        "chapter": chapter["id"], "id": f"{chapter['id']}-md{n}",
        "q": question, "options": opts, "answer": opts.index(answer),
        "why": f"From the source text under \u201c{topic}\u201d.",
        "topic": topic, "kind": "imported", "auto": True, "multi": False,
    }
