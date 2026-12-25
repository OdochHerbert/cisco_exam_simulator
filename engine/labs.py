"""ENARSI lab catalogue: topology, preconfig, checks, solutions."""
from __future__ import annotations

from . import model as M


def R(hostname, x, y, intf):
    return {"hostname": hostname, "x": x, "y": y, "intf": intf, "role": "router"}


def SW(hostname, x, y, intf):
    return {"hostname": hostname, "x": x, "y": y, "intf": intf, "role": "switch"}


def _dev(topo, name):
    return M.by_name(topo, name)


def _nbrs(topo, name):
    return M.ospf_neighbors(topo, _dev(topo, name))


# ---------------------------------------------------------------- Lab 1
def _pre1(devices):
    return None  # nothing preconfigured


def _chk1_nbr_r1(t):
    return any(n["state"] == "FULL" for n in _nbrs(t, "R1"))


def _chk1_nbr_r2(t):
    return len([n for n in _nbrs(t, "R2") if n["state"] == "FULL"]) == 2


def _chk1_nbr_r3(t):
    return any(n["state"] == "FULL" for n in _nbrs(t, "R3"))


def _chk1_r1_lo(t):
    return M.can_reach(t, _dev(t, "R1"), "10.33.33.33")


def _chk1_r3_lo(t):
    return M.can_reach(t, _dev(t, "R3"), "10.10.10.10")


def _chk1_route(t):
    return M.route_via_protocol(t, _dev(t, "R3"), "10.10.10.10", 32, "ospf")


# ---------------------------------------------------------------- Lab 2
def _pre2(devices):
    by = {d["hostname"]: d for d in devices}
    by["R1"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
        {"net": "10.10.10.10", "pref": 32, "area": 0, "wild": "0.0.0.0"}]}
    by["R2"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
        {"net": "10.22.22.22", "pref": 32, "area": 0, "wild": "0.0.0.0"},
        {"net": "10.23.0.0", "pref": 24, "area": 1, "wild": "0.0.0.255"}]}
    by["R3"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.23.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
        {"net": "10.33.33.33", "pref": 32, "area": 0, "wild": "0.0.0.0"}]}


def _chk2_full(t):
    return any(n["state"] == "FULL" and n["nbrRid"] == "10.33.33.33" for n in _nbrs(t, "R2"))


def _chk2_area(t):
    def in_a0(d, net):
        return any(r["net"] == net and r["pref"] == 24 and r["area"] == 0
                   for r in (d.get("ospf") or {}).get("routers", []))
    return in_a0(_dev(t, "R2"), "10.23.0.0") and in_a0(_dev(t, "R3"), "10.23.0.0")


def _chk2_intact(t):
    return any(n["state"] == "FULL" for n in _nbrs(t, "R1"))


def _chk2_r1_r3(t):
    return M.route_via_protocol(t, _dev(t, "R1"), "10.33.33.33", 32, "ospf")


def _chk2_mtu(t):
    a = _dev(t, "R2")["intf"]["GigabitEthernet0/1"]
    b = _dev(t, "R3")["intf"]["GigabitEthernet0/1"]
    return a.get("mtu") == b.get("mtu") or (a.get("mtuIgnore") and b.get("mtuIgnore"))


# ---------------------------------------------------------------- Lab 3
def _pre3(devices):
    by = {d["hostname"]: d for d in devices}
    by["R1"]["eigrp"] = {"as": 100, "passive": [], "networks": [
        {"net": "10.12.0.0", "pref": 24, "wild": "0.0.0.255"},
        {"net": "10.10.10.0", "pref": 24, "wild": "0.0.0.255"}]}
    by["R2"]["eigrp"] = {"as": 100, "passive": [], "networks": [
        {"net": "10.12.0.0", "pref": 24, "wild": "0.0.0.255"},
        {"net": "10.23.0.0", "pref": 24, "wild": "0.0.0.255"},
        {"net": "10.22.22.0", "pref": 24, "wild": "0.0.0.255"}]}
    by["R3"]["eigrp"] = {"as": 100, "passive": [], "networks": [
        {"net": "10.23.0.0", "pref": 24, "wild": "0.0.0.255"},
        {"net": "192.168.33.0", "pref": 24, "wild": "0.0.0.255"}]}


def _chk3_reach(t):
    return M.route_via_protocol(t, _dev(t, "R3"), "10.10.10.10", 32, "eigrp")


def _chk3_lo_passive(name):
    def inner(t):
        e = _dev(t, name).get("eigrp") or {}
        passive = e.get("passive") or []
        return "Loopback0" in passive or "default" in passive
    return inner


def _chk3_wan(t):
    return any(n["iface"].startswith("GigabitEthernet0/")
               for n in M.eigrp_neighbors(t, _dev(t, "R3")))


def _chk3_two_nbrs(t):
    return len(M.eigrp_neighbors(t, _dev(t, "R2"))) == 2


def _chk3_stub(t):
    return bool((_dev(t, "R3").get("eigrp") or {}).get("stub"))


# ---------------------------------------------------------------- Lab 4
def _pre4(devices):
    by = {d["hostname"]: d for d in devices}
    by["R1"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}
    by["R2"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}
    by["R2"]["bgp"] = {"as": 65001, "routerId": "10.22.22.22", "neighbors": [],
                       "networks": [], "nextHopSelf": False}
    by["R3"]["bgp"] = {"as": 65002, "routerId": "10.33.33.33", "neighbors": [],
                       "networks": [], "nextHopSelf": False}


def _chk4_up(name):
    def inner(t):
        d = _dev(t, name)
        b = d.get("bgp")
        return bool(b) and any(M.bgp_session_up(t, d, n) for n in b["neighbors"])
    return inner


def _chk4_orig(t):
    b = _dev(t, "R2").get("bgp") or {}
    return any(n["net"] == "10.10.10.10" and n["pref"] == 32 for n in b.get("networks", []))


def _chk4_learn(t):
    return M.route_via_protocol(t, _dev(t, "R3"), "10.10.10.10", 32, "bgp")


def _chk4_ospf(t):
    return any(n["state"] == "FULL" for n in _nbrs(t, "R1"))


# ---------------------------------------------------------------- Lab 5
def _pre5(devices):
    by = {d["hostname"]: d for d in devices}
    by["R1"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}
    by["R2"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}
    by["R3"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.23.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}


def _chk5_full(t):
    return any(n["state"] == "FULL" for n in _nbrs(t, "R2"))


def _chk5_area1(t):
    d = _dev(t, "R3")
    return any(r["net"] == "10.23.0.0" and r["area"] == 1
               for r in (d.get("ospf") or {}).get("routers", []))


def _chk5_abr(t):
    routers = (_dev(t, "R2").get("ospf") or {}).get("routers", [])
    return any(r["area"] == 0 for r in routers) and any(r["area"] == 1 for r in routers)


def _chk5_ia(t):
    return any(r["net"] == "172.31.3.1" and r["pref"] == 32 and "IA" in r["code"]
               for r in M.routing_table(t, _dev(t, "R1")))


def _chk5_ping(t):
    return M.can_reach(t, _dev(t, "R1"), "172.31.3.1")


# ---------------------------------------------------------------- Lab 6
def _pre6(devices):
    by = {d["hostname"]: d for d in devices}
    by["R1"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}
    by["R2"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.12.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}
    by["R3"]["ospf"] = {"pid": 1, "area": 0, "passive": ["Loopback0"], "routers": [
        {"net": "10.23.0.0", "pref": 24, "area": 0, "wild": "0.0.0.255"}]}


def _chk6_nbrs(t):
    return len([n for n in _nbrs(t, "R2") if n["state"] == "FULL"]) == 2


def _chk6_static(t):
    return any(s["net"] == "0.0.0.0" and s["pref"] == 0 and s.get("nh") == "203.0.113.254"
               for s in _dev(t, "R1")["statics"])


def _chk6_orig(t):
    return bool((_dev(t, "R1").get("ospf") or {}).get("defaultOriginate"))


def _chk6_r3_default(t):
    return any(r["pref"] == 0 and r["source"] == "ospf"
               for r in M.routing_table(t, _dev(t, "R3")))


def _chk6_ping(t):
    return M.can_reach(t, _dev(t, "R3"), "203.0.113.254")


LABS = [
    {
        "id": "ospf-single-area",
        "chapter": "ch19",
        "title": "Lab 1 — OSPF Single Area Enablement",
        "difficulty": "Warm-up",
        "blueprint": "ENARSI 3.1 — OSPF neighbor adjacencies & single-area OSPFv2",
        "minutes": 20,
        "brief": "Three routers are cabled in a line. Bring OSPF process 1 up in area 0 "
                 "across every link so that every router can reach every loopback.",
        "topology": {
            "devices": [
                R("R1", 120, 90, {"Loopback0": {"ip": "10.10.10.10/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.1/24"}}),
                R("R2", 340, 90, {"Loopback0": {"ip": "10.22.22.22/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.2/24"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.2/24"}}),
                R("R3", 560, 90, {"Loopback0": {"ip": "10.33.33.33/32"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.3/24"}}),
            ],
        },
        "tasks": [
            "On each router, start OSPF process 1 and enable it on all connected links in area 0.",
            "Use interface-level (ip ospf 1 area 0) or network statements — either is accepted.",
            "Enroll each loopback in OSPF as well — it has no neighbor, so it is naturally leak-free.",
            "Verify: all three routers should learn every /32 loopback as an OSPF route.",
        ],
        "hint": "Fast path: on each router enter each interface and use ip ospf 1 area 0. "
                "Do not forget the loopbacks or you will fail the reachability checks.",
        "solution": [
            "! R1", "conf t", "interface g0/0", " ip ospf 1 area 0", "exit",
            "interface loopback0", " ip ospf 1 area 0", "exit", "end",
            "show ip ospf neighbor", "show ip route ospf",
            "! R2", "conf t", "interface g0/0", " ip ospf 1 area 0", "exit",
            "interface g0/1", " ip ospf 1 area 0", "exit",
            "interface loopback0", " ip ospf 1 area 0", "exit", "end",
            "show ip ospf neighbor",
            "! R3", "conf t", "interface g0/1", " ip ospf 1 area 0", "exit",
            "interface loopback0", " ip ospf 1 area 0", "exit", "end",
            "show ip ospf neighbor", "show ip route ospf",
        ],
        "checks": [
            {"id": "nbr-r1", "desc": "R1 has a FULL OSPF adjacency", "test": _chk1_nbr_r1},
            {"id": "nbr-r2", "desc": "R2 has TWO FULL adjacencies", "test": _chk1_nbr_r2},
            {"id": "nbr-r3", "desc": "R3 has a FULL OSPF adjacency", "test": _chk1_nbr_r3},
            {"id": "r1-lo", "desc": "R1 can reach 10.33.33.33", "test": _chk1_r1_lo},
            {"id": "r3-lo", "desc": "R3 can reach 10.10.10.10", "test": _chk1_r3_lo},
            {"id": "ospf-route", "desc": "R3 shows 10.10.10.10/32 as an OSPF route",
             "test": _chk1_route},
        ],
    },

    {
        "id": "lab-ospf-mtu",
        "chapter": "ch20",
        "title": "Lab 2 — OSPF Adjacency Troubleshooting (MTU & Area)",
        "difficulty": "Core skill",
        "blueprint": "ENARSI 3.2 — Troubleshoot OSPF neighbor adjacencies",
        "minutes": 25,
        "brief": "Engineering says R2→R3 dropped out of the routing domain. Both routers are "
                 "configured for OSPF but the adjacency is stuck. Diagnose the reason on each "
                 "link and fix it without breaking what already works.",
        "topology": {
            "devices": [
                R("R1", 120, 90, {"Loopback0": {"ip": "10.10.10.10/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.1/24"}}),
                R("R2", 340, 90, {"Loopback0": {"ip": "10.22.22.22/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.2/24"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.2/24", "mtu": 1500}}),
                R("R3", 560, 90, {"Loopback0": {"ip": "10.33.33.33/32"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.3/24", "mtu": 1400}}),
            ],
            "preconfig": _pre2,
        },
        "tasks": [
            "Verify the R1↔R2 adjacency is FULL (that one is fine — do not break it).",
            'On R2 or R3, identify why the R2↔R3 adjacency never reaches FULL. Use "show ip ospf neighbor".',
            "Fix the area mismatch on R2 so 10.23.0.0/24 sits in area 0 with its neighbor.",
            'Fix the MTU mismatch (align MTU, or use "ip ospf mtu-ignore" on both sides).',
            "Confirm R1 learns R3's loopback 10.33.33.33 via OSPF.",
        ],
        "hint": "show ip ospf neighbor shows DOWN and the reason. Interface MTU is visible with "
                "show interfaces g0/1 (MTU 1400 on R3). Both sides need mtu-ignore if you take that route.",
        "solution": [
            "! R2", "conf t", "router ospf 1",
            " no network 10.23.0.0 0.0.0.255 area 1",
            " network 10.23.0.0 0.0.0.255 area 0",
            " exit", "interface g0/1", " ip ospf mtu-ignore", " exit", "end",
            "show ip ospf neighbor",
            "! R3", "conf t", "interface g0/1", " ip ospf mtu-ignore", " exit", "end",
            "show ip ospf neighbor", "show ip route 10.33.33.33",
        ],
        "checks": [
            {"id": "r2r3-full", "desc": "R2 and R3 form a FULL adjacency", "test": _chk2_full},
            {"id": "r2r3-area0", "desc": "10.23.0.0/24 is in area 0 on both R2 and R3",
             "test": _chk2_area},
            {"id": "r1r2-intact", "desc": "R1↔R2 adjacency still FULL (no collateral damage)",
             "test": _chk2_intact},
            {"id": "r1-learns-r3", "desc": "R1 has an OSPF route to 10.33.33.33",
             "test": _chk2_r1_r3},
            {"id": "mtu-fixed", "desc": "MTU mismatch resolved (aligned or mtu-ignore on both sides)",
             "test": _chk2_mtu},
        ],
    },

    {
        "id": "lab-eigrp-ospf",
        "chapter": "ch20",
        "title": "Lab 3 — EIGRP Stub, Passive Interfaces & WAN Efficiency",
        "difficulty": "Intermediate",
        "blueprint": "ENARSI 2.2/2.3 — EIGRP neighbor relationships & path control",
        "minutes": 30,
        "brief": "A branch site (R3) is a spoke off R2. You must stop useless EIGRP hellos "
                 "leaving access links and loopbacks, while keeping full reachability.",
        "topology": {
            "devices": [
                R("R1", 120, 90, {"Loopback0": {"ip": "10.10.10.10/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.1/24"}}),
                R("R2", 340, 90, {"Loopback0": {"ip": "10.22.22.22/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.2/24"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.2/24"}}),
                R("R3", 560, 90, {"Loopback0": {"ip": "10.33.33.33/32"},
                                  "Loopback1": {"ip": "192.168.33.1/24"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.3/24"}}),
            ],
            "preconfig": _pre3,
        },
        "tasks": [
            "Baseline: confirm R3 is learning 10.10.10.10 via EIGRP through R2.",
            "On every router, make all loopbacks passive so no EIGRP hellos are sent on them.",
            "On R3, keep the WAN link (g0/1) sending hellos — do not make it passive.",
            "Bonus: make R3 an EIGRP stub so it stops being a transit path while still advertising connected networks.",
        ],
        "hint": 'Under router eigrp 100 use "passive-interface loopback0" per interface, or '
                '"passive-interface default" then "no passive-interface g0/1". '
                '"eigrp stub connected" finishes the bonus task.',
        "solution": [
            "! R1", "conf t", "router eigrp 100", " passive-interface default",
            " no passive-interface g0/0", " exit", "end", "show ip eigrp neighbors",
            "! R2", "conf t", "router eigrp 100", " passive-interface default",
            " no passive-interface g0/0", " no passive-interface g0/1", " exit", "end",
            "show ip eigrp neighbors",
            "! R3", "conf t", "router eigrp 100", " passive-interface default",
            " no passive-interface g0/1", " eigrp stub connected", " exit", "end",
            "show ip eigrp neighbors", "show ip route eigrp",
        ],
        "checks": [
            {"id": "base-reach", "desc": "R3 reaches 10.10.10.10 via EIGRP", "test": _chk3_reach},
            {"id": "lo-passive-r1", "desc": "R1 loopback is passive", "test": _chk3_lo_passive("R1")},
            {"id": "lo-passive-r2", "desc": "R2 loopback is passive", "test": _chk3_lo_passive("R2")},
            {"id": "wan-active", "desc": "R3 WAN link stays active (adjacency FULL both ways)",
             "test": _chk3_wan},
            {"id": "r2-two-nbrs", "desc": "R2 keeps both EIGRP neighbors", "test": _chk3_two_nbrs},
            {"id": "stub", "desc": "R3 is configured as an EIGRP stub", "test": _chk3_stub},
        ],
    },

    {
        "id": "lab-bgp-ebgp",
        "chapter": "ch20",
        "title": "Lab 4 — eBGP Peering & Network Advertisement",
        "difficulty": "Intermediate",
        "blueprint": "ENARSI 4.1 — BGP peering, route origination",
        "minutes": 30,
        "brief": "Two autonomous systems meet at the edge. Bring up an eBGP session between R2 "
                 "(AS 65001) and R3 (AS 65002) and advertise the internal loopback of R1 into BGP.",
        "topology": {
            "devices": [
                R("R1", 120, 90, {"Loopback0": {"ip": "10.10.10.10/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.1/24"}}),
                R("R2", 340, 90, {"Loopback0": {"ip": "10.22.22.22/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.2/24"},
                                  "GigabitEthernet0/1": {"ip": "172.16.23.2/30"}}),
                R("R3", 560, 90, {"Loopback0": {"ip": "10.33.33.33/32"},
                                  "GigabitEthernet0/1": {"ip": "172.16.23.3/30"}}),
            ],
            "preconfig": _pre4,
        },
        "tasks": [
            "R2 runs BGP AS 65001 and R3 is AS 65002. Add the eBGP neighbor statements on both sides.",
            "On R2, originate 10.10.10.10 into BGP with a network statement (OSPF already provides the route).",
            'Inspect with "show ip bgp summary" then "show ip route 10.10.10.10".',
            "Challenge: if R3 shows the prefix without a usable next hop, resolve it as you would in production.",
        ],
        "hint": "eBGP sessions need remote-as to match on both ends. "
                '"network 10.10.10.10 mask 255.255.255.255" only works when that exact route '
                "is present on R2 (it learns it through OSPF).",
        "solution": [
            "! R2", "conf t", "router bgp 65001",
            " neighbor 172.16.23.3 remote-as 65002",
            " network 10.10.10.10 mask 255.255.255.255", " exit", "end",
            "show ip bgp summary", "show ip bgp",
            "! R3", "conf t", "router bgp 65002",
            " neighbor 172.16.23.2 remote-as 65001", " exit", "end",
            "show ip bgp summary", "show ip route bgp",
        ],
        "checks": [
            {"id": "r2-nbr", "desc": "R2 has an established session to AS 65002",
             "test": _chk4_up("R2")},
            {"id": "r3-nbr", "desc": "R3 has an established session to AS 65001",
             "test": _chk4_up("R3")},
            {"id": "r2-originates", "desc": "R2 originates 10.10.10.10/32 into BGP",
             "test": _chk4_orig},
            {"id": "r3-learns", "desc": "R3 has a BGP route to 10.10.10.10/32",
             "test": _chk4_learn},
            {"id": "r1-ospf-intact", "desc": "R1↔R2 OSPF adjacency intact", "test": _chk4_ospf},
        ],
    },

    {
        "id": "lab-ospf-multiarea",
        "chapter": "ch20",
        "title": "Lab 5 — OSPF Multi-Area with an ABR",
        "difficulty": "Exam level",
        "blueprint": "ENARSI 3.4 — Multi-area OSPF, ABRs, inter-area routes",
        "minutes": 35,
        "brief": "R2 is the ABR between Area 0 (R1) and Area 1 (R3). Get both adjacencies up, "
                 "then confirm R1 sees Area 1 networks as inter-area (O IA) routes.",
        "topology": {
            "devices": [
                R("R1", 120, 90, {"Loopback0": {"ip": "10.10.10.10/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.1/24"}}),
                R("R2", 340, 90, {"Loopback0": {"ip": "10.22.22.22/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.2/24"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.2/24"}}),
                R("R3", 560, 90, {"Loopback0": {"ip": "10.33.33.33/32"},
                                  "Loopback1": {"ip": "172.31.3.1/24"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.3/24"}}),
            ],
            "preconfig": _pre5,
        },
        "tasks": [
            "R1 and R2 are already in area 0. Put R2's g0/1 and R3 in area 1 (both sides must agree).",
            "Make R3 advertise its Loopback0 and Loopback1 inside area 1.",
            "Make sure R2 becomes an ABR (one interface in area 0, one in area 1).",
            'Verify on R1: show ip route should list R3 prefixes as "O IA".',
        ],
        "hint": 'On R2: "no network 10.23.0.0 0.0.0.255 area 0" then '
                '"network 10.23.0.0 0.0.0.255 area 1". Do the same on R3, and add the loopbacks '
                "with a 0.0.0.0 wildcard.",
        "solution": [
            "! R2", "conf t", "router ospf 1",
            " no network 10.23.0.0 0.0.0.255 area 0",
            " network 10.23.0.0 0.0.0.255 area 1", " exit", "end",
            "show ip ospf neighbor",
            "! R3", "conf t", "router ospf 1",
            " no network 10.23.0.0 0.0.0.255 area 0",
            " network 10.23.0.0 0.0.0.255 area 1",
            " network 10.33.33.33 0.0.0.0 area 1",
            " network 172.31.3.1 0.0.0.0 area 1", " exit", "end",
            "show ip ospf neighbor", "show ip route ospf",
        ],
        "checks": [
            {"id": "r2r3-full", "desc": "R2↔R3 adjacency is FULL (same area)", "test": _chk5_full},
            {"id": "r3-area1", "desc": "R3 advertises 10.23.0.0/24 in area 1", "test": _chk5_area1},
            {"id": "abr", "desc": "R2 is an ABR (interfaces in area 0 and area 1)", "test": _chk5_abr},
            {"id": "r1-ia", "desc": "R1 learns R3's loopback /32 as an inter-area route (O IA)",
             "test": _chk5_ia},
            {"id": "r1-reach", "desc": "R1 can ping 172.31.3.1", "test": _chk5_ping},
        ],
    },

    {
        "id": "lab-ospf-default",
        "chapter": "ch20",
        "title": "Lab 6 — OSPF Default-Information Originate",
        "difficulty": "Exam level",
        "blueprint": "ENARSI 3.5 — OSPF path selection & default routing",
        "minutes": 25,
        "brief": "The branch (R3) has no route to the internet prefix 203.0.113.0/24, which "
                 "hangs off R1. Push a default route into OSPF from the edge so every router "
                 "can reach it — but only after R1 itself has a valid default.",
        "topology": {
            "devices": [
                R("R1", 120, 90, {"Loopback0": {"ip": "10.10.10.10/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.1/24"},
                                  "GigabitEthernet0/2": {"ip": "203.0.113.1/24"}}),
                R("R2", 340, 90, {"Loopback0": {"ip": "10.22.22.22/32"},
                                  "GigabitEthernet0/0": {"ip": "10.12.0.2/24"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.2/24"}}),
                R("R3", 560, 90, {"Loopback0": {"ip": "10.33.33.33/32"},
                                  "GigabitEthernet0/1": {"ip": "10.23.0.3/24"}}),
            ],
            "preconfig": _pre6,
        },
        "tasks": [
            "Bring the remaining links into OSPF area 0 (R2 g0/1 and R3 g0/1) so all three are adjacent.",
            "On R1, create a static default route pointing to the internet gateway 203.0.113.254.",
            'Inject that default with "default-information originate" so R2 and R3 learn 0.0.0.0/0.',
            'Verify on R3: "show ip route" shows O*E2 0.0.0.0/0.',
        ],
        "hint": "A static default alone does not propagate. Under router ospf 1 on R1: "
                "default-information originate. Without the always keyword it only advertises "
                "if a default already exists locally — that is the exam trap.",
        "solution": [
            "! R2", "conf t", "interface g0/1", " ip ospf 1 area 0", " exit", "end",
            "show ip ospf neighbor",
            "! R3", "conf t", "interface g0/1", " ip ospf 1 area 0", " exit", "end",
            "show ip ospf neighbor",
            "! R1", "conf t", "ip route 0.0.0.0 0.0.0.0 203.0.113.254",
            "router ospf 1", " default-information originate", " exit", "end",
            "show ip route",
        ],
        "checks": [
            {"id": "nbrs", "desc": "All three routers are adjacent (R2 has two FULL neighbors)",
             "test": _chk6_nbrs},
            {"id": "r1-static", "desc": "R1 has a static default route via 203.0.113.254",
             "test": _chk6_static},
            {"id": "originate", "desc": "R1 is configured with default-information originate",
             "test": _chk6_orig},
            {"id": "r3-default", "desc": "R3 learns 0.0.0.0/0 as an OSPF external (O*E2) route",
             "test": _chk6_r3_default},
            {"id": "r3-internet", "desc": "R3 can ping 203.0.113.254", "test": _chk6_ping},
        ],
    },
]


def build_lab(lab: dict) -> dict:
    topo = M.init_lab(lab["topology"])
    # preconfig callbacks may install partial dicts; normalise once more
    for dev in topo["devices"]:
        if dev.get("ospf"):
            dev["ospf"] = M.normalize_ospf(dev["ospf"])
        if dev.get("eigrp"):
            dev["eigrp"] = M.normalize_eigrp(dev["eigrp"])
        if dev.get("bgp"):
            dev["bgp"].setdefault("neighbors", [])
            dev["bgp"].setdefault("networks", [])
    return topo


def public_lab(lab: dict) -> dict:
    """Serialisable description for the API (no callables)."""
    topo_devs = lab["topology"]["devices"]
    return {
        "id": lab["id"], "title": lab["title"], "difficulty": lab["difficulty"],
        "blueprint": lab["blueprint"], "minutes": lab["minutes"], "brief": lab["brief"],
        "tasks": lab["tasks"], "hint": lab["hint"], "solution": lab["solution"],
        "devices": [{"hostname": d["hostname"], "x": d["x"], "y": d["y"],
                     "role": d.get("role", "router"),
                     "intf": {k: {kk: vv for kk, vv in v.items() if kk != "mtu" or vv != 1500}
                              for k, v in d["intf"].items()}}
                    for d in topo_devs],
        "checks": [{"id": c["id"], "desc": c["desc"]} for c in lab["checks"]],
    }


# The routing protocol each hand-written lab drills. A chapter may only show
# walk-throughs of its own subject: Lab 4 is a BGP lab and has no business
# appearing in an OSPF chapter's menu, however it was originally filed.
LAB_PROTOCOL: dict[str, str] = {
    "ospf-single-area": "ospf",
    "lab-ospf-mtu": "ospf",
    "lab-eigrp-ospf": "eigrp",
    "lab-bgp-ebgp": "bgp",
    "lab-ospf-multiarea": "ospf",
    "lab-ospf-default": "ospf",
}


def labs_for_chapter(chapter_id: str) -> list[dict]:
    """The hand-written labs whose subject matches this chapter.

    The written ``chapter`` field is where a lab was filed; the protocol is what
    it actually teaches, and the protocol is what a student studying a topic
    should be shown. Labs remain reachable by id regardless of this filter.
    """
    from . import genlabs

    proto = genlabs.chapter_protocol(chapter_id)
    return [l for l in LABS if l.get("chapter") == chapter_id
            and (proto is None or LAB_PROTOCOL.get(l["id"]) == proto)]
