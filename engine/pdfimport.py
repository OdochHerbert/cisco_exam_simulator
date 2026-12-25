"""
Import a chapter from a PDF.

The user asked whether a specific PDF format is required. The honest answer is
"no, but the more structure you give it the better the result". This module
works in tiers, best first:

  1. The PDF carries **real outline bookmarks** (a Word/LaTeX export with
     "Heading 1/2/3" mapped to bookmarks). Unambiguous, so the outline is exact.
  2. No bookmarks, but the file uses **consistent heading sizes** (e.g. 16pt
     heading, 13pt sub-heading, 11pt sub-sub-heading), which is what a word
     processor produces. Levels are inferred from font size and weight.
  3. Neither — a wall of same-size text. We fall back to **numbered headings**
     ("1.2 Something", "Chapter 5") and finally to paragraph shape. It still
     works, but the outline is a best guess and the import report says so.

Everything here is local text analysis: no network, no cloud model. That keeps
imports deterministic and testable.
"""
from __future__ import annotations

import hashlib
import random
import re
from dataclasses import dataclass, field

MAX_HEADING_CHARS = 110
MAX_HEADING_WORDS = 14

# A real label is "CHAPTER 19", "Chapter 19: Title" or "Chapter 19". Prose such as
# "Chapter 16, \"Configuring IPv4...\" showed..." and running headers such as
# "Chapter 20: Implementing OSPF" (which sits outside the text margin) must not
# be mistaken for a chapter start, so a title needs an explicit separator.
CH_HEADING = re.compile(
    r"^\s*(?:chapter|ch\.?)\s+(\d{1,3})\s*(?:(?::|\u2014|\u2013|-)\s*([^,.;:]{1,70}))?\s*$",
    re.I)
NUMBERED = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+(\S.{2,})$")
SECTION_WORD = re.compile(
    r"^\s*(?:section|part|lesson|unit|module|appendix)\s+[\w\d]+\b", re.I)
SENTENCE_START = re.compile(
    r"^\s*(?:the|a|an|this|that|these|those|when|if|for|to|in|on|with|as|it|its|"
    r"you|we|they|there|however|note|figure|table)\b", re.I)


@dataclass
class Block:
    """One line of extracted text, with the typography that carries meaning."""
    text: str
    size: float
    bold: bool
    page: int
    y: float
    x0: float = 0.0
    x1: float = 0.0
    page_w: float = 0.0


@dataclass
class ImportReport:
    method: str = "unknown"
    chapters: int = 0
    headings: int = 0
    sub_headings: int = 0
    words: int = 0
    warnings: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"method": self.method, "chapters": self.chapters,
                "headings": self.headings, "subHeadings": self.sub_headings,
                "words": self.words, "warnings": list(self.warnings),
                "notes": list(self.notes)}


# --------------------------------------------------------------------- extract
class PDFEngineMissing(RuntimeError):
    """Raised when no PDF text-extraction engine is installed."""

    def __init__(self, detail: str = ""):
        self.detail = detail
        super().__init__(
            "PDF reading needs the PyMuPDF package, which is not installed. "
            "Install it with:  pip install pymupdf")


def _load_engine():
    """Import PyMuPDF under whichever name the installed version ships.

    The PyPI project is `pymupdf`; it exposes both `pymupdf` and the older
    `fitz` module name. Installing the *package* called `fitz` is not possible
    any more — that name was deactivated and pip tells you to install `pymupdf`
    instead — so `pip install fitz` can never work, and the app must not depend
    on the old name being importable.
    """
    problems = []
    for name in ("pymupdf", "fitz"):
        try:
            mod = __import__(name)
        except Exception as exc:                          # noqa: BLE001
            problems.append(f"{name}: {exc}")
            continue
        if hasattr(mod, "open") and hasattr(mod, "Document"):
            return mod
        problems.append(f"{name}: module found but it is not PyMuPDF "
                        f"(no open()/Document)")
    raise PDFEngineMissing("; ".join(problems))


def extract_blocks(pdf_bytes: bytes):
    """Read a PDF into (blocks, outline) with outline = [(level, title, page)]."""
    fitz = _load_engine()

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    blocks: list[Block] = []
    for pno, page in enumerate(doc, start=1):
        for b in page.get_text("dict")["blocks"]:
            for line in b.get("lines", []):
                spans = [s for s in line.get("spans", []) if s.get("text", "").strip()]
                if not spans:
                    continue
                text = re.sub(r"\s+", " ", "".join(s["text"] for s in spans)).strip()
                if not text:
                    continue
                big = max(spans, key=lambda s: s["size"])
                blocks.append(Block(
                    text=text,
                    size=round(float(big["size"]), 1),
                    bold=any(bool(s.get("flags", 0) & 16) for s in spans),
                    page=pno,
                    y=float(line["bbox"][1]),
                    x0=float(line["bbox"][0]),
                    x1=float(line["bbox"][2]),
                    page_w=float(page.rect.width),
                ))
    outline = []
    try:
        for level, title, page in doc.get_toc(simple=True):
            if title and title.strip():
                outline.append((int(level), title.strip(), int(page or 1)))
    except Exception:                                     # pragma: no cover
        pass
    doc.close()
    return blocks, outline


# ------------------------------------------------------------------- classify
def _looks_like_heading(text: str) -> bool:
    t = text.strip()
    if not t or len(t) > MAX_HEADING_CHARS or len(t.split()) > MAX_HEADING_WORDS:
        return False
    if re.fullmatch(r"[\d\s.\-–—]+", t):
        return False
    if t.endswith((".", ",", ";")) and len(t.split()) > 6:
        return False
    if SENTENCE_START.match(t) and not t.endswith("?"):
        return False
    return True


def dominant_size(blocks) -> float:
    """The size that carries most of the characters: that is body text.

    Everything relative to this is measurable, which is what stops diagram
    labels (which are often *larger* than body text) being read as headings.
    """
    weight: dict = {}
    for b in blocks:
        weight[b.size] = weight.get(b.size, 0) + len(b.text)
    return max(weight, key=weight.get) if weight else 10.0


def _heading_gate(blocks) -> float:
    """Minimum font size that can be a heading.

    Body text plus a margin, so callout text at body size never qualifies.
    Measured on the real book: body is 9pt, sub-headings 11pt, sections 14pt.
    """
    return dominant_size(blocks) * 1.18


def _levels_from_sizes(blocks) -> dict:
    """Map font size -> heading level, largest first, ignoring rare sizes."""
    gate = _heading_gate(blocks)
    counts: dict = {}
    for b in blocks:
        if b.size >= gate and _looks_like_heading(b.text):
            counts[b.size] = counts.get(b.size, 0) + 1
    real = sorted((s for s, n in counts.items() if n >= 2), reverse=True)
    if not real:
        real = sorted(counts, reverse=True)
    return {s: i + 1 for i, s in enumerate(real)}


def _level_for(size: float, map_: dict, gate: float) -> int:
    """Heading level for a font size: exact match, else interpolate by rank."""
    if size in map_:
        return map_[size]
    bigger = [s for s in map_ if s > size]
    return len(bigger) + 1 if bigger else len(map_)


def _paragraphish(blocks):
    out = []
    for b in blocks:
        t = b.text.strip()
        if 3 <= len(t) <= 70 and not t.endswith((".", ",", ";", ":")) \
                and t.isupper() and len(t.split()) > 2:
            out.append(b)
    return out


PART_ONLY = re.compile(r"^\s*(?:part|appendix)\s+[\w\d]+(?:\s+review)?\s*$", re.I)


def _drop_running_lines(blocks):
    """Books repeat the chapter title and page number on every page.

    A short line that appears on three or more pages is a running header or
    footer, not a heading, and it would otherwise become a duplicate section.
    """
    pages_of: dict = {}
    for b in blocks:
        if len(b.text) <= 60:
            pages_of.setdefault(b.text.strip(), set()).add(b.page)
    repeated = {t for t, ps in pages_of.items() if len(ps) >= 3}
    return [b for b in blocks if b.text.strip() not in repeated]


def _drop_contents_pages(blocks, report: ImportReport):
    """Remove table-of-contents pages.

    A contents page lists many headings *and nothing else* — no prose. A real
    chapter page can also carry many headings, so counting headings alone
    throws away genuine chapters. The discriminator is prose: a contents page
    has almost none.
    """
    gate = _heading_gate(blocks)
    by_page: dict = {}
    for b in blocks:
        by_page.setdefault(b.page, []).append(b)
    drop = set()
    for page, rows in by_page.items():
        hits = sum(1 for b in rows
                   if b.size >= gate and _looks_like_heading(b.text))
        prose = sum(len(b.text) for b in rows if b.size < gate)
        # A contents page is a *list of chapters*, so chapter references are the
        # giveaway that survives even when most entries fail the heading tests.
        chapter_refs = sum(1 for b in rows if CH_HEADING.match(b.text))
        if (hits >= 4 and prose < 300) or (chapter_refs >= 1 and prose < 300):
            drop.add(page)
    listed = [b.text.strip() for p in sorted(drop) for b in by_page[p]]
    if drop:
        report.notes.append(
            f"Skipped {len(drop)} contents/divider page(s) so the outline starts from "
            f"the real chapter headings.")
    return listed, [b for b in blocks if b.page not in drop]


def _find_headings(blocks, outline, report: ImportReport):
    found = []
    if outline:
        report.method = "bookmarks"
        report.notes.append(
            f"Used the PDF's own outline bookmarks ({len(outline)} entries) — the most "
            "reliable source available.")
        for level, title, page in outline:
            found.append({"text": title, "level": min(level, 3), "page": page,
                          "chapterish": bool(CH_HEADING.match(title))})
        return found

    gate = _heading_gate(blocks)
    body_size = dominant_size(blocks)
    by_size = _levels_from_sizes(blocks)
    used_size = used_numbering = False
    for b in blocks:
        text = b.text.strip()
        is_ch = bool(CH_HEADING.match(text))
        if is_ch:
            # A "CHAPTER n" label always outranks body headings: it opens a
            # chapter, whatever font size it happens to use.
            found.append({"text": text, "level": 1, "page": b.page,
                          "x1": b.x1, "page_w": b.page_w, "chapterish": True})
            continue
        if not _looks_like_heading(text):
            continue
        # 1. must be visibly bigger than body text
        if b.size < gate:
            continue
        # 2. a heading is wider than a few words — diagram labels are short
        if (b.x1 - b.x0) < 110 and len(text.split()) <= 2:
            continue
        # 3. numbered exam-topic sidebars ("3.0 IP Connectivity") sit in the
        #    outer margin; so do running headers and page numbers ("Chapter 20:
        #    Implementing OSPF" at x0 350). Headings start at the text block.
        if not is_ch and (b.x0 < 62 or b.x0 > 300):
            continue
        lvl = by_size.get(b.size)
        numbered = NUMBERED.match(text)
        wordish = SECTION_WORD.match(text)
        if lvl is not None:
            used_size = True
            level = min(_level_for(b.size, by_size, gate), 4)
        elif numbered:
            used_numbering, level = True, min(numbered.group(1).count(".") + 1, 3)
        elif wordish:
            used_numbering, level = True, 1
        elif b.bold and len(text) <= 70 and not text.endswith((".", ",")):
            used_numbering, level = True, 2
        else:
            continue
        found.append({"text": text, "level": level, "page": b.page,
                      "x1": b.x1, "page_w": b.page_w,
                      "chapterish": bool(CH_HEADING.match(text))})

    if found:
        if used_size:
            report.method = "font size"
            report.notes.append(
                "No outline bookmarks, so heading levels were inferred from font size.")
        elif used_numbering:
            report.method = "numbering"
            report.notes.append(
                "Heading levels were inferred from numbered/bold lines. Exporting the "
                "PDF with bookmarks gives a cleaner outline.")
    else:
        guess = _paragraphish(blocks)
        if guess:
            report.method = "paragraph shape"
            report.warnings.append(
                "Neither bookmarks, font sizes nor numbering identified headings. The "
                "outline was guessed from short standalone lines and is likely wrong. "
                "Re-export the source with real headings.")
            for b in guess:
                found.append({"text": b.text.strip(), "level": 2, "page": b.page,
                              "chapterish": False})
    if not found:
        report.method = "none"
    return found


# ------------------------------------------------------------------ prose map
def _collect_bodies(blocks, heads) -> dict:
    """Body text under each heading: everything after it until the next heading."""
    head_texts = {h["text"] for h in heads}
    bodies: dict = {}
    current = None
    for b in blocks:
        t = b.text.strip()
        if t in head_texts:
            current = t
            bodies.setdefault(current, [])
            continue
        if current is not None:
            # skip running headers/footers and page numbers
            if re.fullmatch(r"[\d\s.\-–—]+", t) or len(t) < 3:
                continue
            bodies[current].append(t)
    return bodies


def _sentences(body: str, limit: int = 4):
    out = []
    for sent in re.split(r"(?<=[.!?])\s+", body):
        s = sent.strip()
        if len(s) >= 25:
            out.append(s)
        if len(out) >= limit:
            break
    return out


def _keys_from(body: str, limit: int = 5):
    cands = []
    for sent in re.split(r"(?<=[.!?])\s+", body):
        s = sent.strip(" .;:")
        if not (4 <= len(s) <= 90):
            continue
        score = 0
        if re.search(r"\d", s):
            score += 2
        if re.search(r"\b(?:OSPF|EIGRP|BGP|RIP|LSA|DR|BDR|RID|MTU|IGP|EGP|AS)\b", s):
            score += 1
        if re.search(r"`[^`]+`|\bip \w+|\bshow \w+|\brouter \w+", s):
            score += 2
        cands.append((score, s))
    cands.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for _, s in cands:
        short = s if len(s) <= 60 else s[:57].rstrip() + "..."
        if short.lower() in seen:
            continue
        seen.add(short.lower())
        out.append(short)
        if len(out) >= limit:
            break
    return out or ["See the explanation above"]


def _mk(heading: str, body: str) -> dict:
    body = re.sub(r"\s+", " ", body or "").strip()
    if len(body) < 40:
        body = (f"{heading} is covered in this chapter but the source text under this "
                "heading is very short.")
    return {"heading": heading, "body": body,
            "keys": _keys_from(body), "detail": _sentences(body)}


# ---------------------------------------------------------------- build tree
def build_chapters(blocks, outline, fallback_title: str):
    """Assemble curriculum chapters from extracted blocks."""
    report = ImportReport()
    report.words = len(" ".join(b.text for b in blocks).split())
    blocks = _drop_running_lines(blocks)
    contents_titles, blocks = _drop_contents_pages(blocks, report)
    heads = _find_headings(blocks, outline, report)
    # "Part VI" and bare appendix labels are structure, not teachable chapters.
    heads = [h for h in heads if not PART_ONLY.match(h["text"])]
    heads = _normalise_levels(heads)
    heads = _merge_wrapped_titles(heads)
    if not heads:
        report.warnings.append(
            "No headings found — the PDF may be scanned images or unformatted text.")
        return [], report

    bodies = _collect_bodies(blocks, heads)
    chapters = []
    groups = [[]]
    for h in heads:
        if h["chapterish"] and groups[-1]:
            # Real books print the chapter title *above* the "CHAPTER n" label,
            # so move that title (and the lines after it) into the new group.
            cur = groups[-1]
            cut = None
            for i in range(len(cur) - 1, -1, -1):
                cand = cur[i]
                if cand["level"] == 1 and cand["page"] == h["page"] \
                        and not cand["chapterish"]:
                    cut = i
                    break
            moved = cur[cut:] if cut is not None else []
            if cut is not None:
                del cur[cut:]
            groups.append(moved)
        groups[-1].append(h)
    groups = [g for g in groups if g]
    if len(groups) == 1:
        report.notes.append(
            "No 'Chapter N' heading found, so the whole file was imported as one chapter.")

    titles = _titles_from_contents(contents_titles)
    for gi, group in enumerate(groups, start=1):
        chapter = _assemble(group, gi, fallback_title, bodies, titles)
        if not chapter:
            continue
        # A chapter whose only content is its own title (a page reference such
        # as "Chapter 20: Implementing OSPF") is a pointer, not a chapter.
        only = chapter["summary"]
        if len(only) == 1 and only[0]["heading"].strip() == chapter["title"].strip():
            continue
        chapters.append(chapter)

    report.chapters = len(chapters)
    allnodes = [n for c in chapters for n in _walk(c["summary"])]
    report.headings = len(allnodes)
    report.sub_headings = len(allnodes) - sum(len(c["summary"]) for c in chapters)
    return chapters, report


TOC_CHAPTER = re.compile(r"^\s*chapter\s+(\d+)\s*[:\-–—]\s*(.+)$", re.I)


def _titles_from_contents(listed) -> dict:
    """Chapter number -> title, recovered from a contents page listing."""
    out = {}
    for line in listed or []:
        m = TOC_CHAPTER.match(line)
        if m:
            out[int(m.group(1))] = m.group(2).strip()
    return out


def _walk(nodes):
    for n in nodes:
        yield n
        yield from _walk(n.get("deep") or [])


FRONT_MATTER = re.compile(
    r"^\s*(?:[\u201c\"]?do i know this already\??[\u201d\"]?\s*quiz|foundation topics|"
    r"review all the key topics|key terms you should know|command references|"
    r"chapter review|answers? to the .{0,30}quiz)\b", re.I)

PART_ONLY2 = re.compile(r"^\s*(?:part|appendix)\s+[\w\d]+(?:\s+review)?\s*$", re.I)


def _normalise_levels(heads) -> list:
    """Make levels start at 1 and step by one.

    A wedge of 21.9pt titles plus 14/11pt sections can leave sections at level 2
    or 3 depending on what else the file contains, which changes nesting for no
    good reason. Ranking the levels actually used keeps the shape stable.
    """
    used = sorted({h["level"] for h in heads})
    remap = {lvl: i + 1 for i, lvl in enumerate(used)}
    for h in heads:
        h["level"] = remap[h["level"]]
    return heads


def _merge_wrapped_titles(heads) -> list:
    """Join heading fragments split across lines ("...Network Types and" / "Neighbors")."""
    out = []
    for h in heads:
        prev = out[-1] if out else None
        joins = (
            prev is not None
            and prev["level"] == h["level"]
            and h["page"] == prev["page"]
            and not PART_ONLY2.match(prev["text"])
            and not FRONT_MATTER.match(prev["text"])
            and not CH_HEADING.match(h["text"])
            # a wrapped title never ends a sentence, runs to the margin, and its
            # continuation starts mid-phrase (lowercase or a link word)
            and not re.search(r"[.;:!?]$", prev["text"])
            and (prev.get("x1", 0) >= 0.86 * prev.get("page_w", 9999)
                 or re.search(r"\b(?:and|or|of|the|in|for|with|to|a|an|on|"
                              r"at|by|from|into|using|vs)$", prev["text"], re.I))
            and (h["text"][:1].islower() or len(h["text"].split()) == 1
                 or re.search(r"\b(?:and|or|of|the|in|for|with|to|a|an|on|"
                              r"at|by|from|into|using|vs)$", prev["text"], re.I))
        )
        if joins:
            prev["text"] = f"{prev['text']} {h['text']}".strip()
            prev["x1"] = h.get("x1", prev.get("x1", 0))
        else:
            out.append(h)
    return out


def _assemble(group, index, fallback_title, bodies, titles=None) -> dict | None:
    """Turn one run of headings into a chapter.

    Layout in real books interleaves levels: the chapter title is printed above
    the "CHAPTER 19" label, so a naive level stack makes the title a sibling of
    its own sections. The title page always sits before the label, so the title
    is taken as the chapter name and everything else nests underneath it.
    """
    titles = titles or {}
    if not group:
        return None

    label_i = next((i for i, h in enumerate(group) if CH_HEADING.match(h["text"])), None)
    if label_i is not None:
        m = CH_HEADING.match(group[label_i]["text"])
        number = int(m.group(1))
        title = (m.group(2) or "").strip(" :-\u2014").strip()
        if not title:
            # "CHAPTER 19" alone: the printed title is the heading just above it.
            above = [h for h in group[:label_i] if h["level"] == 1]
            title = above[-1]["text"] if above else titles.get(number, f"Chapter {number}")
        rest = [h for i, h in enumerate(group) if i != label_i]
        if title and title in [h["text"] for h in rest]:
            rest = [h for h in rest if h["text"] != title]
    else:
        number = index
        title = (group[0]["text"] if group[0]["level"] == 1 else fallback_title)
        rest = group[1:] if group[0]["level"] == 1 else group

    # Drop front matter and part dividers: they are not teachable sections.
    rest = [h for h in rest if not FRONT_MATTER.match(h["text"])
            and not PART_ONLY2.match(h["text"])]

    if number in titles and (title.startswith("Chapter ") or title == fallback_title):
        title = titles[number]

    if not rest:
        rest = [{"text": title, "level": 2, "page": group[0]["page"]}]

    # Nest by level, but flatten any gaps: a level-3 heading with no level-2
    # parent attaches to its nearest ancestor instead of floating loose.
    top, stack = [], []
    for h in rest:
        node = _mk(h["text"], " ".join(bodies.get(h["text"], [])))
        lvl = h["level"]
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        if not stack and lvl > 2:
            lvl = 2                                  # no parent: promote to top level
        if stack:
            stack[-1][1].setdefault("deep", []).append(node)
        else:
            top.append(node)
        stack.append((lvl, node))

    return {"id": f"ch{number}", "number": number, "title": title,
            "part": "Imported", "tab": "Imported", "source": "Imported PDF",
            "exam_topics": [], "summary": top, "lab_ids": [], "imported": True}


# --------------------------------------------------------------- quiz + labs
def questions_from_nodes(chapters, per_heading: int = 1):
    """Draft multiple-choice questions from the prose under each heading.

    These are deliberately cheap and honest: they test whether you know which
    idea belongs to which heading, and they carry an `auto: True` flag so the UI
    can label them as auto-drafted rather than hand-written.
    """
    out = []
    for ch in chapters:
        n = 0
        usable = [nd for nd in _walk(ch["summary"]) if _quizworthy(nd)]
        for node in usable:
            sents = _sentences(node["body"], limit=6)
            if len(sents) < 2:
                continue
            answer = sents[0]
            distractors = []
            for other in usable:
                if other["heading"] == node["heading"]:
                    continue
                pool = _sentences(other["body"], limit=2)
                if pool:
                    distractors.append(_trim(pool[0]))
                if len(distractors) >= 3:
                    break
            if len(distractors) < 3:
                continue
            options = [_trim(answer)] + distractors
            rng = random.Random(f"{ch['id']}-{node['heading']}")
            rng.shuffle(options)
            out.append({
                "chapter": ch["id"], "id": f"{ch['id']}-auto{n}",
                "q": f"Which statement belongs to \u201c{node['heading']}\u201d?",
                "options": options, "answer": options.index(_trim(answer)),
                "why": f"From the source text under \u201c{node['heading']}\u201d.",
                "topic": node["heading"], "kind": "imported", "auto": True,
            })
            n += 1
            if n >= per_heading * 8:
                break
    return out


# ------------------------------------------------------------------ one-shot
def import_pdf(raw: bytes, fallback_title: str = "Uploaded document") -> dict:
    """PDF bytes -> chapters + drafted quizzes + a lab plan, in one call."""
    blocks, outline = extract_blocks(raw)
    chapters, report = build_chapters(blocks, outline, fallback_title)
    # Namespace the ids: an upload of the same book must never overwrite the
    # shipped ch19-ch21, which carry hand-written quizzes and fixed labs.
    token = hashlib.sha1(raw[:4096] + raw[-4096:]).hexdigest()[:8]
    for ch in chapters:
        ch["id"] = f"imp{token}-{ch['id']}"
        ch["doc"] = fallback_title
        # One tab per uploaded document, so two PDFs never share a tab.
        ch["tab"] = fallback_title[:28]
    questions = {}
    lab_plan = {}
    for ch in chapters:
        # Draft from the chapter's own prose only: questions may never reach
        # into another chapter's text.
        qs = questions_from_nodes([ch])
        questions[ch["id"]] = qs
        lab_plan[ch["id"]] = list(_lab_templates_for(ch, qs))
    return {
        "chapters": chapters,
        "questions": questions,
        "lab_plan": lab_plan,
        "report": report.as_dict(),
        "token": token,
    }


def _lab_templates_for(chapter: dict, questions: list) -> list[str]:
    """Pick the generated lab templates that match what a chapter teaches.

    Scoping lives in :mod:`engine.genlabs` so the import, the lab menu and the
    surprise draw can never disagree about which protocol a chapter covers.
    """
    from . import genlabs

    proto = genlabs.detect_protocol(chapter)
    return genlabs.templates_for_protocol(proto)[:4]


def _quizworthy(node: dict) -> bool:
    """A heading is quiz material only if it has real prose, not just a diagram.

    ASCII topology art ("+----+", "[ R1 ]") survives import as preformatted
    blocks; turning that into a multiple-choice option produces the nonsense
    questions that made PDF imports unhelpful.
    """
    body = (node.get("body") or "").strip()
    if len(body) < 40:
        return False
    if DIAGRAMISH.match(body):
        return False
    letters = sum(ch.isalpha() for ch in body)
    return letters >= 0.55 * len(body)


DIAGRAMISH = re.compile(r"^\s*[|+\-=\\/<>^v*#._\[\]{}:~\s]+")


def _trim(s: str, limit: int = 400) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= limit else s[:limit - 3].rstrip() + "..."
