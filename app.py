"""
CCNP NetSim — ENARSI CLI trainer, Flask edition.

The Python engine keeps topology + session state on the server; the browser is a
thin terminal client. Every command is POSTed, executed server-side, and the
resulting `show` output is returned as JSON.

    python app.py            # http://0.0.0.0:5000
"""
from __future__ import annotations

import os
import json
import secrets
import threading

from flask import Flask, jsonify, render_template, request, session

from engine import chapters, cli, genlabs, labs, model as M
from engine import net as N
from engine.net import MASK32
from engine import library, mdimport, pdfimport, questions as Q

app = Flask(__name__)
app.secret_key = os.environ.get("CCNP_SECRET", secrets.token_hex(24))

# Always pick up template edits, even with debug off. Without this Jinja caches
# the first render and the server silently keeps serving stale HTML.
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.auto_reload = True

# --------------------------------------------------------------------- state
# One in-memory lab instance per browser session id.
_STATE: dict[str, dict] = {}
_LOCK = threading.Lock()

LAB_BY_ID = {lab["id"]: lab for lab in labs.LABS}


def _sid() -> str:
    """Stable per-browser id even if cookies are disabled/unavailable."""
    if "sid" not in session:
        session["sid"] = secrets.token_hex(8)
    return session["sid"]


def _custom_lab(lab_id: str):
    """A lab written in Markdown, rebuilt from its stored spec."""
    from engine import labmd
    row = library.get_lab(lab_id)
    if not row:
        return None
    return labmd.to_lab(row["spec"], chapter=row["chapter"], lab_id=row["id"])


def _load_state(lab_id: str | None = None) -> dict:
    sid = _sid()
    with _LOCK:
        st = _STATE.get(sid)
        if st is None or (lab_id and st["lab"]["id"] != lab_id):
            target = LAB_BY_ID.get(lab_id) if lab_id else labs.LABS[0]
            if target is None and lab_id and lab_id.startswith("my-"):
                target = _custom_lab(lab_id)
            if target is None:
                target = labs.LABS[0]
            topo = labs.build_lab(target)
            st = {
                "lab": target,
                "topo": topo,
                "active": topo["devices"][0]["hostname"],
                "sessions": {},
            }
            _STATE[sid] = st
        return st


def _sess(st: dict, host: str) -> dict:
    if host not in st["sessions"]:
        st["sessions"][host] = cli.new_session(host)
    return st["sessions"][host]


def _shared_ifaces(a: dict, b: dict):
    """Find the interface pair two devices share a subnet on, if any.

    Always returns a pair of (name, config) tuples so callers can unpack.
    """
    for na, ca in a["intf"].items():
        if not ca.get("ip") or not ca.get("adminUp"):
            continue
        for nb, cb in b["intf"].items():
            if not cb.get("ip") or not cb.get("adminUp"):
                continue
            if M.in_subnet(cb["ip"], ca["ip"], ca["pref"]) or \
               M.in_subnet(ca["ip"], cb["ip"], cb["pref"]):
                return (na, ca), (nb, cb)
    return (None, None), (None, None)


def _topology_links(topo: dict) -> list[dict]:
    """Derived links (shared subnet) carrying the interfaces and IPs at each end.

    The canvas used to draw a bare line between two boxes, which told a student
    nothing about which cable to configure. Each link now reports the interface
    name and address on both sides so it can be labelled on the diagram.
    """
    links = []
    devs = topo["devices"]
    for i, a in enumerate(devs):
        for b in devs[i + 1:]:
            (na, ca), (nb, cb) = _shared_ifaces(a, b)
            if not na:
                continue
            links.append({
                "a": a["hostname"], "b": b["hostname"],
                "state": _link_state(topo, a, b),
                "a_intf": na, "b_intf": nb,
                "a_ip": f"{ca['ip']}/{ca['pref']}" if ca.get("ip") else None,
                "b_ip": f"{cb['ip']}/{cb['pref']}" if cb.get("ip") else None,
                "a_ip_only": ca.get("ip"), "b_ip_only": cb.get("ip"),
                "net": _net_of(ca, cb),
            })
    return links


def _net_of(ca: dict, cb: dict) -> str | None:
    """The shared subnet in CIDR form, for a caption under the link."""
    c = ca if ca.get("ip") else cb
    if not c.get("ip") or c.get("pref") is None:
        return None
    bits = (MASK32 << (32 - c["pref"])) & MASK32
    return f"{N.int_to_ip(N.ip_to_int(c['ip']) & bits)}/{c['pref']}"


def _link_state(topo: dict, a: dict, b: dict) -> str | None:
    """'up', 'down', or None when no protocol session was ever attempted."""
    decided = None
    for d, other in ((a, b), (b, a)):
        if d.get("ospf"):
            for adj in M.ospf_adj(topo, d, d["ospf"]["pid"]):
                if adj["nbrDev"]["hostname"] == other["hostname"]:
                    return "up" if adj["state"] == "FULL" else "down"
        if d.get("eigrp"):
            for adj in M.eigrp_adj(topo, d, d["eigrp"]["as"]):
                if adj["nbrDev"]["hostname"] == other["hostname"]:
                    return "up"
        if d.get("bgp"):
            for n in d["bgp"]["neighbors"]:
                sess = M.bgp_session_up(topo, d, n)
                if sess and sess["peer"]["hostname"] == other["hostname"]:
                    return "up"
                decided = decided or "down"
    return decided


def _grade(st: dict) -> list[dict]:
    out = []
    for chk in st["lab"]["checks"]:
        try:
            passed = bool(chk["test"](st["topo"]))
        except Exception:  # noqa: BLE001 - a broken check must not kill grading
            passed = False
        out.append({"id": chk["id"], "desc": chk["desc"], "pass": passed})
    return out


def _serialise(dev: dict) -> dict:
    """Device view for the UI (no callables / no neighbour objects)."""
    return {
        "hostname": dev["hostname"],
        "role": dev.get("role", "router"),
        "x": dev["x"], "y": dev["y"],
        "protocols": [
            *([f"OSPF {dev['ospf']['pid']}"] if dev.get("ospf") else []),
            *([f"EIGRP {dev['eigrp']['as']}"] if dev.get("eigrp") else []),
            *([f"BGP {dev['bgp']['as']}"] if dev.get("bgp") else []),
        ],
        "interfaces": [
            {"name": n, "ip": c.get("ip"), "pref": c.get("pref"),
             "up": bool(c.get("adminUp")), "mask": c.get("mask")}
            for n, c in dev["intf"].items()
        ],
    }


# ----------------------------------------------------------------------- API
@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/labs")
def api_labs():
    return jsonify({"labs": [labs.public_lab(l) for l in labs.LABS]})


@app.post("/api/lab")
def api_select_lab():
    body = request.get_json(silent=True) or {}
    st = _load_state(body.get("lab_id"))
    _sess(st, st["active"])
    return jsonify(_lab_payload(st))


@app.post("/api/reset")
def api_reset():
    body = request.get_json(silent=True) or {}
    st = _load_state(body.get("lab_id") or _current_lab_id())
    # force a rebuild of the current lab
    sid = _sid()
    with _LOCK:
        _STATE.pop(sid, None)
    st = _load_state(st["lab"]["id"])
    _sess(st, st["active"])
    return jsonify(_lab_payload(st))


@app.post("/api/switch")
def api_switch():
    body = request.get_json(silent=True) or {}
    st = _load_state()
    host = body.get("host")
    dev = M.by_name(st["topo"], host)
    if not dev:
        return jsonify({"error": f"unknown device {host}"}), 404
    st["active"] = host
    sess = _sess(st, host)
    return jsonify({
        "active": host,
        "prompt": cli.full_prompt(st["topo"], host, sess),
        "mode": sess["mode"],
        "submode": sess["submode"],
        "hostname": host,
        "interfaces": _serialise(dev)["interfaces"],
        "protocols": _serialise(dev)["protocols"],
        "banner": [
            "CCNP NetSim — virtual IOS console",
            f"Console connection established to {host}.",
            "Press ENTER to get started.",
        ],
    })


@app.post("/api/exec")
def api_exec():
    body = request.get_json(silent=True) or {}
    st = _load_state()
    host = body.get("host") or st["active"]
    line = body.get("line", "")
    if not M.by_name(st["topo"], host):
        return jsonify({"error": f"unknown device {host}"}), 404
    st["active"] = host
    sess = _sess(st, host)

    before = cli.full_prompt(st["topo"], host, sess)
    result = cli.run_command(st["topo"], host, sess, line)
    if "mode" in result:
        sess["mode"] = result["mode"]
        sess["submode"] = result.get("submode")
        sess["submodeId"] = result.get("submodeId", sess.get("submodeId"))
    if line.strip():
        sess["history"].append(line)

    return jsonify({
        "echo": {"prompt": before, "line": line},
        "out": result.get("out", []),
        "err": bool(result.get("err")),
        "caret": result.get("caret"),
        "prompt": cli.full_prompt(st["topo"], host, sess),
        "mode": sess["mode"],
        "submode": sess["submode"],
        "hostname": host,
        "links": _topology_links(st["topo"]),
        "devices": [_serialise(d) for d in st["topo"]["devices"]],
        "checks": _grade(st),
    })


@app.get("/api/grade")
def api_grade():
    st = _load_state()
    checks = _grade(st)
    return jsonify({
        "checks": checks,
        "passed": sum(1 for c in checks if c["pass"]),
        "total": len(checks),
        "links": _topology_links(st["topo"]),
    })


# --------------------------------------------------------------- curriculum
@app.get("/api/chapters")
def api_chapters():
    out = []
    for c in chapters.all_chapters():
        item = {"id": c["id"], "number": c["number"], "title": c["title"],
                "part": c["part"], "source": c["source"],
                "exam_topics": c.get("exam_topics") or [],
                "lab_ids": c.get("lab_ids") or [], "tab": c["tab"],
                "sections": len(c.get("summary") or []),
                "labs": genlabs.labs_for_chapter(c["id"])}
        if c.get("imported"):
            item["imported"] = True
            item["editable"] = bool(c.get("editable"))
        out.append(item)
    return jsonify({"chapters": out, "library": _library_stats()})


# ------------------------------------------------- topics & chapters (my library)
@app.get("/api/topics")
def api_topics():
    """Every topic: the built-in OSPF one plus anything you created."""
    mine = library.list_topics()
    builtin = [{"name": t, "chapters": sum(1 for c in chapters.CHAPTERS if c["tab"] == t),
                "builtin": True}
               for t in {c["tab"] for c in chapters.CHAPTERS}]
    return jsonify({"topics": builtin + mine, "library": _library_stats()})


@app.post("/api/topic")
def api_create_topic():
    body = request.get_json(silent=True) or {}
    try:
        topic = library.create_topic(body.get("name"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"ok": True, "topic": topic}), 201


@app.patch("/api/topic/<path:name>")
def api_rename_topic(name):
    body = request.get_json(silent=True) or {}
    try:
        got = library.rename_topic(name, body.get("name"))
    except KeyError as exc:
        return jsonify({"error": str(exc).strip("'")}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    _rekey_chapter_state(got["renamed_from"], got["name"])
    return jsonify({"ok": True, **got})


@app.post("/api/chapter")
def api_create_chapter():
    """Create a chapter inside one of your topics from Markdown you type."""
    body = request.get_json(silent=True) or {}
    topic = body.get("topic")
    title = (body.get("title") or "").strip()
    md = body.get("markdown") or ""
    if not topic:
        return jsonify({"error": "Choose a topic for this chapter."}), 400
    if not title:
        return jsonify({"error": "Give the chapter a title."}), 400
    try:
        row = library.add_chapter(topic, title, md, mdimport.build_one)
    except KeyError as exc:
        return jsonify({"error": str(exc).strip("'"),
                        "hint": "Create the topic first."}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    _refresh_chapter_scope(row["id"])
    return jsonify({"ok": True, "chapter": _chapter_summary(row),
                    "report": _parse_report(row)}), 201


@app.patch("/api/chapter/<cid>")
def api_update_chapter(cid):
    """Edit a chapter's title, text or position in the topic."""
    if not chapters.is_library_chapter(cid):
        return jsonify({"error": "That chapter is built in and cannot be edited.",
                        "hint": "The shipped OSPF chapters are read-only."}), 403
    body = request.get_json(silent=True) or {}
    try:
        row = library.update_chapter(
            cid, title=body.get("title"),
            markdown=body.get("markdown"),
            number=body.get("number"), build=mdimport.build_one)
    except KeyError as exc:
        return jsonify({"error": str(exc).strip("'")}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    _refresh_chapter_scope(cid)
    return jsonify({"ok": True, "chapter": _chapter_summary(row),
                    "report": _parse_report(row)})


@app.delete("/api/chapter/<cid>")
def api_delete_chapter(cid):
    """Delete one chapter and forget its questions and lab plan."""
    if not chapters.is_library_chapter(cid):
        return jsonify({"error": "That chapter is built in and cannot be deleted.",
                        "hint": "The shipped OSPF chapters are read-only."}), 403
    try:
        row = library.delete_chapter(cid)
    except KeyError as exc:
        return jsonify({"error": str(exc).strip("'")}), 404
    Q.INJECT.get("chapters", {}).pop(cid, None)
    genlabs.CHAPTER_LABS.pop(cid, None)
    genlabs.CHAPTER_PROTOCOL.pop(cid, None)
    return jsonify({"ok": True, "removed": cid, "topic": row["topic"],
                    "remaining": [c["id"] for c in chapters.all_chapters()]})


@app.get("/api/chapter/<cid>/questions")
def api_list_questions(cid):
    """Every question you wrote for this chapter, plus the pool size."""
    ch = chapters.by_id(cid)
    if not ch:
        return jsonify({"error": f"unknown chapter {cid}"}), 404
    mine = library.list_questions(cid)
    pool_size = len(Q.pool(cid, seed=1, generated=Q.TARGET_POOL))
    return jsonify({"chapter": cid, "mine": mine, "pool": pool_size,
                    "generated": max(0, pool_size - len(mine))})


@app.post("/api/chapter/<cid>/questions")
def api_add_question(cid):
    """Add a hand-written question to a chapter's bank."""
    ch = chapters.by_id(cid)
    if not ch:
        return jsonify({"error": f"unknown chapter {cid}"}), 404
    body = request.get_json(silent=True) or {}
    try:
        q = library.add_question(
            cid, body.get("q"), body.get("options"),
            body.get("answers") or [body.get("answer")],
            why=body.get("why") or "", topic=body.get("topic") or "")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except KeyError:
        return jsonify({"error": "That chapter no longer exists."}), 404
    # the pool grew, so a draw can now include it
    _refresh_chapter_scope(cid)
    return jsonify({"ok": True, "question": q,
                    "pool": len(Q.pool(cid, seed=1, generated=Q.TARGET_POOL))}), 201


@app.post("/api/chapter/<cid>/questions/import")
def api_import_questions(cid):
    """Add a whole question bank from one file.

    ``dry_run`` is the default for a first look: it parses and reports without
    writing anything, so 200 questions can be proof-read — how many parsed, what
    was rejected and why — before any of it is committed.
    """
    ch = chapters.by_id(cid)
    if not ch:
        return jsonify({"error": f"unknown chapter {cid}"}), 404

    from engine import qbank

    body = request.get_json(silent=True) or {}
    upload = request.files.get("file")
    if upload is not None and request.form.get("dry_run") in ("1", "true", "True"):
        body["dry_run"] = True      # multipart sends it as a form field

    # Two ways in, one parser: a pasted body, or an uploaded .md/.txt/.docx.
    if upload is not None:
        name = (upload.filename or "").lower()
        raw = upload.read()
        if not raw:
            return jsonify({"error": "The file was empty."}), 400
        if name.endswith(".docx"):
            import tempfile, os
            handle, path = tempfile.mkstemp(suffix=".docx")
            try:
                with os.fdopen(handle, "wb") as fh:
                    fh.write(raw)
                questions, problems = qbank.parse_docx(path)
            except RuntimeError as exc:          # python-docx not installed
                return jsonify({"error": str(exc)}), 400
            finally:
                try:
                    os.unlink(path)
                except OSError:
                    pass
        else:
            questions, problems = qbank.parse(
                raw.decode("utf-8-sig", errors="replace"))
    else:
        text = body.get("text")
        if text is None:
            return jsonify({"error": "Send the bank as `text` or upload a file."}), 400
        if not text.strip():
            return jsonify({"error": "The file was empty."}), 400
        questions, problems = qbank.parse(text)

    if body.get("dry_run"):
        return jsonify({"ok": True, "dry_run": True,
                        "parsed": len(questions), "problems": problems,
                        "sample": questions[:5],
                        "titles": [q["q"][:90] for q in questions[:50]]})

    result = library.add_questions(cid, questions,
                                   skip_duplicates=bool(body.get("skip_duplicates", True)))
    # the pool changed, so a draw can now include them
    _refresh_chapter_scope(cid)
    return jsonify({
        "ok": True,
        "parsed": len(questions),
        "added": len(result["added"]),
        "skipped": len(result["skipped"]),
        "failed": len(result["errors"]) + len(problems),
        "problems": problems,
        "errors": result["errors"],
        "skipped_items": result["skipped"][:20],
        "pool": len(Q.pool(cid, seed=1, generated=Q.TARGET_POOL)),
    })


@app.patch("/api/question/<qid>")
def api_update_question(qid):
    body = request.get_json(silent=True) or {}
    try:
        q = library.update_question(qid, **{k: body[k] for k in
                                            ("q", "options", "answers", "why", "topic")
                                            if k in body})
    except KeyError as exc:
        return jsonify({"error": str(exc).strip("'")}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    _refresh_chapter_scope(q["chapter"])
    return jsonify({"ok": True, "question": q})


@app.delete("/api/question/<qid>")
def api_delete_question(qid):
    try:
        q = library.delete_question(qid)
    except KeyError as exc:
        return jsonify({"error": str(exc).strip("'")}), 404
    _refresh_chapter_scope(q["chapter"])
    return jsonify({"ok": True, "removed": qid})


@app.get("/api/chapter/<cid>/source")
def api_chapter_source(cid):
    """The Markdown behind a chapter, for the editor to reopen."""
    row = library.get_chapter(cid) if chapters.is_library_chapter(cid) else None
    if not row:
        return jsonify({"error": "That chapter is built in and has no editable source."}), 404
    ch = chapters.by_id(cid) or {}
    return jsonify({"id": cid, "title": row["title"], "topic": row["topic"],
                    "number": row["number"], "markdown": row["source_md"] or "",
                    "editable": row["source_md"] is not None,
                    "summary": ch.get("summary") or []})


def _chapter_summary(row):
    ch = chapters.by_id(row["id"]) or {}
    return {"id": row["id"], "number": row["number"], "title": row["title"],
            "topic": row["topic"], "sections": len(ch.get("summary") or []),
            "questions": len(Q.INJECT.get("chapters", {}).get(row["id"], [])),
            "labs": len(genlabs.labs_for_chapter(row["id"])),
            "editable": row["source_md"] is not None}


def _parse_report(row):
    """What the parser made of the stored Markdown, shown under the editor."""
    if not row["source_md"]:
        return {}
    try:
        from engine.mdimport import build_one
        from engine.chapters import all_headings
        ch = build_one(row["title"], row["source_md"])
        heads = all_headings({"summary": ch["summary"]})
        # "sections" counts the ## level only; a chapter written with ### and
        # #### below them holds most of its material in the subsections, so
        # report the whole tree or the number looks wrong next to the question
        # count it produced.
        return {"sections": len(ch["summary"]), "headings": len(heads),
                "words": len(row["source_md"].split()),
                "questions": len(Q.INJECT.get("chapters", {}).get(row["id"], []))}
    except Exception:                                    # noqa: BLE001
        return {}


def _library_stats():
    try:
        return library.stats()
    except Exception:                                    # noqa: BLE001
        return {}


def _refresh_chapter_scope(cid):
    """Re-derive this chapter's quiz bank and lab menu after an edit."""
    ch = chapters.by_id(cid)
    if not ch:
        return
    from engine.pdfimport import _lab_templates_for, questions_from_nodes
    from engine.mdimport import build_question_bank, draft_questions

    # Merge every source so a draw is not limited to a handful: the drafted
    # questions (best wording), then the fact-level bank (breadth), then the
    # generic section draft. Dedupe by question text — a bank that repeats
    # itself would make every quiz feel the same.
    # Ask for the whole bank, not the default cut: a chapter added by hand should
    # start with everything its text can support (~100+), not the first 40.
    qs = []
    for make in (draft_questions,
                 lambda c: build_question_bank(c, max_q=250),
                 lambda c: questions_from_nodes([c])):
        try:
            qs.extend(make(ch))
        except Exception:                                # noqa: BLE001
            continue
    seen, merged = set(), []
    for q in qs:
        text = (q.get("q") or "").strip()
        if text and text not in seen:
            seen.add(text)
            merged.append(q)
    qs = merged
    Q.INJECT.setdefault("chapters", {})[cid] = qs
    plan = _lab_templates_for(ch, qs)
    if plan:
        genlabs.CHAPTER_LABS[cid] = list(plan)
    else:
        genlabs.CHAPTER_LABS.pop(cid, None)
    proto = genlabs.detect_protocol(ch)
    if proto:
        genlabs.CHAPTER_PROTOCOL[cid] = proto
    else:
        genlabs.CHAPTER_PROTOCOL.pop(cid, None)
    return qs


def _rekey_chapter_state(old_topic, new_topic):
    """A renamed topic does not change chapter ids, but stored state may."""
    for c in chapters.CHAPTERS:
        if c.get("tab") == old_topic:
            c["tab"] = new_topic


@app.get("/api/chapter/<cid>")
def api_chapter(cid):
    ch = chapters.by_id(cid)
    if not ch:
        return jsonify({"error": f"unknown chapter {cid}"}), 404
    payload = dict(ch)
    # The chapter's menu is the only place labs are launched from now: fixed
    # hand-written labs first, then the generated ones.
    fixed = [{"id": l["id"], "label": l["title"].replace("Lab ", ""),
              "title": l["title"], "fixed": True}
             for l in labs.labs_for_chapter(cid)]
    mine = [{"id": r["id"], "label": r["title"], "title": r["title"], "fixed": True,
             "mine": True} for r in library.list_labs(cid)]
    payload["labs"] = fixed + mine + [dict(l, fixed=False) for l in genlabs.labs_for_chapter(cid)]
    return jsonify(payload)


@app.post("/api/chapter/<cid>/labs/import")
def api_import_labs(cid):
    """Add labs written in Markdown to a chapter.

    Send ``text`` (JSON) or upload ``file``. ``dry_run`` parses, builds and
    reports without saving, so a file can be proof-read first.
    """
    from engine import labmd
    if not chapters.by_id(cid):
        return jsonify({"error": f"unknown chapter {cid}"}), 404
    upload = request.files.get("file")
    body = request.get_json(silent=True) or {}
    if upload is not None:
        raw = upload.read()
        if not raw:
            return jsonify({"error": "The file was empty."}), 400
        text = raw.decode("utf-8-sig", errors="replace")
        dry = request.form.get("dry_run") in ("1", "true", "True")
    else:
        text = body.get("text")
        if not text or not text.strip():
            return jsonify({"error": "Send the lab as `text` or upload a file."}), 400
        dry = bool(body.get("dry_run"))
    specs, problems = labmd.parse(text)
    summary = [{"title": s["title"], "devices": len(s["devices"]),
                "tasks": len(s["tasks"]), "checks": len(s["checks"])} for s in specs]
    if dry:
        return jsonify({"ok": True, "dry_run": True, "parsed": len(specs),
                        "labs": summary, "problems": problems})
    res = library.add_labs(cid, specs) if specs else {"added": [], "updated": []}
    return jsonify({"ok": True, "parsed": len(specs), "added": len(res["added"]),
                    "updated": len(res["updated"]), "failed": len(problems),
                    "problems": problems, "labs": summary})


@app.delete("/api/lab/custom/<lab_id>")
def api_delete_custom_lab(lab_id):
    try:
        row = library.delete_lab(lab_id)
    except KeyError as exc:
        return jsonify({"error": str(exc).strip("'")}), 404
    with _LOCK:
        for sid, st in list(_STATE.items()):
            if isinstance(st, dict) and st.get("lab", {}).get("id") == lab_id:
                _STATE.pop(sid, None)
    return jsonify({"ok": True, "removed": row})


@app.get("/api/quiz/<cid>")
def api_quiz(cid):
    """Draw a fresh random quiz. `count` and `seed` are optional."""
    ch = chapters.by_id(cid)
    if not ch:
        return jsonify({"error": f"unknown chapter {cid}"}), 404
    count = min(max(int(request.args.get("count", 10)), 1), 40)
    seed = request.args.get("seed")
    seed = int(seed) if seed not in (None, "") else None
    # A chapter restored from the database has no bank in memory after a
    # restart; rebuild it from its own notes rather than serving an empty quiz.
    if cid not in Q.INJECT.get("chapters", {}) and chapters.is_library_chapter(cid):
        _refresh_chapter_scope(cid)
    qs = Q.serve(cid, count=count, seed=seed)
    # never ship the answer key to the browser
    public = []
    for q in qs:
        want = q.get("answers") or [q["answer"]]
        item = {k: v for k, v in q.items() if k not in ("answer", "answers", "why")}
        # The UI needs to know HOW MANY to pick, never WHICH ones.
        item["multi"] = len(want) > 1
        item["picks"] = len(want)
        public.append(item)
    _STATE.setdefault(_sid(), {})["quiz"] = {q["id"]: q for q in qs}
    return jsonify({"chapter": cid, "count": len(public), "questions": public})


@app.post("/api/quiz/check")
def api_quiz_check():
    """Grade against the server-side copy of the quiz that was served."""
    body = request.get_json(silent=True) or {}
    answers = body.get("answers") or {}
    st = _STATE.get(_sid()) or {}
    served = st.get("quiz") or {}
    if not served:
        return jsonify({"error": "no quiz in progress"}), 409

    results, correct = [], 0
    for qid, spec in served.items():
        chosen = answers.get(qid)
        want = spec.get("answers") or [spec["answer"]]
        ok = isinstance(chosen, list) and sorted(chosen) == sorted(want)
        correct += bool(ok)
        results.append({
            "id": qid, "correct": bool(ok), "want": want,
            "chose": chosen, "why": spec["why"], "q": spec["q"],
            "options": spec["options"],
        })
    return jsonify({"correct": correct, "total": len(served),
                    "pct": round(100 * correct / max(1, len(served))),
                    "results": results})


@app.post("/api/lab/generate")
def api_lab_generate():
    """Build a random lab from a template and load it as the active lab."""
    body = request.get_json(silent=True) or {}
    template = body.get("template")
    chapter = body.get("chapter")
    avoid = body.get("avoid")

    # A chapter may only hand out the labs it teaches. Silently substituting a
    # different template is how a Ch21 student ends up looking at a Ch19 lab.
    if chapter:
        offered = genlabs.lab_pool(chapter)
        if not offered:
            return jsonify({"error": f"chapter {chapter} offers no generated labs"}), 400
        if template is not None and template not in offered:
            return jsonify({"error": f"{template!r} is not a lab in {chapter}"}), 400
        if template is None:
            choices = [t for t in offered if t != avoid] or list(offered)
            template = secrets.choice(choices)
    template = template or "gen-ospf-single-area"
    seed = body.get("seed")
    if seed in ("", None):
        seed = secrets.randbelow(10**6)
    try:
        seed = int(seed)
    except (TypeError, ValueError):
        return jsonify({"error": "seed must be an integer"}), 400

    try:
        lab = genlabs.generate(template, seed=seed)
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404

    sid = _sid()
    topo = labs.build_lab(lab)
    with _LOCK:
        _STATE[sid] = {
            "lab": lab, "topo": topo,
            "active": topo["devices"][0]["hostname"], "sessions": {},
        }
    _sess(_STATE[sid], _STATE[sid]["active"])
    payload = _lab_payload(_STATE[sid])
    payload["seed"] = seed
    payload["template"] = template
    payload["generated"] = True
    return jsonify(payload)


# ------------------------------------------------------------------- import
IMPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imports")
MAX_PDF_BYTES = 40 * 1024 * 1024


@app.get("/api/import/info")
def api_import_info():
    """What the uploader tells the student before they pick a file."""
    try:
        pdfimport._load_engine()
        reader = True
        reader_name = pdfimport._load_engine().__name__
    except pdfimport.PDFEngineMissing:
        reader = False
        reader_name = None
    return jsonify({
        "reader_ready": reader,
        "reader": reader_name,
        "max_mb": MAX_PDF_BYTES // (1024 * 1024),
        "accepts": ".md,.markdown,.txt,application/pdf,.pdf",
        "preferred": "markdown",
        "tips": [
            "Recommended: Markdown. # = chapter, ## = section, ### = sub-section. "
            "Structure is explicit, so nothing has to be guessed.",
            "Put ASCII topology diagrams and command output in fenced ``` blocks "
            "so they are kept as diagrams instead of read as headings.",
            "Best: export the PDF with bookmarks/outline (Word: Heading 1/2/3 then "
            "Export as PDF with \u201cCreate bookmarks using: Headings\u201d).",
            "Good: consistent font sizes, headings at least ~20% larger than body "
            "text and on their own line.",
            "Workable: numbered headings such as 1.2.3 when every heading uses the "
            "same font size.",
            "Contents pages and part dividers are detected and skipped automatically.",
            "Scanned PDFs (images with no text layer) cannot be read \u2014 run OCR first.",
        ],
        "imported": [c["id"] for c in chapters.CHAPTERS if c.get("imported")],
    })


ACCEPTS = (".md", ".markdown", ".mdown", ".txt", ".pdf")
MD_EXT = (".md", ".markdown", ".mdown", ".txt")


@app.post("/api/import")
def api_import():
    """Upload Markdown or a PDF and turn it into chapters + quizzes + labs.

    Markdown is the recommended format: its structure is explicit, so nothing
    has to be guessed and ASCII topology art stays in a code block instead of
    being mistaken for headings.
    """
    f = request.files.get("file")
    name = (f.filename or "") if f else ""
    low = name.lower()
    if not f:
        return jsonify({"error": "Choose a file to upload."}), 400
    if not low.endswith(ACCEPTS):
        return jsonify({"error": "Upload a Markdown file (.md) or a PDF (.pdf)."}), 400

    raw = f.read()
    if not raw:
        return jsonify({"error": "That file is empty."}), 400
    is_pdf = low.endswith(".pdf")
    limit = MAX_PDF_BYTES if is_pdf else 8 * 1024 * 1024
    if len(raw) > limit:
        return jsonify({"error": f"That file is larger than {limit // (1024 * 1024)} MB."}), 413
    if is_pdf and not raw[:5].startswith(b"%PDF"):
        return jsonify({"error": "That does not look like a PDF (missing %PDF header)."}), 400

    title = (request.form.get("title") or "").strip() or \
        os.path.splitext(os.path.basename(name))[0]
    try:
        if is_pdf:
            result = pdfimport.import_pdf(raw, fallback_title=title)
        else:
            result = mdimport.import_markdown(raw, fallback_title=title)
    except pdfimport.PDFEngineMissing as exc:
        return jsonify({
            "error": "The PDF reader is not installed on the server.",
            "howto": "Run:  pip install -r requirements.txt",
            "detail": exc.detail or str(exc),
            "missing_dependency": "pymupdf",
        }), 503
    except Exception as exc:                              # noqa: BLE001
        return jsonify({"error": f"Could not read that file: {exc}"}), 422

    made = result["chapters"]
    if not made:
        return jsonify({
            "error": "No chapters or headings were found in that file.",
            "report": result["report"],
        }), 422

    with _LOCK:
        Q.INJECT.setdefault("chapters", {})
        for cid, qs in result["questions"].items():
            Q.INJECT["chapters"][cid] = qs
        replaced = {c["id"] for c in made}
        chapters.CHAPTERS[:] = [c for c in chapters.CHAPTERS if c["id"] not in replaced]
        chapters.CHAPTERS.extend(made)
        for cid in result["lab_plan"]:
            genlabs.CHAPTER_LABS[cid] = list(result["lab_plan"][cid])
            proto = genlabs.detect_protocol(next(c for c in made if c["id"] == cid))
            if proto:
                genlabs.CHAPTER_PROTOCOL[cid] = proto
        # keep the parsed chapters in the database so they survive a restart
        for c in made:
            try:
                library.import_payload(title, c)
            except Exception:                            # noqa: BLE001
                pass                                     # never fail the upload on this
        try:
            os.makedirs(IMPORT_DIR, exist_ok=True)
            with open(os.path.join(IMPORT_DIR, f"{result['token']}.json"), "w") as fh:
                json.dump({"chapters": _strip_callables(made),
                           "questions": result["questions"],
                           "lab_plan": result["lab_plan"],
                           "protocol": {cid: genlabs.chapter_protocol(cid)
                                        for cid in result["lab_plan"]},
                           "report": result["report"]}, fh, indent=1)
        except Exception:                                 # noqa: BLE001
            pass                                          # best effort only

    return jsonify({
        "ok": True,
        "token": result["token"],
        "format": "pdf" if is_pdf else "markdown",
        "report": result["report"],
        "chapters": [
            {"id": c["id"], "number": c["number"], "title": c["title"],
             "sections": len(c["summary"]),
             "headings": len(list(chapters.all_headings(c))),
             "questions": len(result["questions"].get(c["id"], [])),
             "labs": len(result["lab_plan"].get(c["id"], []))}
            for c in made
        ],
    })


@app.delete("/api/topic/<path:name>")
def api_delete_topic(name):
    """Delete a topic and everything in it.

    Two kinds of topic exist: the built-in OSPF one (protected) and any topic
    you created, whether you wrote its chapters by hand or imported them.
    """
    name = (name or "").strip()
    if not name:
        return jsonify({"error": "Which topic?"}), 400

    with _LOCK:
        doomed = [c for c in chapters.CHAPTERS
                  if (c.get("tab") or "OSPF") == name and c.get("imported")]
        removed = [c["id"] for c in doomed]
        chapters.CHAPTERS[:] = [c for c in chapters.CHAPTERS if c["id"] not in removed]

        mine = False
        try:
            removed += library.delete_topic(name)
            mine = True
        except KeyError:
            pass
        except Exception:                                # noqa: BLE001
            pass

        if not removed and not mine:
            builtin = any((c.get("tab") or "OSPF") == name for c in chapters.CHAPTERS)
            return jsonify({
                "error": f"\u201c{name}\u201d is not a topic you can delete.",
                "hint": ("The built-in OSPF chapters cannot be deleted."
                         if builtin else f"There is no topic called \u201c{name}\u201d."),
            }), 404

        for cid in removed:
            Q.INJECT.get("chapters", {}).pop(cid, None)
            genlabs.CHAPTER_LABS.pop(cid, None)
            genlabs.CHAPTER_PROTOCOL.pop(cid, None)
        # delete any saved parse too, so a restart does not resurrect it
        for token in {cid.split("-")[0].removeprefix("imp") for cid in removed}:
            path = os.path.join(IMPORT_DIR, f"{token}.json")
            try:
                os.remove(path)
            except OSError:
                pass

    return jsonify({"ok": True, "removed": sorted(removed),
                    "remaining": [c["id"] for c in chapters.all_chapters()]})


def _strip_callables(obj):
    """Chapters hold only data today; guard the JSON write anyway."""
    if isinstance(obj, dict):
        return {k: _strip_callables(v) for k, v in obj.items() if not callable(v)}
    if isinstance(obj, list):
        return [_strip_callables(v) for v in obj]
    return obj


@app.post("/api/complete")
def api_complete():
    """IOS-style Tab completion for the current word, context aware."""
    body = request.get_json(silent=True) or {}
    st = _load_state()
    host = body.get("host") or st["active"]
    line = body.get("line", "")
    sess = _sess(st, host)

    words = line.split()
    partial = words[-1].lower() if words and not line.endswith(" ") else ""
    prefix_words = [w.lower() for w in (words[:-1] if partial else words)]

    mode = sess["mode"]
    sub = None
    if mode == "config":
        sub = {
            "interface": "interface", "router-ospf": "router-ospf",
            "router-eigrp": "router-eigrp", "router-bgp": "router-bgp",
            "line": "line", "vlan": "vlan", "ip": "ip",
            "acl-std": "acl", "acl-ext": "acl",
        }.get(sess.get("submode"))

    options: list[str] = []
    for pat, _handler in cli.cmds_for("config" if mode == "config" else mode, sub):
        # the pattern must be compatible with everything typed so far
        if len(pat) < (len(prefix_words) + 1):
            continue
        ok = True
        for i, w in enumerate(prefix_words):
            lit = pat[i].strip("{}")
            if lit.startswith(":"):
                continue
            if not (cli.expand(w) == lit.lower() or lit.lower().startswith(cli.expand(w))):
                ok = False
                break
        if not ok:
            continue
        lit = pat[len(prefix_words)].strip("{}")
        if lit.startswith(":"):
            continue
        if lit.lower().startswith(partial) and lit not in options:
            options.append(lit)

    options.sort()
    completion = None
    if len(options) == 1:
        head = line[: len(line) - len(partial)].rstrip()
        completion = (head + " " if head else "") + options[0]
    return jsonify({"options": options, "completion": completion})


@app.get("/api/state")
def api_state():
    st = _load_state()
    return jsonify(_lab_payload(st))


def _current_lab_id():
    sid = _sid()
    st = _STATE.get(sid)
    return st["lab"]["id"] if st else None


def _lab_payload(st: dict) -> dict:
    topo = st["topo"]
    host = st["active"]
    sess = _sess(st, host)
    return {
        "lab": labs.public_lab(st["lab"]),
        "active": host,
        "devices": [_serialise(d) for d in topo["devices"]],
        "links": _topology_links(topo),
        "checks": _grade(st),
        "prompt": cli.full_prompt(topo, host, sess),
        "mode": sess["mode"],
        "banner": [
            "CCNP NetSim — virtual IOS console",
            f"Console connection established to {host}.",
            "Press ENTER to get started.",
        ],
    }


@app.after_request
def _no_cache(resp):
    """This is a dev tool under active editing: never let the browser cache the
    page, or a fix can appear not to have landed."""
    if resp.mimetype == "text/html":
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
        resp.headers["Expires"] = "0"
    return resp


@app.errorhandler(404)
def _nf(_):
    return jsonify({"error": "not found"}), 404


def _startup_check():
    """Warn once, at boot, if PDF import will not work.

    A missing reader used to surface only when a student picked a file, as a
    generic "could not read that PDF". Saying it on the console is kinder.
    """
    try:
        mod = pdfimport._load_engine()
        print(f" * PDF import: ready ({mod.__name__})", flush=True)
    except pdfimport.PDFEngineMissing:
        print(" * PDF import: DISABLED - the PyMuPDF package is missing.",
              flush=True)
        print("   Fix with:  pip install -r requirements.txt", flush=True)
        print("   (the package is 'pymupdf'; 'pip install fitz' cannot work -",
              flush=True)
        print("    that PyPI name was deactivated by its author)", flush=True)


if __name__ == "__main__":
    _startup_check()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=bool(os.environ.get("DEBUG")))
