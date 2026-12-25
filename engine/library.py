"""Your own topics and chapters, kept in a small SQLite database.

The shipped ch19–ch21 chapters live in ``engine/chapters.py`` as Python data.
Anything you write yourself — a topic you name, the chapters you type into it,
the notes for each one — lives here instead, in ``library.db`` next to the app.

Why a database rather than JSON files:

* a chapter is edited in place, and SQLite gives that an atomic transaction;
* deleting a topic removes its chapters in the same transaction, so a crash
  halfway through cannot leave orphans;
* the whole library is one file you can copy, back up or delete.

Every chapter is stored as *both*:

``source_md``   the Markdown you typed — the thing the editor reopens, and the
                thing a re-parse regenerates everything else from;
``payload``     the parsed chapter dict (sections, sub-headings, diagrams).

Keeping the payload means a chapter renders even if the parser changes shape,
and keeping the Markdown means editing never has to reverse-engineer structure
out of the rendered form. Imported PDF chapters have no Markdown source, so their
payload is stored and their body is read-only; imported Markdown chapters keep
their source and stay fully editable.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "library.db")

_LOCK = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
    name       TEXT PRIMARY KEY,
    position   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chapters (
    id         TEXT PRIMARY KEY,
    topic      TEXT NOT NULL,
    number     INTEGER NOT NULL,
    title      TEXT NOT NULL,
    source_md  TEXT,
    payload    TEXT NOT NULL,
    origin     TEXT NOT NULL DEFAULT 'library',
    position   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS chapters_topic ON chapters (topic, position);
CREATE TABLE IF NOT EXISTS questions (
    id         TEXT PRIMARY KEY,
    chapter    TEXT NOT NULL,
    q          TEXT NOT NULL,
    options    TEXT NOT NULL,
    answers    TEXT NOT NULL,
    why        TEXT,
    topic      TEXT,
    position   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS questions_chapter ON questions (chapter, position);
CREATE TABLE IF NOT EXISTS labs (
    id         TEXT PRIMARY KEY,
    chapter    TEXT NOT NULL,
    title      TEXT NOT NULL,
    spec       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS labs_chapter ON labs (chapter);
"""


# ------------------------------------------------------------------ plumbing
def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


@contextmanager
def connect():
    """A connection with rows as dicts. Commits on success, rolls back on error."""
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.executescript(SCHEMA)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _row(r) -> dict:
    return dict(r) if r is not None else None


# --------------------------------------------------------------------- topics
def clean_name(name: str) -> str:
    """Topic names are shown on a tab, so collapse whitespace and trim."""
    return re.sub(r"\s+", " ", (name or "").strip())[:60]


def list_topics() -> list[dict]:
    with connect() as c:
        rows = c.execute(
            "SELECT t.name, t.created_at, t.updated_at,"
            "       (SELECT COUNT(*) FROM chapters WHERE topic = t.name) AS chapters"
            "  FROM topics t ORDER BY t.position, t.name").fetchall()
        return [_row(r) for r in rows]


def get_topic(name: str) -> dict | None:
    with connect() as c:
        return _row(c.execute("SELECT * FROM topics WHERE name = ?",
                              (clean_name(name),)).fetchone())


def create_topic(name: str) -> dict:
    name = clean_name(name)
    if not name:
        raise ValueError("A topic needs a name.")
    with _LOCK, connect() as c:
        if c.execute("SELECT 1 FROM topics WHERE name = ?", (name,)).fetchone():
            raise ValueError(f"You already have a topic called “{name}”.")
        pos = (c.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM topics")
               .fetchone()[0])
        now = _now()
        c.execute("INSERT INTO topics (name, position, created_at, updated_at)"
                  " VALUES (?, ?, ?, ?)", (name, pos, now, now))
        return {"name": name, "created_at": now, "updated_at": now, "chapters": 0}


def rename_topic(old: str, new: str) -> dict:
    old, new = clean_name(old), clean_name(new)
    if not new:
        raise ValueError("A topic needs a name.")
    with _LOCK, connect() as c:
        row = c.execute("SELECT 1 FROM topics WHERE name = ?", (old,)).fetchone()
        if not row:
            raise KeyError(f"There is no topic called “{old}”.")
        if new != old and c.execute("SELECT 1 FROM topics WHERE name = ?",
                                    (new,)).fetchone():
            raise ValueError(f"You already have a topic called “{new}”.")
        now = _now()
        c.execute("UPDATE topics SET name = ?, updated_at = ? WHERE name = ?",
                  (new, now, old))
        c.execute("UPDATE chapters SET topic = ? WHERE topic = ?", (new, old))
        return {"name": new, "renamed_from": old}


def delete_topic(name: str) -> list[str]:
    """Delete a topic and its chapters. Returns the deleted chapter ids."""
    name = clean_name(name)
    with _LOCK, connect() as c:
        ids = [r[0] for r in c.execute(
            "SELECT id FROM chapters WHERE topic = ?", (name,)).fetchall()]
        got = c.execute("DELETE FROM topics WHERE name = ?", (name,)).rowcount
        if not got and not ids:
            raise KeyError(f"There is no topic called “{name}”.")
        c.execute("DELETE FROM chapters WHERE topic = ?", (name,))
        for cid in ids:
            c.execute("DELETE FROM labs WHERE chapter = ?", (cid,))
        return ids


# ------------------------------------------------------------------- chapters
def _next_number(c, topic: str) -> int:
    got = c.execute("SELECT COALESCE(MAX(number), 0) + 1 FROM chapters WHERE topic = ?",
                    (topic,)).fetchone()[0]
    return int(got)


def _next_position(c, topic: str) -> int:
    got = c.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM chapters WHERE topic = ?",
                    (topic,)).fetchone()[0]
    return int(got)


def _chapter_id(topic: str, title: str, number: int) -> str:
    """Stable-ish, readable, and namespaced so it can never clash with ch19."""
    seed = f"{topic}|{title}|{number}|{time.time()}".encode()
    return "lib" + hashlib.sha1(seed).hexdigest()[:8] + f"-ch{number}"


def add_chapter(topic: str, title: str, markdown: str, build,
                number: int | None = None, origin: str = "library") -> dict:
    """Store a chapter. ``build(title, markdown)`` returns the parsed payload.

    The callback keeps parsing in :mod:`engine.mdimport` where it belongs, so
    this module stays about storage.
    """
    topic = clean_name(topic)
    title = (title or "").strip()
    if not title:
        raise ValueError("A chapter needs a title.")
    with _LOCK, connect() as c:
        if not c.execute("SELECT 1 FROM topics WHERE name = ?", (topic,)).fetchone():
            raise KeyError(f"There is no topic called “{topic}”.")
        num = int(number) if number is not None else _next_number(c, topic)
        cid = _chapter_id(topic, title, num)
        payload = build(title, markdown)
        now = _now()
        c.execute(
            "INSERT INTO chapters (id, topic, number, title, source_md, payload,"
            "                      origin, position, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cid, topic, num, title, markdown, json.dumps(payload), origin,
             _next_position(c, topic), now, now))
    # read it back only once the insert is committed: get_chapter opens its own
    # connection and would see nothing inside this transaction
    return get_chapter(cid)


def update_chapter(cid: str, title: str | None = None, markdown: str | None = None,
                   number: int | None = None, build=None) -> dict:
    with _LOCK, connect() as c:
        row = _row(c.execute("SELECT * FROM chapters WHERE id = ?", (cid,)).fetchone())
        if not row:
            raise KeyError(f"There is no chapter called {cid}.")
        new_title = (title or row["title"]).strip() or row["title"]
        new_md = row["source_md"] if markdown is None else markdown
        new_num = int(number) if number is not None else row["number"]
        payload = row["payload"]
        # Only re-parse when the text actually changed, or when the title did
        # and there is no Markdown to re-parse (imported PDF chapters).
        if build is not None and (markdown is not None or new_title != row["title"]):
            if new_md is not None:
                payload = json.dumps(build(new_title, new_md))
            else:
                # no source: keep the parsed body, just refresh the title
                body = json.loads(payload)
                body["title"] = new_title
                payload = json.dumps(body)
        c.execute(
            "UPDATE chapters SET title = ?, source_md = ?, number = ?, payload = ?,"
            "                    updated_at = ? WHERE id = ?",
            (new_title, new_md, new_num, payload, _now(), cid))
    return get_chapter(cid)


def delete_chapter(cid: str) -> dict:
    with _LOCK, connect() as c:
        row = _row(c.execute("SELECT * FROM chapters WHERE id = ?", (cid,)).fetchone())
        if not row:
            raise KeyError(f"There is no chapter called {cid}.")
        c.execute("DELETE FROM chapters WHERE id = ?", (cid,))
        c.execute("DELETE FROM labs WHERE chapter = ?", (cid,))
        return row


def get_chapter(cid: str) -> dict | None:
    with connect() as c:
        return _row(c.execute("SELECT * FROM chapters WHERE id = ?", (cid,)).fetchone())


def list_chapters(topic: str | None = None) -> list[dict]:
    with connect() as c:
        if topic is None:
            rows = c.execute("SELECT * FROM chapters ORDER BY topic, position, number")
        else:
            rows = c.execute("SELECT * FROM chapters WHERE topic = ?"
                             " ORDER BY position, number", (clean_name(topic),))
        return [_row(r) for r in rows]


def payload_of(row: dict) -> dict:
    """The stored chapter dict, with its stored title/number reapplied."""
    ch = json.loads(row["payload"])
    ch["id"] = row["id"]
    ch["title"] = row["title"]
    ch["number"] = row["number"]
    ch["tab"] = row["topic"]
    ch["imported"] = True          # deletable + editable, unlike ch19–ch21
    ch["editable"] = row["source_md"] is not None
    ch.setdefault("part", "My library")
    ch.setdefault("source", "My library")
    ch.setdefault("exam_topics", [])
    ch.setdefault("lab_ids", [])
    ch.setdefault("summary", [])
    return ch


def import_payload(topic: str, payload: dict, source_md: str | None = None,
                   origin: str = "import") -> dict:
    """Store an already-parsed chapter (what /api/import produces)."""
    topic = clean_name(topic)
    with _LOCK, connect() as c:
        if not c.execute("SELECT 1 FROM topics WHERE name = ?", (topic,)).fetchone():
            now = _now()
            pos = c.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM topics"
                            ).fetchone()[0]
            c.execute("INSERT INTO topics (name, position, created_at, updated_at)"
                      " VALUES (?, ?, ?, ?)", (topic, pos, now, now))
        stripped = _jsonable(payload)
        cid = payload["id"]
        c.execute(
            "INSERT OR REPLACE INTO chapters (id, topic, number, title, source_md,"
            "        payload, origin, position, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cid, topic, int(payload.get("number") or 1), payload["title"],
             source_md, json.dumps(stripped), origin,
             _next_position(c, topic), _now(), _now()))
    return get_chapter(cid)


def _jsonable(obj):
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items() if not callable(v)}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


# ------------------------------------------------------------------ questions
def add_question(chapter: str, q: str, options: list[str], answers: list[int],
                 why: str = "", topic: str = "") -> dict:
    """Store a question someone wrote by hand for a chapter.

    ``answers`` holds one or more option indices, so a multiple-answer question
    is stored the same way a single-answer one is.
    """
    q = (q or "").strip()
    options = [(o or "").strip() for o in (options or [])]
    options = [o for o in options if o]
    answers = sorted({int(a) for a in (answers or [])
                      if isinstance(a, int) or str(a).isdigit()})
    if not q:
        raise ValueError("A question needs some text.")
    if len(options) < 2:
        raise ValueError("Give at least two answer options.")
    # Two identical options give the answer away: "Weight" cannot be right if
    # the same string appears twice.
    _seen_opt = set()
    for o in options:
        if o.lower() in _seen_opt:
            raise ValueError("Give two different answer options — "
                             f"“{o}” appears twice.")
        _seen_opt.add(o.lower())
    if not answers:
        raise ValueError("Mark which option is correct.")
    if any(a < 0 or a >= len(options) for a in answers):
        raise ValueError("The correct answer must be one of the options.")
    with _LOCK, connect() as c:
        # No chapter row is required. The built-in chapters (ch19–ch21) live in
        # code, not in this table, and the whole point of a hand-written
        # question is that it works on any chapter you can open. The caller
        # (app.py) is what knows the chapter exists; it 404s before we get here.
        pos = c.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM questions"
                        " WHERE chapter = ?", (chapter,)).fetchone()[0]
        qid = "uq" + hashlib.sha1(f"{chapter}|{q}|{time.time()}".encode()).hexdigest()[:10]
        now = _now()
        c.execute("INSERT INTO questions (id, chapter, q, options, answers, why, topic,"
                  "        position, created_at, updated_at)"
                  " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                  (qid, chapter, q, json.dumps(options), json.dumps(answers),
                   why.strip(), topic.strip(), pos, now, now))
    return get_question(qid)


def add_questions(chapter: str, items: list[dict],
                  skip_duplicates: bool = True) -> dict:
    """Store many questions for one chapter in a single transaction.

    Each item is what :func:`engine.qbank.parse` produces: ``q``, ``options``,
    ``answers``, and optional ``why``/``topic``/``multi``. Validation is the same
    as :func:`add_question` — this does not take a shortcut, because 200
    questions imported unchecked is 200 chances to ship a wrong answer key.

    Already-present questions (same chapter, same text, case and spacing
    ignored) are skipped by default. Importing the same file twice is a common
    accident, and silently doubling a bank is worse than a no-op.

    Returns ``{"added": [...], "skipped": [...], "errors": [...]}``. A bad item
    does not roll back the good ones: at this size, refusing the whole file
    because question 147 has a typo helps nobody.
    """
    added, skipped, errors = [], [], []
    with _LOCK, connect() as c:
        existing = {r["q"].strip().lower() for r in
                    c.execute("SELECT q FROM questions WHERE chapter = ?",
                              (chapter,)).fetchall()}
        pos = c.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM questions"
                        " WHERE chapter = ?", (chapter,)).fetchone()[0]
        now = _now()
        for index, item in enumerate(items):
            text = (item.get("q") or "").strip()
            options = [(o or "").strip() for o in (item.get("options") or [])]
            options = [o for o in options if o]
            answers = sorted({int(a) for a in (item.get("answers") or [])
                              if isinstance(a, int) or str(a).isdigit()})
            try:
                if not text:
                    raise ValueError("A question needs some text.")
                if len(options) < 2:
                    raise ValueError("Give at least two answer options.")
                seen = set()
                for o in options:
                    if o.lower() in seen:
                        raise ValueError(f"“{o}” appears twice as an option.")
                    seen.add(o.lower())
                if not answers:
                    raise ValueError("Mark which option is correct.")
                if any(a < 0 or a >= len(options) for a in answers):
                    raise ValueError("The correct answer must be one of the options.")
            except ValueError as exc:
                errors.append({"q": text[:120], "error": str(exc)})
                continue

            key = text.lower()
            if key in existing:
                if skip_duplicates:
                    skipped.append({"q": text[:120], "reason": "already in this chapter"})
                    continue
            qid = "uq" + hashlib.sha1(
                f"{chapter}|{text}|{time.time()}|{index}".encode()).hexdigest()[:10]
            c.execute("INSERT INTO questions (id, chapter, q, options, answers, why,"
                      "        topic, position, created_at, updated_at)"
                      "        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (qid, chapter, text, json.dumps(options), json.dumps(answers),
                       (item.get("why") or "").strip(),
                       (item.get("topic") or "").strip(), pos, now, now))
            existing.add(key)
            pos += 1
            added.append({"id": qid, "q": text[:120]})
    return {"added": added, "skipped": skipped, "errors": errors}


def get_question(qid: str) -> dict | None:
    with connect() as c:
        row = _row(c.execute("SELECT * FROM questions WHERE id = ?", (qid,)).fetchone())
    return _question_out(row) if row else None


def _question_out(row: dict) -> dict:
    out = dict(row)
    out["options"] = json.loads(out["options"])
    out["answers"] = json.loads(out["answers"])
    out["kind"] = "authored"          # reads as a hand-written question
    out["mine"] = True                # marks it as user-added in the UI
    # The UI renders radios or checkboxes from `multi`, so it has to be present
    # on every question, not only the ones with several answers.
    out["multi"] = len(out["answers"]) > 1
    return out


def list_questions(chapter: str | None = None) -> list[dict]:
    with connect() as c:
        if chapter is None:
            rows = c.execute("SELECT * FROM questions ORDER BY chapter, position").fetchall()
        else:
            rows = c.execute("SELECT * FROM questions WHERE chapter = ?"
                             " ORDER BY position", (chapter,)).fetchall()
    return [_question_out(_row(r)) for r in rows]


def update_question(qid: str, **fields) -> dict:
    with _LOCK, connect() as c:
        row = _row(c.execute("SELECT * FROM questions WHERE id = ?", (qid,)).fetchone())
        if not row:
            raise KeyError(f"There is no question called {qid}.")
        q = (fields.get("q") or row["q"]).strip()
        options = fields.get("options")
        options = ([str(o).strip() for o in options if str(o).strip()]
                   if options is not None else json.loads(row["options"]))
        answers = fields.get("answers")
        answers = (sorted({int(a) for a in answers}) if answers is not None
                   else json.loads(row["answers"]))
        if not q:
            raise ValueError("A question needs some text.")
        if len(options) < 2:
            raise ValueError("Give at least two answer options.")
        if len({o.lower() for o in options}) != len(options):
            raise ValueError("Give two different answer options.")
        if not answers or any(a < 0 or a >= len(options) for a in answers):
            raise ValueError("Mark which option is correct.")
        c.execute("UPDATE questions SET q = ?, options = ?, answers = ?, why = ?,"
                  "       topic = ?, updated_at = ? WHERE id = ?",
                  (q, json.dumps(options), json.dumps(answers),
                   (fields.get("why") or row["why"] or "").strip(),
                   (fields.get("topic") or row["topic"] or "").strip(),
                   _now(), qid))
    return get_question(qid)


def delete_question(qid: str) -> dict:
    with _LOCK, connect() as c:
        row = _row(c.execute("SELECT * FROM questions WHERE id = ?", (qid,)).fetchone())
        if not row:
            raise KeyError(f"There is no question called {qid}.")
        c.execute("DELETE FROM questions WHERE id = ?", (qid,))
    return _question_out(row)


def questions_for(chapter: str) -> list[dict]:
    """The user's own questions for a chapter, in the shape questions.py wants."""
    out = []
    for row in list_questions(chapter):
        item = {"q": row["q"], "options": row["options"], "answer": row["answers"][0],
                "why": row.get("why") or "Added by you.",
                "topic": row.get("topic") or "My questions",
                "kind": "authored", "id": row["id"], "mine": True,
                "chapter": chapter}
        if len(row["answers"]) > 1:
            item["answers"] = row["answers"]
            item["multi"] = True
        out.append(item)
    return out


def stats() -> dict:
    """What the database holds — shown in the UI footer."""
    with connect() as c:
        topics = c.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
        chaps = c.execute("SELECT COUNT(*) FROM chapters").fetchone()[0]
        qs = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    return {"topics": topics, "chapters": chaps, "questions": qs,
            "path": os.path.basename(DB_PATH),
            "bytes": os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0}


# ----------------------------------------------------------------------- labs
# Labs written in Markdown (engine/labmd.py). Only plain data is stored; the
# callables are rebuilt from it on demand, so nothing here needs migrating when
# the grader changes.
def add_labs(chapter: str, specs: list[dict], replace: bool = True) -> dict:
    """Store parsed lab specs for a chapter. A lab with the same title replaces
    the old one (re-importing an edited file updates it)."""
    added, updated = [], []
    with _LOCK, connect() as c:
        for spec in specs:
            lid = f"my-{hashlib.sha1(chapter.encode()).hexdigest()[:6]}-{spec['slug']}"
            exists = c.execute("SELECT 1 FROM labs WHERE id = ?", (lid,)).fetchone()
            if exists and not replace:
                continue
            c.execute("INSERT OR REPLACE INTO labs (id, chapter, title, spec, created_at) "
                      "VALUES (?,?,?,?,?)",
                      (lid, chapter, spec["title"], json.dumps(spec), _now()))
            (updated if exists else added).append({"id": lid, "title": spec["title"]})
    return {"added": added, "updated": updated}


def list_labs(chapter: str | None = None) -> list[dict]:
    with connect() as c:
        if chapter:
            rows = c.execute("SELECT * FROM labs WHERE chapter = ? ORDER BY created_at, id",
                             (chapter,)).fetchall()
        else:
            rows = c.execute("SELECT * FROM labs ORDER BY created_at, id").fetchall()
    return [{"id": r["id"], "chapter": r["chapter"], "title": r["title"],
             "spec": json.loads(r["spec"])} for r in rows]


def get_lab(lab_id: str) -> dict | None:
    with connect() as c:
        r = c.execute("SELECT * FROM labs WHERE id = ?", (lab_id,)).fetchone()
    return None if r is None else {"id": r["id"], "chapter": r["chapter"],
                                   "title": r["title"], "spec": json.loads(r["spec"])}


def delete_lab(lab_id: str) -> dict:
    with _LOCK, connect() as c:
        row = c.execute("SELECT * FROM labs WHERE id = ?", (lab_id,)).fetchone()
        if not row:
            raise KeyError(f"There is no lab called {lab_id}.")
        c.execute("DELETE FROM labs WHERE id = ?", (lab_id,))
        return {"id": lab_id, "chapter": row["chapter"], "title": row["title"]}
