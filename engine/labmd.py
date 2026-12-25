"""Write your own labs in Markdown.

One file may hold several labs. Each lab starts with a ``# `` heading::

    # Lab: OSPF area mismatch
    Difficulty: Core skill
    Minutes: 20
    Blueprint: ENARSI 3.2

    ## Brief
    R2 and R3 are stuck. Find out why and fix it.

    ## Topology
    R1: router @ 120,90
      Loopback0: 10.10.10.10/32
      GigabitEthernet0/0: 10.12.0.1/24
    R2: router @ 340,90
      GigabitEthernet0/0: 10.12.0.2/24
      GigabitEthernet0/1: 10.23.0.2/24 mtu 1500

    ## Preconfig
    ### R1
    ```
    router ospf 1
     network 10.12.0.0 0.0.0.255 area 0
    ```

    ## Tasks
    - Bring the R2-R3 adjacency to FULL.

    ## Hint
    Compare the area on both ends.

    ## Solution
    ```
    ! R2
    conf t
    ...
    ```

    ## Checks
    - R1 has a FULL neighbor :: ospf-neighbors R1 >= 1
    - R1 can reach R3's loopback :: reach R1 10.33.33.33
    - R3 learns R1's loopback by OSPF :: route R3 10.10.10.10/32 ospf
    - Area 1 shows on R2 :: output R2: show ip ospf interface brief => \\s1\\s
    - No area 5 left :: no-output R2: show running-config => area 5
    - Config has it :: config R1 => default-information originate

Interfaces and links
    Links are discovered from shared subnets, exactly as in the built-in labs.

Preconfig
    Ordinary IOS commands, run through the same engine you type into, so a
    preconfig line that the simulator would reject is reported at import time
    rather than silently doing nothing.

Checks
    The text after ``::`` is one of:

    ``ospf-neighbors HOST [>=|==|<=|>|<] N``   FULL OSPF neighbours
    ``reach HOST IP``                           HOST can reach IP
    ``route HOST NET/LEN PROTO``                route learned via ospf/eigrp/bgp/static
    ``output HOST: COMMAND => REGEX``           a show command's output matches
    ``no-output HOST: COMMAND => REGEX``        ... does NOT match
    ``config HOST => REGEX``                    running-config matches
    ``no-config HOST => REGEX``                 running-config does NOT match
"""
from __future__ import annotations

import re

from . import cli, model as M

__all__ = ["parse", "to_lab", "validate"]

_HEAD = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_IP = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})/(\d{1,2})$")
_OPS = {">=": lambda a, b: a >= b, "==": lambda a, b: a == b,
        "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
        "<": lambda a, b: a < b}
_SKIP_PRE = {"enable", "conf t", "configure terminal", "end", "exit", "en"}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "lab"


def _valid_ip(cidr: str) -> bool:
    m = _IP.match(cidr)
    return bool(m) and all(0 <= int(g) <= 255 for g in m.groups()[:4]) \
        and 0 <= int(m.group(5)) <= 32


def _items(lines: list[str]) -> list[str]:
    out = []
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        s = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", s)
        out.append(s)
    return out


def _code_or_lines(lines: list[str]) -> list[str]:
    """Contents of the fenced block(s) if any, otherwise every non-blank line."""
    fenced, inside, got = [], False, False
    for ln in lines:
        if ln.strip().startswith("```"):
            inside, got = not inside, True
            continue
        if inside:
            fenced.append(ln.rstrip())
    if got:
        return fenced
    return [ln.rstrip() for ln in lines if ln.strip()]


# ---------------------------------------------------------------- parsing
def _split_labs(md: str):
    """[(title, start_line_no, [lines])], ignoring '#' inside fenced blocks."""
    labs, cur, fence = [], None, False
    for no, ln in enumerate(md.replace("\r\n", "\n").split("\n"), 1):
        if ln.strip().startswith("```"):
            fence = not fence
        m = None if fence else _HEAD.match(ln)
        if m and len(m.group(1)) == 1:
            title = re.sub(r"^(?:lab\s*\d*\s*[:\-—.]\s*)", "", m.group(2), flags=re.I) or m.group(2)
            cur = (title.strip(), no, [])
            labs.append(cur)
        elif cur is not None:
            cur[2].append(ln)
    return labs


def _sections(lines: list[str]):
    """meta lines, then {name: [lines]} for '##' sections ('###' stays inside)."""
    meta, secs, cur, fence = [], {}, None, False
    for ln in lines:
        if ln.strip().startswith("```"):
            fence = not fence
        m = None if fence else _HEAD.match(ln)
        if m and len(m.group(1)) == 2:
            cur = m.group(2).strip().lower()
            secs.setdefault(cur, [])
        elif cur is None:
            meta.append(ln)
        else:
            secs[cur].append(ln)
    return meta, secs


def _parse_topology(lines, problems, where):
    devices, cur = [], None
    for ln in lines:
        s = re.sub(r"^\s*[-*+]\s+", "", ln).strip()
        if not s:
            continue
        m = re.match(r"^([A-Za-z][^\s:]*)\s*:\s*(.*)$", s)
        if not m:
            problems.append(f"{where}: cannot read topology line {s!r}")
            continue
        name, rest = m.group(1), m.group(2).strip()
        dm = re.match(r"^(router|switch)\b\s*(?:@\s*(\d+)\s*,\s*(\d+))?\s*$", rest, re.I)
        if dm:
            n = len(devices)
            cur = {"hostname": name, "role": dm.group(1).lower(),
                   "x": int(dm.group(2)) if dm.group(2) else 120 + 220 * (n % 4),
                   "y": int(dm.group(3)) if dm.group(3) else 90 + 150 * (n // 4),
                   "intf": {}}
            if any(d["hostname"] == name for d in devices):
                problems.append(f"{where}: device {name} is defined twice")
            devices.append(cur)
            continue
        if cur is None:
            problems.append(f"{where}: interface {name!r} appears before any device")
            continue
        im = re.match(r"^(\S+?)(?:\s+mtu\s+(\d+))?$", rest, re.I)
        ip = im.group(1) if im else rest
        if not _valid_ip(ip):
            problems.append(f"{where}: {cur['hostname']} {name}: {rest!r} is not a.b.c.d/len")
            continue
        conf = {"ip": ip}
        if im and im.group(2):
            conf["mtu"] = int(im.group(2))
        cur["intf"][name] = conf
    return devices


def _parse_preconfig(lines):
    out, host, buf = {}, None, []

    def flush():
        if host is not None:
            cmds = [c for c in _code_or_lines(buf)
                    if c.strip() and not c.strip().startswith("!")
                    and c.strip().lower() not in _SKIP_PRE]
            out.setdefault(host, []).extend(cmds)

    for ln in lines:
        m = _HEAD.match(ln)
        if m and len(m.group(1)) >= 3:
            flush()
            host, buf = m.group(2).strip(), []
        else:
            buf.append(ln)
    flush()
    return out


_CHK = [
    (re.compile(r"^(?:ospf-)?neighbors?\s+(\S+)(?:\s*(>=|==|<=|>|<)\s*(\d+))?\s*$", re.I), "nbr"),
    (re.compile(r"^reach\s+(\S+)\s+(\d+\.\d+\.\d+\.\d+)\s*$", re.I), "reach"),
    (re.compile(r"^route\s+(\S+)\s+(\d+\.\d+\.\d+\.\d+)/(\d+)\s+(\w+)\s*$", re.I), "route"),
    (re.compile(r"^(no-)?output\s+(\S+?)\s*:\s*(.+?)\s*=>\s*(.+?)\s*$", re.I), "output"),
    (re.compile(r"^(no-)?config\s+(\S+)\s*=>\s*(.+?)\s*$", re.I), "config"),
]


def _parse_check(text, problems, where):
    desc, sep, expr = text.partition("::")
    if not sep:
        problems.append(f"{where}: check {text!r} needs '<description> :: <test>'")
        return None
    desc, expr = desc.strip(), expr.strip()
    for rx, kind in _CHK:
        m = rx.match(expr)
        if not m:
            continue
        g = m.groups()
        if kind == "nbr":
            return {"desc": desc, "kind": kind, "host": g[0],
                    "op": g[1] or ">=", "n": int(g[2]) if g[2] else 1}
        if kind == "reach":
            return {"desc": desc, "kind": kind, "host": g[0], "ip": g[1]}
        if kind == "route":
            return {"desc": desc, "kind": kind, "host": g[0], "net": g[1],
                    "pref": int(g[2]), "proto": g[3].lower()}
        if kind == "output":
            cmd, pat = g[2], g[3]
            chk = {"desc": desc, "kind": "output", "neg": bool(g[0]),
                   "host": g[1], "cmd": cmd, "re": pat}
        else:
            chk = {"desc": desc, "kind": "output", "neg": bool(g[0]), "host": g[1],
                   "cmd": "show running-config", "re": g[2]}
        try:
            re.compile(chk["re"])
        except re.error as exc:
            problems.append(f"{where}: bad regex {chk['re']!r} ({exc})")
            return None
        return chk
    problems.append(f"{where}: unknown check {expr!r}")
    return None


def parse(md: str):
    """Markdown -> ([lab spec dicts], [problem strings]). Never raises on bad input."""
    labs, problems = [], []
    found = _split_labs(md or "")
    if not found:
        return [], ["No lab found: start each lab with a line like  # Lab: My title"]
    seen = set()
    for title, line_no, body in found:
        where = f"line {line_no} ({title})"
        mine: list[str] = []
        meta, secs = _sections(body)
        info = {}
        for ln in meta:
            m = re.match(r"^\s*(difficulty|minutes|blueprint)\s*:\s*(.+?)\s*$", ln, re.I)
            if m:
                info[m.group(1).lower()] = m.group(2)
        topo = _parse_topology(secs.get("topology", []), mine, where)
        if not topo:
            mine.append(f"{where}: a lab needs a '## Topology' with at least one device")
        pre = _parse_preconfig(secs.get("preconfig", []))
        for h in pre:
            if not any(d["hostname"] == h for d in topo):
                mine.append(f"{where}: preconfig is for unknown device {h!r}")
        checks = []
        for i, item in enumerate(_items(secs.get("checks", [])), 1):
            c = _parse_check(item, mine, where)
            if c:
                c["id"] = f"c{i}"
                if not any(d["hostname"] == c["host"] for d in topo):
                    mine.append(f"{where}: check {c['desc']!r} names unknown device {c['host']!r}")
                checks.append(c)
        if not checks and not mine:
            mine.append(f"{where}: add a '## Checks' list so the lab can be graded")
        brief = " ".join(s.strip() for s in _code_or_lines(secs.get("brief", [])))
        minutes = info.get("minutes", "20")
        spec = {
            "title": title, "difficulty": info.get("difficulty", "Custom"),
            "blueprint": info.get("blueprint", "My lab"),
            "minutes": int(re.sub(r"\D", "", minutes) or 20),
            "brief": brief or title,
            "devices": topo, "preconfig": pre,
            "tasks": _items(secs.get("tasks", [])),
            "hint": " ".join(s.strip() for s in secs.get("hint", []) if s.strip()),
            "solution": _code_or_lines(secs.get("solution", [])),
            "checks": checks,
        }
        slug = _slug(title)
        n = 2
        base = slug
        while slug in seen:
            slug, n = f"{base}-{n}", n + 1
        seen.add(slug)
        spec["slug"] = slug
        if mine:
            problems.extend(mine)
            continue
        bad = validate(spec)
        if bad:
            problems.extend(f"{where}: {b}" for b in bad)
            continue
        labs.append(spec)
    return labs, problems


# ------------------------------------------------------------ build & test
def _apply_preconfig(devices: list[dict], pre: dict) -> list[str]:
    """Run preconfig through the CLI. Returns the commands the engine rejected."""
    topo = {"devices": devices}
    rejected = []
    for host, cmds in pre.items():
        sess = cli.new_session(host)
        for line in ("enable", "configure terminal", *cmds):
            r = cli.run_command(topo, host, sess, line)
            for k in ("mode", "submode", "submodeId"):
                if k in r:
                    sess[k] = r[k]
            if r.get("err"):
                rejected.append(f"{host}: {line.strip()}  ->  {' '.join(r.get('out') or ['rejected'])}")
    return rejected


def validate(spec: dict) -> list[str]:
    """Build the lab once and make sure its preconfig is accepted."""
    try:
        lab = to_lab(spec, chapter="x", lab_id="x")
        topo = M.init_lab(lab["topology"])
        return [f"preconfig rejected: {r}" for r in lab.get("_rejected", [])] or \
            ([] if topo else ["could not build topology"])
    except Exception as exc:  # noqa: BLE001
        return [f"could not build the lab: {type(exc).__name__}: {exc}"]


def _make_test(c: dict):
    k = c["kind"]
    if k == "nbr":
        op = _OPS[c["op"]]
        return lambda t: op(sum(1 for n in M.ospf_neighbors(t, M.by_name(t, c["host"]))
                                if n["state"] == "FULL"), c["n"])
    if k == "reach":
        return lambda t: M.can_reach(t, M.by_name(t, c["host"]), c["ip"])
    if k == "route":
        return lambda t: M.route_via_protocol(t, M.by_name(t, c["host"]), c["net"],
                                              c["pref"], c["proto"])
    rx = re.compile(c["re"], re.M)

    def test(t):
        sess = cli.new_session(c["host"])
        sess["mode"] = "privileged"
        out = cli.run_command(t, c["host"], sess, c["cmd"]).get("out") or []
        hit = bool(rx.search("\n".join(out)))
        return (not hit) if c["neg"] else hit
    return test


def to_lab(spec: dict, chapter: str, lab_id: str) -> dict:
    """spec (plain data) -> the lab dict the rest of the app already understands."""
    pre = spec.get("preconfig") or {}
    rejected: list[str] = []

    def preconfig(devices):
        rejected[:] = _apply_preconfig(devices, pre)

    devs = [{"hostname": d["hostname"], "x": d["x"], "y": d["y"], "role": d["role"],
             "intf": {k: dict(v) for k, v in d["intf"].items()}}
            for d in spec["devices"]]
    lab = {
        "id": lab_id, "chapter": chapter, "custom": True,
        "title": spec["title"], "difficulty": spec["difficulty"],
        "blueprint": spec["blueprint"], "minutes": spec["minutes"],
        "brief": spec["brief"], "tasks": spec["tasks"], "hint": spec["hint"],
        "solution": spec["solution"],
        "topology": {"devices": devs, **({"preconfig": preconfig} if pre else {})},
        "checks": [{"id": c["id"], "desc": c["desc"], "test": _make_test(c)}
                   for c in spec["checks"]],
        "_rejected": rejected,
    }
    return lab
