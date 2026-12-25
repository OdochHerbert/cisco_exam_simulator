"""Device model + protocol simulation (adjacency -> reachability -> routes)."""
from __future__ import annotations

import copy
from typing import Any

from .net import (
    in_subnet, int_to_ip, ip_to_int, is_valid_ip, mask_to_prefix,
    net_addr, net_of, prefix_to_mask, infer_prefix,
)

# ---------------------------------------------------------------- interfaces
IF_ABBREV = [
    ("gigabitethernet", "GigabitEthernet"), ("gigabit", "GigabitEthernet"),
    ("gi", "GigabitEthernet"), ("g", "GigabitEthernet"),
    ("fstethernet", "FastEthernet"), ("fastethernet", "FastEthernet"),
    ("fa", "FastEthernet"), ("f", "FastEthernet"),
    ("ethernet", "Ethernet"), ("et", "Ethernet"), ("e", "Ethernet"),
    ("loopback", "Loopback"), ("lo", "Loopback"), ("l", "Loopback"),
    ("serial", "Serial"), ("se", "Serial"), ("s", "Serial"),
    ("vlan", "VLAN"), ("vl", "VLAN"),
    ("tunnel", "Tunnel"), ("tu", "Tunnel"), ("tun", "Tunnel"),
]


def canon_if(token: str):
    """Expand an abbreviated interface name to its canonical form."""
    low = str(token).lower()
    for prefix, base in IF_ABBREV:
        if not low.startswith(prefix):
            continue
        rest = token[len(prefix):]
        if base in ("Loopback", "VLAN", "Tunnel"):
            if rest.isdigit():
                return base + rest
            continue
        if rest.startswith(("0", "1", "2", "3", "4", "5", "6", "7", "8", "9")):
            return base + rest
    return None


def norm_if(dev: dict, name: str) -> str:
    want = canon_if(name) or name
    for known in dev["intf"]:
        if known.lower() == want.lower():
            return known
    return want


def abbrev_if(name: str) -> str:
    if "GigabitEthernet" in name:
        return "Gi" + name.replace("GigabitEthernet", "")
    if "FastEthernet" in name:
        return "Fa" + name.replace("FastEthernet", "")
    return name


# ------------------------------------------------------------------- devices
def new_device(spec: dict) -> dict:
    dev = {
        "hostname": spec["hostname"],
        "_id": spec["hostname"],          # stable identity for session lookup
        "role": spec.get("role", "router"),
        "x": spec.get("x", 0), "y": spec.get("y", 0),
        "intf": {}, "hosts": [], "ospf": None, "eigrp": None, "bgp": None,
        "statics": [], "vlans": [], "vlanPorts": {}, "dhcp": None,
        "aclStandard": [], "aclExtended": [],
        "lineVty": {"transport": "telnet", "password": None},
        "users": [], "ntpServer": None, "svcPwd": False, "banner": None,
    }
    for name, cfg in (spec.get("intf") or {}).items():
        kind = ("loopback" if name.startswith("Lo")
                else "mgmt" if name.startswith("e")
                else "physical")
        entry = {
            "ip": None, "mask": None, "pref": None,
            "adminUp": not cfg.get("shut", False),
            "desc": cfg.get("desc"),
            "kind": kind,
            "mtu": cfg.get("mtu", 1500),
        }
        if cfg.get("ip"):
            ip = cfg["ip"]
            if "/" in ip:
                addr, _, p = ip.partition("/")
                entry.update(ip=addr, pref=int(p), mask=prefix_to_mask(int(p)))
            else:
                entry.update(ip=ip, pref=infer_prefix(ip), mask=prefix_to_mask(infer_prefix(ip)))
        for key in ("ospfIf", "ospfIfArea", "ospfCost", "ospfHello", "ospfPrio",
                    "ospfNet", "ospfPassive", "mtuIgnore", "summary", "helper",
                    "aclIn", "aclOut"):
            if key in cfg:
                entry[key] = cfg[key]
        dev["intf"][name] = entry

    # seed any pre-existing config
    if spec.get("ospf"):
        dev["ospf"] = normalize_ospf(copy.deepcopy(spec["ospf"]))
    if spec.get("eigrp"):
        dev["eigrp"] = normalize_eigrp(copy.deepcopy(spec["eigrp"]))
    if spec.get("bgp"):
        dev["bgp"] = copy.deepcopy(spec["bgp"])
    for key in ("statics", "vlans", "vlanPorts", "dhcp", "hosts", "users"):
        if spec.get(key):
            dev[key] = copy.deepcopy(spec[key])
    if spec.get("lineVty"):
        dev["lineVty"].update(spec["lineVty"])
    if spec.get("acls"):
        dev["aclStandard"] = copy.deepcopy(spec["acls"].get("standard", []))
        dev["aclExtended"] = copy.deepcopy(spec["acls"].get("extended", []))
    return dev


OSPF_DEFAULTS = {
    "pid": 1, "area": 0, "routers": [], "rid": None, "passive": [],
    "defaultOriginate": False, "distance": 110, "enabled": [], "autoCost": 100,
}
EIGRP_DEFAULTS = {"as": 1, "networks": [], "rid": None, "passive": [], "variance": 1}


def normalize_ospf(raw: dict | None) -> dict:
    """Fill in every key the handlers expect (preconfigs are often partial)."""
    out = dict(OSPF_DEFAULTS)
    out.update(raw or {})
    out["enabled"] = list(out.get("enabled") or [])
    out["passive"] = list(out.get("passive") or [])
    out["routers"] = list(out.get("routers") or [])
    return out


def normalize_eigrp(raw: dict | None) -> dict:
    out = dict(EIGRP_DEFAULTS)
    out.update(raw or {})
    out["networks"] = list(out.get("networks") or [])
    out["passive"] = list(out.get("passive") or [])
    return out


def init_lab(lab: dict) -> dict:
    topo = {"devices": [new_device(d) for d in lab["devices"]]}
    pre = lab.get("preconfig")
    if pre:
        pre(topo["devices"])
    return topo


def by_name(topo: dict, host: str):
    """Resolve a device by its original OR current hostname (IOS sessions
    survive a `hostname` change, so the console must keep working)."""
    for d in topo["devices"]:
        if d.get("hostname") == host or d.get("_id") == host:
            return d
    return None


# --------------------------------------------------------------- addressing
def up_ifs(dev: dict) -> list[dict]:
    out = []
    for name, c in dev["intf"].items():
        if c.get("ip") and c.get("adminUp") and not name.startswith(("Lo", "vlan", "Vlan")):
            out.append({"name": name, "ip": c["ip"], "pref": c["pref"], "mask": c["mask"]})
    return out


def all_addressed(dev: dict) -> list[dict]:
    out = []
    for name, c in dev["intf"].items():
        if c.get("ip") and not name.startswith("e"):
            out.append({"name": name, "ip": c["ip"], "pref": c["pref"]})
    for h in dev.get("hosts") or []:
        ip, _, p = h.partition("/")
        out.append({"name": "host", "ip": ip, "pref": int(p) if p else 32})
    return out


def find_neighbor(topo: dict, dev: dict, subnet_ip: str, pref: int):
    """Who sits on-link with dev for this subnet?"""
    for other in topo["devices"]:
        if other["hostname"] == dev["hostname"]:
            continue
        for n, c in other["intf"].items():
            if c.get("ip") and not n.startswith(("Lo", "vlan", "Vlan")):
                if in_subnet(c["ip"], subnet_ip, pref):
                    return {"dev": other, "ifname": n, "ip": c["ip"]}
        for h in other.get("hosts") or []:
            ip, _, p = h.partition("/")
            if int(p or 32) == pref and in_subnet(ip, subnet_ip, pref):
                return {"dev": other, "ifname": "host", "ip": ip}
    return None


def iface_cost(c: dict) -> int:
    """OSPF cost of an interface: explicit `ip ospf cost`, else
    reference-bandwidth / bandwidth with a 100 Mbps default reference."""
    if c.get("ospfCost"):
        return int(c["ospfCost"])
    bw = int(c.get("bw") or c.get("bandwidth") or 100_000)   # kbps
    return max(1, int(100_000 / bw)) if bw else 1


# ------------------------------------------------------------------ router-id
def rid_of(dev: dict):
    if dev.get("ospf") and dev["ospf"].get("rid"):
        return dev["ospf"]["rid"]
    loops = [(n, c) for n, c in dev["intf"].items() if c.get("ip") and n.startswith("Lo")]
    if loops:
        loops.sort(key=lambda kv: kv[0])
        return loops[0][1]["ip"]
    phys = up_ifs(dev)
    if phys:
        phys.sort(key=lambda i: ip_to_int(i["ip"]))
        return phys[0]["ip"]
    return None


# ---------------------------------------------------------------------- OSPF
def iface_area(dev: dict, name: str):
    """OSPF area this interface belongs to, or None."""
    c = dev["intf"].get(name)
    if not c or not c.get("ip") or not dev.get("ospf"):
        return None
    if name.startswith("e") and c.get("kind") == "mgmt":
        return None
    # A network statement is the authoritative source when present: it is what
    # `show running-config` shows and what the exam asks you to change.
    best = None
    for r in dev["ospf"]["routers"]:
        if in_subnet(c["ip"], r["net"], r["pref"]):
            if best is None or r["pref"] > best["pref"]:
                best = r
    if best is not None:
        return best["area"]
    if c.get("ospfIfArea") is not None:
        return c["ospfIfArea"]
    if c.get("ospfIf") and name.startswith("Lo"):
        return dev["ospf"].get("area", 0)
    if name in (dev["ospf"].get("enabled") or []):
        return dev["ospf"].get("area", 0)
    return None


def ospf_rid_conflict(topo: dict) -> bool:
    seen = set()
    for d in topo["devices"]:
        if not d.get("ospf"):
            continue
        rid = rid_of(d)
        if not rid:
            continue
        if rid in seen:
            return True
        seen.add(rid)
    return False


def ospf_adj(topo: dict, dev: dict, pid=None) -> list[dict]:
    if not dev.get("ospf"):
        return []
    if pid is not None and int(pid) != dev["ospf"]["pid"]:
        return []
    o = dev["ospf"]
    out = []
    rid_conflict = ospf_rid_conflict(topo)

    for name, c in dev["intf"].items():
        if not c.get("ip") or not c.get("adminUp"):
            continue
        if name.startswith(("Lo", "vlan", "Vlan")):
            continue
        my_area = iface_area(dev, name)
        if my_area is None:
            continue
        passive = name in (o.get("passive") or []) or c.get("ospfPassive")
        nbr = find_neighbor(topo, dev, c["ip"], c["pref"])
        if not nbr:
            continue
        nd = nbr["dev"]
        n_if = nd["intf"].get(nbr["ifname"])
        n_area = iface_area(nd, nbr["ifname"]) if n_if else None

        rec = {
            "name": name, "myIp": c["ip"], "myPref": c["pref"],
            "nbrDev": nd, "nbrIf": nbr["ifname"],
            "nbrIp": nbr["ip"] if nbr["ifname"] == "host" else (n_if or {}).get("ip"),
            "nbrRid": rid_of(nd), "state": "FULL", "reason": None,
            "passive": passive, "area": my_area, "nArea": n_area,
        }

        if not nd.get("ospf") or n_area is None:
            rec.update(state="DOWN", reason="NO_OSPF")
        elif passive:
            rec.update(state="DOWN", reason="PASSIVE")
        elif nbr["ifname"] in (nd["ospf"].get("passive") or []) or (n_if or {}).get("ospfPassive"):
            rec.update(state="DOWN", reason="PASSIVE")
        elif int(my_area) != int(n_area):
            rec.update(state="DOWN", reason="AREA")
        elif ((c.get("mtu") or 1500) != (n_if.get("mtu") if n_if else 1500)
              and not c.get("mtuIgnore") and not (n_if or {}).get("mtuIgnore")):
            rec.update(state="DOWN", reason="MTU")
        elif rid_conflict or not rid_of(dev) or not rid_of(nd):
            rec.update(state="DOWN", reason="RID")
        elif c["ip"] == rec["nbrIp"]:
            rec.update(state="DOWN", reason="DUP_IP")
        elif c.get("ospfHello") and (n_if or {}).get("ospfHello") and c["ospfHello"] != n_if["ospfHello"]:
            rec.update(state="DOWN", reason="HELLO")
        out.append(rec)
    return out


def _ospf_prio(c: dict) -> int:
    return int(c.get("ospfPrio", 1) or 0)


def _is_p2p(c: dict) -> bool:
    return c.get("ospfNet") == "point-to-point"


def ospf_dr(topo: dict, dev: dict, ifname: str):
    """Who is DR/BDR on this broadcast segment?

    Election rules (Ch21): highest `ip ospf priority` wins (default 1, 0 = never),
    ties broken by highest router-id. Not preemptive — this simulator recomputes
    on demand, which matches what a student sees after a reload.
    """
    c = dev["intf"].get(ifname)
    if not c or not c.get("ip"):
        return None
    if _is_p2p(c):
        return None                       # point-to-point elects nobody
    area = iface_area(dev, ifname)
    if area is None:
        return None

    candidates = [{"rid": rid_of(dev), "prio": _ospf_prio(c),
                   "host": dev["hostname"], "ip": c["ip"]}]
    for other in topo["devices"]:
        if other["hostname"] == dev["hostname"]:
            continue
        for n, oc in other["intf"].items():
            if not oc.get("ip") or n.startswith(("Lo", "vlan", "Vlan")):
                continue
            if not in_subnet(oc["ip"], c["ip"], c["pref"]):
                continue
            if iface_area(other, n) != area:
                continue
            if (other.get("ospf") or {}) and n in (other["ospf"].get("passive") or []):
                continue
            candidates.append({"rid": rid_of(other), "prio": _ospf_prio(oc),
                               "host": other["hostname"], "ip": oc["ip"]})

    # priority 0 never becomes DR or BDR
    pool = [x for x in candidates if x["prio"] > 0 and x["rid"]]
    pool.sort(key=lambda x: (x["prio"], x["rid"]), reverse=True)
    dr = pool[0]["host"] if pool else None
    bdr = pool[1]["host"] if len(pool) > 1 else None
    return {"dr": dr, "bdr": bdr}


def ospf_role(topo: dict, dev: dict, ifname: str) -> str:
    """DR / BDR / DROTHER, or '-' on a point-to-point link."""
    c = dev["intf"].get(ifname) or {}
    if _is_p2p(c):
        return "-"
    d = ospf_dr(topo, dev, ifname)
    if not d:
        return "DROTHER"
    if d["dr"] == dev["hostname"]:
        return "DR"
    if d["bdr"] == dev["hostname"]:
        return "BDR"
    return "DROTHER"


def ospf_neighbors(topo: dict, dev: dict, pid=None) -> list[dict]:
    rows = []
    for a in ospf_adj(topo, dev, pid):
        full = a["state"] == "FULL"
        rows.append({
            "iface": a["name"],
            "myIp": a["myIp"],
            "nbrIp": a["nbrIp"] or "0.0.0.0",
            "nbrRid": a["nbrRid"] or "0.0.0.0",
            "state": a["state"],
            "reason": a["reason"],
            "dead": "00:00:3" + ("5" if full else "9"),
            "role": ospf_role(topo, a["nbrDev"], a["nbrIf"])
                    if a["nbrIf"] != "host" else "-",
            "prio": _ospf_prio((a["nbrDev"]["intf"].get(a["nbrIf"]) or {})),
            "nbrHost": a["nbrDev"]["hostname"],
        })
    return rows


# --------------------------------------------------------------------- EIGRP
def eigrp_adj(topo: dict, dev: dict, asn=None) -> list[dict]:
    e = dev.get("eigrp")
    if not e:
        return []
    if asn is not None and e["as"] != int(asn):
        return []
    out = []
    for name, c in dev["intf"].items():
        if not c.get("ip") or not c.get("adminUp") or name.startswith(("Lo", "vlan", "Vlan")):
            continue
        if not any(in_subnet(c["ip"], n["net"], n["pref"]) for n in e["networks"]):
            continue
        if name in (e.get("passive") or []):
            continue
        nbr = find_neighbor(topo, dev, c["ip"], c["pref"])
        if not nbr:
            continue
        nd = nbr["dev"]
        if not nd.get("eigrp") or nd["eigrp"]["as"] != e["as"]:
            continue
        n_if = nd["intf"].get(nbr["ifname"])
        if not n_if:
            continue
        if not any(in_subnet(n_if["ip"], n["net"], n["pref"]) for n in nd["eigrp"]["networks"]):
            continue
        if nbr["ifname"] in (nd["eigrp"].get("passive") or []):
            continue
        if (n_if.get("mtu") or 1500) != (c.get("mtu") or 1500):
            continue
        out.append({
            "iface": name, "nbrIp": n_if["ip"], "nbrRid": rid_of(nd),
            "nbrDev": nd, "hold": " 14", "uptime": " 00:04:31",
            "srtt": "   3", "rto": " 200", "q": "0", "seq": "42",
        })
    return out


def eigrp_neighbors(topo: dict, dev: dict, asn=None) -> list[dict]:
    return eigrp_adj(topo, dev, asn)


# ----------------------------------------------------------------------- BGP
def bgp_session_up(topo: dict, dev: dict, neighbor: dict):
    """Return {peer, remoteAs, viaIp} when the configured session is established."""
    if not dev.get("bgp"):
        return None
    for nd in topo["devices"]:
        if nd is dev or not nd.get("bgp"):
            continue
        addrs = [i["ip"] for i in up_ifs(nd)] + [a["ip"] for a in all_addressed(nd)]
        if nd["bgp"].get("routerId"):
            addrs.append(nd["bgp"]["routerId"])
        if neighbor["ip"] not in addrs:
            continue
        connected = any(
            (find_neighbor(topo, dev, i["ip"], i["pref"]) or {}).get("dev") is nd
            for i in up_ifs(dev)
        )
        if not connected:
            continue
        my_addrs = [i["ip"] for i in up_ifs(dev)] + [a["ip"] for a in all_addressed(dev)]
        if dev["bgp"].get("routerId"):
            my_addrs.append(dev["bgp"]["routerId"])
        reverse = any(rn["ip"] in my_addrs for rn in nd["bgp"]["neighbors"])
        if not reverse:
            continue
        if int(nd["bgp"]["as"]) != int(neighbor["remoteAs"]):
            continue
        return {"peer": nd, "remoteAs": int(neighbor["remoteAs"]), "viaIp": neighbor["ip"]}
    return None


# ------------------------------------------------------- advertised prefixes
def advertised_prefixes(dev: dict, proto: str) -> list[dict]:
    out, seen = [], set()

    def push(ip, pref, **extra):
        key = f"{ip}/{pref}"
        if key in seen:
            return
        seen.add(key)
        out.append({"ip": ip, "pref": pref, **extra})

    if proto == "ospf" and dev.get("ospf"):
        for name, c in dev["intf"].items():
            if not c.get("ip") or not c.get("adminUp"):
                continue
            if name.startswith("e") and c.get("kind") == "mgmt":
                continue
            matched = any(in_subnet(c["ip"], r["net"], r["pref"]) for r in dev["ospf"]["routers"])
            enabled = (matched or name in (dev["ospf"].get("enabled") or [])
                       or c.get("ospfIf") or c.get("ospfIfArea") is not None)
            if not enabled:
                continue
            if name.startswith("Lo"):
                push(c["ip"], 32, loop=True)
            else:
                push(net_addr(c["ip"], c["pref"]), c["pref"])
        if dev["ospf"].get("defaultOriginate"):
            push("0.0.0.0", 0)

    if proto == "eigrp" and dev.get("eigrp"):
        for name, c in dev["intf"].items():
            if not c.get("ip") or not c.get("adminUp"):
                continue
            if not any(in_subnet(c["ip"], n["net"], n["pref"]) for n in dev["eigrp"]["networks"]):
                continue
            if name.startswith("Lo"):
                push(c["ip"], 32, loop=True)
            else:
                push(net_addr(c["ip"], c["pref"]), c["pref"])

    if proto == "bgp" and dev.get("bgp"):
        for n in dev["bgp"]["networks"]:
            push(net_addr(n["net"], n["pref"]), n["pref"])

    return out


# ------------------------------------------------------------- route learning
def connected_routes(dev: dict) -> list[dict]:
    out = []
    for name, c in dev["intf"].items():
        if not c.get("ip") or not c.get("adminUp"):
            continue
        if name.startswith("e") and c.get("kind") == "mgmt":
            continue
        if name.startswith("Lo"):
            out.append({"code": "C", "net": c["ip"], "pref": c["pref"], "source": "connected",
                        "iface": name, "ad": "0", "metric": "0", "viaNh": None})
            continue
        out.append({"code": "C", "net": net_addr(c["ip"], c["pref"]), "pref": c["pref"],
                    "source": "connected", "iface": name, "ad": "0", "metric": "0", "viaNh": None})
    return out


def static_routes(dev: dict) -> list[dict]:
    out = []
    for s in dev.get("statics") or []:
        out.append({
            "code": "S*" if s["pref"] == 0 else "S",
            "net": s["net"], "pref": s["pref"], "source": "static",
            "iface": s.get("iface"), "viaNh": s.get("nh"),
            "ad": str(s.get("ad", 1)), "metric": "0",
        })
    return out


def reach_graph(topo: dict, proto: str, arg) -> dict[str, set]:
    adj: dict[str, set] = {}

    def add(a, b):
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    for d in topo["devices"]:
        if proto == "ospf" and d.get("ospf"):
            for a in ospf_adj(topo, d, arg):
                if a["state"] == "FULL":
                    add(d["hostname"], a["nbrDev"]["hostname"])
        elif proto == "eigrp" and d.get("eigrp") and d["eigrp"]["as"] == int(arg):
            for a in eigrp_adj(topo, d, arg):
                add(d["hostname"], a["nbrDev"]["hostname"])
        elif proto == "bgp" and d.get("bgp"):
            for n in d["bgp"]["neighbors"]:
                sess = bgp_session_up(topo, d, n)
                if sess:
                    add(d["hostname"], sess["peer"]["hostname"])
    return adj


def reachable_set(adj: dict[str, set], start: str) -> set:
    seen, queue = {start}, [start]
    while queue:
        cur = queue.pop(0)
        for nxt in adj.get(cur, ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def learnt_routes(topo: dict, dev: dict, proto: str, arg) -> list[dict]:
    """BFS over formed adjacencies, then collect what each reachable router advertises.

    Used for the IGP protocols; BGP has its own path walk in ``_bgp_best_paths``
    because it needs AS_PATH loop checks and NEXT_HOP handling.
    """
    adj = reach_graph(topo, proto, arg)
    seen = reachable_set(adj, dev["hostname"])
    out = []
    for host in seen:
        if host == dev["hostname"]:
            continue
        nd = by_name(topo, host)
        if not nd:
            continue
        for p in advertised_prefixes(nd, proto):
            if proto == "eigrp" and dev.get("eigrp") and any(
                    n["pref"] == p["pref"] and n["net"] == p["ip"] for n in dev["eigrp"]["networks"]):
                continue
            via = None
            hops = ospf_adj(topo, dev, arg) if proto == "ospf" else eigrp_adj(topo, dev, arg)
            for a in hops:
                if host in reachable_set(adj, a["nbrDev"]["hostname"]):
                    via = {"ip": a["nbrIp"], "iface": a["iface"]}
                    break
            if not via:
                continue
            code = "O" if p["pref"] else "O*E2" if proto == "ospf" else "D"
            ad = 110 if proto == "ospf" else 90
            out.append({"code": code, "net": p["ip"], "pref": p["pref"], "source": proto,
                        "iface": via["iface"], "viaNh": via["ip"], "ad": str(ad), "metric": "2"})

    uniq, keys = [], set()
    for r in out:
        key = f"{r['net']}/{r['pref']}"
        if key not in keys:
            keys.add(key)
            uniq.append(r)
    return uniq


def _bgp_next_hop_ok(topo: dict, dev: dict, nh: str) -> bool:
    """IOS only installs a BGP route when the NEXT_HOP is resolvable.

    Resolution may come from a connected, static or IGP route — but never from
    BGP itself, or every session would bootstrap itself.
    """
    if not nh:
        return False
    if any(c.get("ip") and c.get("adminUp")
           and in_subnet(nh, c["ip"], c["pref"]) for c in dev["intf"].values()):
        return True
    for st in dev.get("statics") or []:
        if in_subnet(nh, st["net"], st["pref"]):
            return True
    for r in eigrp_routes(topo, dev) + ospf_routes(topo, dev):
        if in_subnet(nh, r["net"], r["pref"]):
            return True
    return False


def _bgp_best_paths(topo: dict, dev: dict, _path=None) -> list[dict]:
    """Walk the BGP topology keeping to the rules a CCNP student must learn.

    * a session must be Established (``bgp_session_up`` checks both sides),
    * split horizon: an iBGP-learned prefix is never re-advertised to another
      iBGP peer, so transit across an AS needs a full mesh,
    * a prefix whose AS_PATH already contains our AS is a loop and is dropped,
    * NEXT_HOP is carried unchanged through the AS; ``neighbor x next-hop-self``
      on the advertising peer rewrites it to that peer's address,
    * a route only enters the RIB when its NEXT_HOP is resolvable.
    """
    path = list(_path or [])
    me = dev["hostname"]
    if me in path:                      # path loop guard
        return []
    my_as = int(dev["bgp"]["as"]) if dev.get("bgp") else None
    out = []

    # prefixes this router originates itself (empty AS_PATH, as in IOS)
    for p in advertised_prefixes(dev, "bgp"):
        out.append({"ip": p["ip"], "pref": p["pref"], "local": True, "via": "local",
                    "asPath": [], "origin": me, "nh": None})

    if not dev.get("bgp"):
        return out

    for n in dev["bgp"]["neighbors"]:
        sess = bgp_session_up(topo, dev, n)
        if not sess:
            continue
        peer = sess["peer"]
        ebgp = int(sess["remoteAs"]) != my_as
        for r in _bgp_best_paths(topo, peer, path + [me]):
            if not ebgp and r["via"] == "ibgp":
                continue                        # iBGP split horizon
            if my_as in (r["asPath"] or []):
                continue                        # AS_PATH loop
            if r["local"]:
                nh = sess["viaIp"]              # first hop is the peer itself
            elif not ebgp and peer["bgp"].get("nextHopSelf"):
                nh = sess["viaIp"]              # peer rewrote the next hop to itself
            else:
                nh = r["nh"]
            as_path = ([int(sess["remoteAs"])] + r["asPath"]) if ebgp else list(r["asPath"])
            out.append({"ip": r["ip"], "pref": r["pref"], "local": False,
                        "via": "ebgp" if ebgp else "ibgp", "asPath": as_path,
                        "origin": r["origin"], "nh": nh})
    return out


def bgp_routes(topo: dict, dev: dict) -> list[dict]:
    """Best BGP paths installed in this router's RIB."""
    if not dev.get("bgp"):
        return []
    best = {}
    for r in _bgp_best_paths(topo, dev):
        if r.get("local") or not _bgp_next_hop_ok(topo, dev, r["nh"]):
            continue
        key = f"{r['ip']}/{r['pref']}"
        # shorter AS_PATH wins, then eBGP (AD 20) over iBGP (AD 200)
        rank = (len(r["asPath"]), 200 if r["via"] == "ibgp" else 20)
        if key not in best or rank < best[key][0]:
            best[key] = (rank, r)
    return [{"code": "B", "net": r["ip"], "pref": r["pref"], "source": "bgp",
             "iface": None, "viaNh": r["nh"], "ad": "20", "metric": "0",
             "asPath": r["asPath"]}
            for _, r in best.values()]


def ospf_routes(topo: dict, dev: dict) -> list[dict]:
    """Multi-area OSPF: (router, area) graph with ABR stitching."""
    if not dev.get("ospf"):
        return []

    def key(host, area):
        return f"{host}|{area}"

    def dev_areas(d):
        areas = set()
        for name in d["intf"]:
            ar = iface_area(d, name)
            if ar is not None:
                areas.add(ar)
            elif name.startswith("Lo") and d["intf"][name].get("ip") and \
                    (d["intf"][name].get("ospfIf") or d["intf"][name].get("ospfIfArea") is not None):
                v = d["intf"][name].get("ospfIfArea")
                areas.add(v if v is not None else d["ospf"].get("area", 0))
        return areas

    nodes: dict[str, set] = {}

    weights: dict[tuple[str, str], int] = {}

    def link(a, b, w=1):
        nodes.setdefault(a, set()).add(b)
        nodes.setdefault(b, set()).add(a)
        # Cost is directional: it is the cost of the *sending* router's outgoing
        # interface. Writing it both ways lets a cheap interface at the far end
        # overwrite an expensive one at this end and hides the cost change.
        if (a, b) not in weights or w < weights[(a, b)]:
            weights[(a, b)] = w

    first_hop: dict[str, list[dict]] = {}
    for d in topo["devices"]:
        if not d.get("ospf"):
            continue
        for a in ospf_adj(topo, d, d["ospf"]["pid"]):
            if a["state"] != "FULL":
                continue          # a stuck/DOWN adjacency carries no routes
            ka, kb = key(d["hostname"], a["area"]), key(a["nbrDev"]["hostname"], a["nArea"])
            link(ka, kb, iface_cost(d["intf"].get(a["name"]) or {}))
            if d is dev:
                # A segment can be reached through more than one neighbour: every
                # such next-hop is a candidate equal-cost path, so keep them all.
                bucket = first_hop.setdefault(kb, [])
                hop = {"ip": a["nbrIp"], "iface": a["name"]}
                if hop not in bucket:
                    bucket.append(hop)
        areas = sorted(dev_areas(d))
        for i in range(len(areas)):
            for j in range(i + 1, len(areas)):
                link(key(d["hostname"], areas[i]), key(d["hostname"], areas[j]))

    my_areas = dev_areas(dev)
    # Dijkstra over interface cost, exactly as SPF does. `hops` is kept only for
    # display; every decision uses `cost`.
    dist: dict[str, dict] = {}
    import heapq
    heap = []
    for a in my_areas:
        k = key(dev["hostname"], a)
        dist[k] = {"area": a, "hops": 0, "cost": 0}
        heapq.heappush(heap, (0, k))
    queue = None
    while heap:
        cost_k, k = heapq.heappop(heap)
        if cost_k > dist[k]["cost"]:
            continue
        for n in nodes.get(k, ()):
            w = weights.get((k, n), 1)
            cand = {"area": dist[k]["area"],
                    "hops": dist[k]["hops"] + 1,
                    "cost": dist[k]["cost"] + w}
            if n in dist:
                if cand["cost"] == dist[n]["cost"] and k in first_hop:
                    # Equal-cost path: IOS keeps every first hop that ties.
                    bucket = first_hop.setdefault(n, [])
                    for hop in first_hop[k]:
                        if hop not in bucket:
                            bucket.append(hop)
                continue
            dist[n] = cand
            if n not in first_hop and k in first_hop:
                first_hop[n] = list(first_hop[k])
            heapq.heappush(heap, (cand["cost"], n))

    out, seen = [], set()
    for d in topo["devices"]:
        if d is dev or not d.get("ospf"):
            continue
        for p in advertised_prefixes(d, "ospf"):
            p_area = None
            if p["pref"] == 0:
                areas = sorted(dev_areas(d))
                p_area = areas[0] if areas else 0
            else:
                for name, c in d["intf"].items():
                    if not c.get("ip") or not c.get("adminUp"):
                        continue
                    if p.get("loop"):
                        match = name.startswith("Lo") and c["ip"] == p["ip"]
                    else:
                        match = net_addr(c["ip"], c["pref"]) == p["ip"] and c["pref"] == p["pref"]
                    if not match:
                        continue
                    ar = iface_area(d, name)
                    if ar is None and name.startswith("Lo") and \
                            (c.get("ospfIf") or c.get("ospfIfArea") is not None):
                        ar = c["ospfIfArea"] if c.get("ospfIfArea") is not None else d["ospf"].get("area", 0)
                    if ar is not None:
                        p_area = ar
                        break
            if p_area is None:
                continue
            node_key = key(d["hostname"], p_area)
            if node_key not in dist:
                continue
            # Equal-cost multipath: IOS installs every next-hop that shares the
            # best metric, so dedupe per (prefix, next-hop) — not per prefix, and
            # not before the next-hop is known. Done inside _ecmp below.
            same_area = p_area in my_areas
            code = "O*E2" if p["pref"] == 0 else ("O" if same_area else "O IA")
            hops = first_hop.get(node_key) or [{"ip": p["ip"], "iface": None}]
            for via in hops:
                out.append({"code": code, "net": p["ip"], "pref": p["pref"], "source": "ospf",
                            "iface": via["iface"], "viaNh": via["ip"], "ad": "110",
                            "metric": str(1 + dist[node_key]["hops"]), "sameArea": same_area,
                            "hops": dist[node_key]["hops"], "area": p_area})
    return _ecmp(out)


def _ecmp(routes: list[dict]) -> list[dict]:
    """Keep every path that ties on the best metric; drop the losers.

    Two paths through the *same* first hop are the same path, so those collapse
    to one entry. Two paths through different first hops are genuine equal-cost
    multipath and both stay installed, exactly as IOS shows them.
    """
    best: dict[str, int] = {}
    for r in routes:
        k = f"{r['net']}/{r['pref']}"
        m = int(r["metric"])
        if k not in best or m < best[k]:
            best[k] = m
    kept, seen = [], set()
    for r in routes:
        k = f"{r['net']}/{r['pref']}"
        if int(r["metric"]) != best[k]:
            continue
        uid = (k, r.get("viaNh"))
        if uid in seen:
            continue
        seen.add(uid)
        kept.append(r)
    return kept


def eigrp_routes(topo: dict, dev: dict) -> list[dict]:
    return learnt_routes(topo, dev, "eigrp", dev["eigrp"]["as"]) if dev.get("eigrp") else []


def routing_table(topo: dict, dev: dict) -> list[dict]:
    """Mirror the IOS rule: only best paths are installed."""
    conn = connected_routes(dev)
    stat = static_routes(dev)
    claimed = {f"{r['net']}/{r['pref']}" for r in conn}
    stat_keys = {f"{r['net']}/{r['pref']}" for r in stat}
    learned = eigrp_routes(topo, dev) + ospf_routes(topo, dev) + bgp_routes(topo, dev)
    kept = [r for r in learned
            if f"{r['net']}/{r['pref']}" not in claimed
            and f"{r['net']}/{r['pref']}" not in stat_keys]
    return conn + stat + kept


def lookup_route(topo: dict, dev: dict, ip: str):
    target = ip_to_int(ip)
    cands = [r for r in routing_table(topo, dev)
             if r["pref"] == 0 or net_of(target, r["pref"]) == net_of(ip_to_int(r["net"]), r["pref"])]
    if not cands:
        return None
    order = {"connected": 0, "static": 1, "bgp": 20, "eigrp": 90, "ospf": 110}
    cands.sort(key=lambda r: (-r["pref"], order.get(r["source"], 99)))
    return cands[0]


def route_via_protocol(topo: dict, dev: dict, net: str, pref: int, proto: str) -> bool:
    want = {
        "ospf": {"ospf"}, "eigrp": {"eigrp"}, "bgp": {"bgp"},
        "static": {"static"}, "connected": {"connected"},
    }.get(proto, {"ospf", "eigrp", "bgp"})
    target = net_of(ip_to_int(net), pref)
    cands = [r for r in routing_table(topo, dev)
             if r["pref"] > 0 and net_of(ip_to_int(r["net"]), r["pref"]) == net_of(target, r["pref"])]
    if not cands:
        return False
    cands.sort(key=lambda r: -r["pref"])
    return cands[0]["source"] in want


def can_reach(topo: dict, dev: dict, target: str) -> bool:
    """Walk the simulated forwarding table hop by hop."""
    if not is_valid_ip(target):
        return False
    seen, cur = set(), dev
    for _ in range(16):
        if any(a["ip"] == target for a in all_addressed(cur)):
            return True
        if cur["hostname"] in seen:
            return False
        seen.add(cur["hostname"])
        r = lookup_route(topo, cur, target)
        if not r:
            return False
        if r["source"] == "connected":
            return True
        if r["pref"] == 0 and not r["viaNh"]:
            return False
        nxt = None
        if r["viaNh"]:
            nxt = next((o for o in topo["devices"]
                        if o is not cur and any(a["ip"] == r["viaNh"] for a in all_addressed(o))), None)
        if not nxt:
            return False
        cur = nxt
    return False
