"""
Randomised lab generator.

Produces labs structurally identical to the hand-written ones (same dict shape,
same check contract) but with a fresh random seed: different addressing,
process IDs, loopbacks, area splits and — for the troubleshooting template — a
different pre-injected fault each attempt.

Guaranteed properties, asserted in tests:
  * a generated lab builds without error
  * it does NOT start at 100%
  * its own `solution` reaches 100%
  * re-drawing with the same seed is reproducible
"""
from __future__ import annotations

import random

from . import model as M


def _R(hostname, x, y, intf):
    return {"hostname": hostname, "x": x, "y": y, "intf": intf, "role": "router"}


# --------------------------------------------------- protocol-neutral template
def _static_routes(rng: random.Random, lab_id: str) -> dict:
    """Chapter-agnostic: reach a remote loopback with static routes only.

    Used by chapters whose subject is not a routing protocol (static routing,
    default routes, path selection) so they still get a lab that is on-topic
    instead of an OSPF or BGP drill.
    """
    p2 = rng.choice([19, 27, 33, 48, 61])
    lo = [rng.randint(1, 223) for _ in range(3)]
    lo_ip = lambda i: f"{lo[i]}.{lo[i]}.{lo[i]}.{lo[i]}"      # noqa: E731
    r1_lo, r2_lo, r3_lo = lo_ip(0), lo_ip(1), lo_ip(2)
    net12, net23 = f"10.{p2}.12", f"10.{p2}.23"

    topo_devs = [
        _R("R1", 120, 90, {"Loopback0": {"ip": f"{r1_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.1/24"}}),
        _R("R2", 340, 90, {"Loopback0": {"ip": f"{r2_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.2/24"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.2/24"}}),
        _R("R3", 560, 90, {"Loopback0": {"ip": f"{r3_lo}/32"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.3/24"}}),
    ]

    chk = [
        {"id": "r1-reaches-r3",
         "desc": f"R1 can reach {r3_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R1"), r3_lo)},
        {"id": "r3-reaches-r1",
         "desc": f"R3 can reach {r1_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
        {"id": "r1-route-static",
         "desc": f"R1 reaches {r3_lo}/32 through a static route",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R1"), r3_lo, 32, "static")},
        {"id": "r3-route-static",
         "desc": f"R3 reaches {r1_lo}/32 through a static route",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R3"), r1_lo, 32, "static")},
    ]

    return {
        "id": lab_id,
        "title": f"Generated — Static Routes Across Two Hops (10.{p2}.0.0)",
        "difficulty": "Warm-up",
        "blueprint": "CCNA 2.2 — static routing and next-hop resolution",
        "minutes": 12,
        "brief": f"R1 and R3 are not connected to each other — R2 sits between them. With no "
                 f"routing protocol running, give R1 a path to {r3_lo}/32 and R3 a path to "
                 f"{r1_lo}/32 using static routes. R2 already knows both links.",
        "topology": {"devices": topo_devs},
        "tasks": [
            f"On R1 add a static route to the R3 side: {r3_lo}/32 via {net12}.2.",
            f"On R3 add a static route to the R1 side: {r1_lo}/32 via {net23}.2.",
            f"R2 is not the destination but it must forward: give it routes to both "
            f"{r1_lo}/32 (via {net12}.1) and {r3_lo}/32 (via {net23}.3).",
            "Verify every prefix shows as S in show ip route static.",
            f"Confirm R1 can ping {r3_lo} and R3 can ping {r1_lo}.",
        ],
        "hint": "A static route needs a next hop the router already has a connected route "
                "for. R1 points at R2 on the shared /24 rather than straight at R3, and the "
                "return path matters as much as the forward one — a ping that leaves but "
                "cannot come back looks exactly like no route at all.",
        "solution": [
            "! R1", "conf t",
            f" ip route {r3_lo} 255.255.255.255 {net12}.2", " end", "show ip route static",
            "! R2", "conf t",
            f" ip route {r1_lo} 255.255.255.255 {net12}.1",
            f" ip route {r3_lo} 255.255.255.255 {net23}.3", " end", "show ip route static",
            "! R3", "conf t",
            f" ip route {r1_lo} 255.255.255.255 {net23}.2", " end", "show ip route static",
        ],
        "checks": chk,
    }


# ---------------------------------------------------------------- template A
def _single_area(rng: random.Random, lab_id: str) -> dict:
    """Ch19-level: build OSPF area 0 across a three-router line."""
    pid = rng.choice([1, 1, 10, 42, 100])
    p2 = rng.choice([17, 24, 30, 44])                # second octet of the /24 links
    lo = [rng.randint(1, 223) for _ in range(3)]

    def lo_ip(i):
        return f"{lo[i]}.{lo[i]}.{lo[i]}.{lo[i]}"

    r1_lo, r2_lo, r3_lo = lo_ip(0), lo_ip(1), lo_ip(2)
    net12 = f"10.{p2}.12"       # 3-octet prefix; host octet added at use
    net23 = f"10.{p2}.23"

    topo_devs = [
        _R("R1", 120, 90, {"Loopback0": {"ip": f"{r1_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.1/24"}}),
        _R("R2", 340, 90, {"Loopback0": {"ip": f"{r2_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.2/24"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.2/24"}}),
        _R("R3", 560, 90, {"Loopback0": {"ip": f"{r3_lo}/32"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.3/24"}}),
    ]

    # ---- checks: closures over the generated values
    def nbr(t, host):
        return M.ospf_neighbors(t, M.by_name(t, host))

    chk = [
        {"id": "nbr-r1",
         "desc": "R1 has a FULL OSPF adjacency",
         "test": lambda t: any(n["state"] == "FULL" for n in nbr(t, "R1"))},
        {"id": "nbr-r2",
         "desc": "R2 has TWO FULL adjacencies",
         "test": lambda t: len([n for n in nbr(t, "R2") if n["state"] == "FULL"]) == 2},
        {"id": "nbr-r3",
         "desc": "R3 has a FULL OSPF adjacency",
         "test": lambda t: any(n["state"] == "FULL" for n in nbr(t, "R3"))},
        {"id": "r1-to-r3",
         "desc": f"R1 can reach {r3_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R1"), r3_lo)},
        {"id": "r3-to-r1",
         "desc": f"R3 can reach {r1_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
        {"id": "ospf-route",
         "desc": f"R3 installs {r1_lo}/32 as an OSPF route",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R3"), r1_lo, 32, "ospf")},
        {"id": "pid",
         "desc": f"All three routers run OSPF process {pid}",
         "test": lambda t: all(
             (M.by_name(t, h).get("ospf") or {}).get("pid") == pid for h in ("R1", "R2", "R3"))},
    ]

    solution = ["! R1", "conf t", f"router ospf {pid}",
                f" network {net12}.0 0.0.0.255 area 0",
                f" network {r1_lo} 0.0.0.0 area 0", " exit", "end",
                "show ip ospf neighbor", "show ip route ospf",
                "! R2", "conf t", f"router ospf {pid}",
                f" network {net12}.0 0.0.0.255 area 0",
                f" network {net23}.0 0.0.0.255 area 0",
                f" network {r2_lo} 0.0.0.0 area 0", " exit", "end",
                "show ip ospf neighbor",
                "! R3", "conf t", f"router ospf {pid}",
                f" network {net23}.0 0.0.0.255 area 0",
                f" network {r3_lo} 0.0.0.0 area 0", " exit", "end",
                "show ip ospf neighbor", "show ip route ospf"]

    return {
        "id": lab_id,
        "title": f"Generated — OSPF Single-Area ({pid}, 10.{p2}.0.0)",
        "difficulty": "Warm-up",
        "blueprint": "CCNA 3.4 / ENARSI 3.1 — single-area OSPFv2",
        "minutes": 15,
        "brief": f"Three routers are cabled in a line. Bring up OSPF process {pid} in area 0 on "
                 f"every link so each router can reach the other two loopbacks. Every router must "
                 f"run process {pid}.",
        "topology": {"devices": topo_devs},
        "tasks": [
            f"Start OSPF process {pid} on all three routers.",
            f"Enable OSPF on both links in area 0 (10.{p2}.12.0/24 and 10.{p2}.23.0/24).",
            "Include every loopback — they have no neighbours, so they are safe to advertise.",
            "Verify every loopback appears as an O route on the far side.",
        ],
        "hint": f"Fastest path is `router ospf {pid}` then a network statement per interface, "
                f"wildcard 0.0.0.255 for the /24s and 0.0.0.0 for the /32 loopbacks.",
        "solution": solution,
        "checks": chk,
        "generated": True,
    }


# ---------------------------------------------------------------- template B
def _mtu_fault(rng: random.Random, lab_id: str) -> dict:
    """Ch20-level: pre-inject an adjacency fault, ask the student to find and fix it."""
    pid = rng.choice([1, 1, 7, 33])
    p2 = rng.choice([17, 24, 30, 44])
    bad_mtu = rng.choice([1400, 1450, 900, 1200])
    fault = rng.choice(["mtu", "area"])
    lo = [rng.randint(1, 223) for _ in range(3)]
    lo_ip = lambda i: f"{lo[i]}.{lo[i]}.{lo[i]}.{lo[i]}"  # noqa: E731
    r1_lo, r2_lo, r3_lo = lo_ip(0), lo_ip(1), lo_ip(2)
    net12, net23 = f"10.{p2}.12", f"10.{p2}.23"

    topo_devs = [
        _R("R1", 120, 90, {"Loopback0": {"ip": f"{r1_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.1/24"}}),
        _R("R2", 340, 90, {"Loopback0": {"ip": f"{r2_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.2/24"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.2/24",
                                                  "mtu": bad_mtu if fault == "mtu" else 1500}}),
        _R("R3", 560, 90, {"Loopback0": {"ip": f"{r3_lo}/32"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.3/24", "mtu": 1500}}),
    ]

    def preconfig(devices):
        by = {d["hostname"]: d for d in devices}
        area23 = 1 if fault == "area" else 0
        by["R1"]["ospf"] = {"pid": pid, "area": 0, "routers": [
            {"net": net12 + ".0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
            {"net": r1_lo, "pref": 32, "area": 0, "wild": "0.0.0.0"}]}
        by["R2"]["ospf"] = {"pid": pid, "area": 0, "routers": [
            {"net": net12 + ".0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
            {"net": r2_lo, "pref": 32, "area": 0, "wild": "0.0.0.0"},
            {"net": net23 + ".0", "pref": 24, "area": area23, "wild": "0.0.0.255"}]}
        by["R3"]["ospf"] = {"pid": pid, "area": 0, "routers": [
            {"net": net23 + ".0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
            {"net": r3_lo, "pref": 32, "area": 0, "wild": "0.0.0.0"}]}

    chk = [
        {"id": "r2r3-full",
         "desc": "R2 and R3 form a FULL adjacency",
         "test": lambda t: any(n["state"] == "FULL" and n["nbrRid"] == r3_lo
                               for n in M.ospf_neighbors(t, M.by_name(t, "R2")))},
        {"id": "no-collateral",
         "desc": "R1↔R2 stays FULL — the working adjacency is untouched",
         "test": lambda t: any(n["state"] == "FULL"
                               for n in M.ospf_neighbors(t, M.by_name(t, "R1")))},
        {"id": "r1-learns-r3",
         "desc": f"R1 learns {r3_lo}/32 over OSPF",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R1"), r3_lo, 32, "ospf")},
        {"id": "area0",
         "desc": f"{net23}.0/24 is in area 0 on both R2 and R3",
         "test": lambda t: all(
             any(r["net"] == net23 + ".0" and r["pref"] == 24 and r["area"] == 0
                 for r in (M.by_name(t, h).get("ospf") or {}).get("routers", []))
             for h in ("R2", "R3"))},
        {"id": "reach",
         "desc": f"R3 can reach {r1_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
    ]

    sol = []
    if fault == "area":
        sol += ["! R2", "conf t", f"router ospf {pid}",
                f" no network {net23}.0 0.0.0.255 area 1",
                f" network {net23}.0 0.0.0.255 area 0", " exit", "end"]
    else:
        sol += ["! R2", "conf t", "interface g0/1", " ip ospf mtu-ignore", " exit", "end"]
        sol += ["! R3", "conf t", "interface g0/1", " ip ospf mtu-ignore", " exit", "end"]
    sol += ["show ip ospf neighbor", "show ip route ospf"]

    fault_text = (
        f"R2's interface toward R3 was left in area 1 while R3 is in area 0, so the pair never "
        f"becomes adjacent."
        if fault == "area" else
        f"R2's interface toward R3 has an MTU of {bad_mtu} while R3 uses 1500, so the pair stalls "
        f"in EXSTART/EXCHANGE."
    )

    return {
        "id": lab_id,
        "title": f"Generated — OSPF Troubleshooting ({'area' if fault == 'area' else 'MTU'} fault)",
        "difficulty": "Core skill",
        "blueprint": "CCNA 3.4.a / ENARSI 3.2 — troubleshoot OSPF adjacencies",
        "minutes": 20,
        "brief": "R1↔R2 is healthy. R2↔R3 never reaches FULL. Find out why and fix it without "
                 "breaking the adjacency that already works.",
        "topology": {"devices": topo_devs, "preconfig": preconfig},
        "tasks": [
            "Confirm R1↔R2 is FULL and leave it alone.",
            "Run `show ip ospf neighbor` on R2 and R3 and read the state.",
            "Identify the mismatched parameter and correct it.",
            "Recheck that all three routers can reach every loopback.",
        ],
        "hint": "Compare the two sides of the R2↔R3 link: area number, MTU, and hello timers. "
                "Remember `show ip ospf interface` prints the MTU and area per interface.",
        "solution": sol,
        "checks": chk,
        "generated": True,
        "_fault": fault,
        "_answer_text": fault_text,
    }


# ---------------------------------------------------------------- template C
def _multiarea(rng: random.Random, lab_id: str) -> dict:
    """Ch19/Ch20 multi-area: R2 becomes an ABR between area 0 and area 1."""
    pid = rng.choice([1, 1, 5, 20])
    p2 = rng.choice([17, 24, 30, 44])
    area_x = rng.choice([1, 2, 3])
    lo = [rng.randint(1, 223) for _ in range(3)]
    lo_ip = lambda i: f"{lo[i]}.{lo[i]}.{lo[i]}.{lo[i]}"  # noqa: E731
    r1_lo, r2_lo, r3_lo = lo_ip(0), lo_ip(1), lo_ip(2)
    net12, net23 = f"10.{p2}.12", f"10.{p2}.23"

    topo_devs = [
        _R("R1", 120, 90, {"Loopback0": {"ip": f"{r1_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.1/24"}}),
        _R("R2", 340, 90, {"Loopback0": {"ip": f"{r2_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.2/24"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.2/24"}}),
        _R("R3", 560, 90, {"Loopback0": {"ip": f"{r3_lo}/32"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.3/24"}}),
    ]

    def nbr(t, host):
        return M.ospf_neighbors(t, M.by_name(t, host))

    def area_of(t, host, net):
        return [r["area"] for r in (M.by_name(t, host).get("ospf") or {}).get("routers", [])
                if r["net"] == net and r["pref"] == 24]

    chk = [
        {"id": "r1-area0",
         "desc": f"R1 has a FULL adjacency in area 0",
         "test": lambda t: any(n["state"] == "FULL" for n in nbr(t, "R1"))},
        {"id": "r2-both",
         "desc": f"R2 forms TWO FULL adjacencies (it is the ABR)",
         "test": lambda t: len([n for n in nbr(t, "R2") if n["state"] == "FULL"]) == 2},
        {"id": "r3-areax",
         "desc": f"R3 has a FULL adjacency to R2",
         "test": lambda t: any(n["state"] == "FULL" for n in nbr(t, "R3"))},
        {"id": "split",
         "desc": f"{net12}.0/24 sits in area 0 and {net23}/24 sits in area {area_x} on R2",
         "test": lambda t: area_of(t, "R2", net12 + ".0") == [0]
                           and area_of(t, "R2", net23 + ".0") == [area_x]},
        {"id": "inter-area",
         "desc": f"R1 reaches {r3_lo} across the area boundary (an O IA route)",
         "test": lambda t: any(r["net"] == r3_lo and r["pref"] == 32 and "IA" in r["code"]
                               for r in M.routing_table(t, M.by_name(t, "R1")))},
        {"id": "reach",
         "desc": f"R3 can reach {r1_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
    ]

    solution = ["! R1", "conf t", f"router ospf {pid}",
                f" network {net12}.0 0.0.0.255 area 0",
                f" network {r1_lo} 0.0.0.0 area 0", " exit", "end",
                "! R2 (ABR)", "conf t", f"router ospf {pid}",
                f" network {net12}.0 0.0.0.255 area 0",
                f" network {r2_lo} 0.0.0.0 area 0",
                f" network {net23}.0 0.0.0.255 area {area_x}", " exit", "end",
                "! R3", "conf t", f"router ospf {pid}",
                f" network {net23}.0 0.0.0.255 area {area_x}",
                f" network {r3_lo} 0.0.0.0 area {area_x}", " exit", "end",
                "show ip ospf neighbor", "show ip route ospf"]

    return {
        "id": lab_id,
        "title": f"Generated — OSPF Multi-Area (ABR, area {area_x})",
        "difficulty": "Core skill",
        "blueprint": "CCNA 3.4 / ENARSI 3.1 — multi-area OSPF and ABRs",
        "minutes": 20,
        "brief": f"R2 must become an Area Border Router: {net12}.0/24 and its loopback in area 0, "
                 f"{net23}.0/24 and R3's loopback in area {area_x}. R1 must learn R3's loopback as "
                 f"an inter-area (O IA) route.",
        "topology": {"devices": topo_devs},
        "tasks": [
            f"Put {net12}.0/24 and {r1_lo}/32 in area 0 on R1.",
            f"On R2, put the R1-facing link in area 0 and the R3-facing link in area {area_x}.",
            f"Put {net23}.0/24 and {r3_lo}/32 in area {area_x} on R3.",
            "Verify R1 sees R3's loopback as O IA — not O.",
        ],
        "hint": "An ABR has at least one interface in area 0 and at least one in another area. "
                "The area number goes at the end of each network statement.",
        "solution": solution,
        "checks": chk,
        "generated": True,
    }


# ---------------------------------------------------------------- template D
def _network_types(rng: random.Random, lab_id: str) -> dict:
    """Ch21: fix a mixed broadcast / point-to-point network type on one link.

    A network-type mismatch is the chapter's signature failure: the adjacency
    reaches FULL but no routes are installed. The check pins that behaviour.
    """
    pid = rng.choice([1, 1, 4, 12])
    p2 = rng.choice([17, 24, 30, 44])
    lo = [rng.randint(1, 223) for _ in range(3)]
    lo_ip = lambda i: f"{lo[i]}.{lo[i]}.{lo[i]}.{lo[i]}"  # noqa: E731
    r1_lo, r2_lo, r3_lo = lo_ip(0), lo_ip(1), lo_ip(2)
    net12, net23 = f"10.{p2}.12", f"10.{p2}.23"

    topo_devs = [
        _R("R1", 120, 90, {"Loopback0": {"ip": f"{r1_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.1/24"}}),
        _R("R2", 340, 90, {"Loopback0": {"ip": f"{r2_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{net12}.2/24"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.2/24"}}),
        _R("R3", 560, 90, {"Loopback0": {"ip": f"{r3_lo}/32"},
                           "GigabitEthernet0/1": {"ip": f"{net23}.3/24"}}),
    ]

    def preconfig(devices):
        by = {d["hostname"]: d for d in devices}
        for h, nets in (("R1", [(net12 + ".0", r1_lo)]),
                        ("R2", [(net12 + ".0", r2_lo), (net23 + ".0", None)]),
                        ("R3", [(net23 + ".0", r3_lo)])):
            routers = []
            for net, l in nets:
                routers.append({"net": net, "pref": 24, "area": 0, "wild": "0.0.0.255"})
            for ip in ([r1_lo] if h == "R1" else [r2_lo] if h == "R2" else [r3_lo]):
                routers.append({"net": ip, "pref": 32, "area": 0, "wild": "0.0.0.0"})
            by[h]["ospf"] = {"pid": pid, "area": 0, "routers": routers}
        # inject the fault: R2's R3-facing link is point-to-point, R3 is broadcast
        by["R2"]["intf"]["GigabitEthernet0/1"]["ospfNet"] = "point-to-point"

    chk = [
        {"id": "r2r3-full",
         "desc": "R2 and R3 are FULL neighbours (this already works — do not break it)",
         "test": lambda t: any(n["state"] == "FULL" and n["nbrRid"] == r3_lo
                               for n in M.ospf_neighbors(t, M.by_name(t, "R2")))},
        {"id": "types-match",
         "desc": f"Both ends of {net23}.0/24 use the same OSPF network type",
         "test": lambda t: (M.by_name(t, "R2")["intf"]["GigabitEthernet0/1"]
                            .get("ospfNet", "broadcast")
                            == M.by_name(t, "R3")["intf"]["GigabitEthernet0/1"]
                            .get("ospfNet", "broadcast"))},
        {"id": "r1-learns-r3",
         "desc": f"R1 installs {r3_lo}/32 as an OSPF route (this is what the mismatch broke)",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R1"), r3_lo, 32, "ospf")},
        {"id": "r3-learns-r1",
         "desc": f"R3 installs {r1_lo}/32 as an OSPF route",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R3"), r1_lo, 32, "ospf")},
        {"id": "reach",
         "desc": f"R3 can reach {r1_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
    ]

    solution = ["! R2 — make the R3 link match R3 (broadcast is the default)",
                "conf t", "interface g0/1", " no ip ospf network point-to-point",
                " exit", "end",
                "show ip ospf neighbor", "show ip route ospf"]

    return {
        "id": lab_id,
        "title": "Generated — OSPF Network Type Mismatch",
        "difficulty": "Tricky",
        "blueprint": "CCNA 3.4.b/c — point-to-point and broadcast network types",
        "minutes": 15,
        "brief": f"R1↔R2 routes fine. R2 and R3 are FULL neighbours but R1 never learns "
                 f"R3's loopback. A network type on one side of {net23}.0/24 was changed by hand.",
        "topology": {"devices": topo_devs, "preconfig": preconfig},
        "tasks": [
            "Confirm R2↔R3 is FULL — this fault does NOT break the adjacency.",
            "Compare the OSPF network type on both ends: `show ip ospf interface g0/1`.",
            "Make both ends the same network type.",
            "Verify R1 now installs R3's loopback as an O route.",
        ],
        "hint": "A network-type mismatch lets the adjacency reach FULL and still installs no "
                "routes, because each side expects different LSA detail (a DR on one side, none "
                "on the other). `show ip ospf interface g0/1` reports the type as the State field.",
        "solution": solution,
        "checks": chk,
        "generated": True,
        "_fault": "network-type",
    }


# ================================================================ helpers
def _loop(i: int) -> str:
    """Deterministic-looking but seed-random loopback, always a valid /32."""
    return f"{i}.{i}.{i}.{i}"


def _line_topology(rng, names=("R1", "R2", "R3"), p2=None):
    """Three routers cabled R1—R2—R3, fresh addressing."""
    p2 = p2 or rng.choice([17, 24, 30, 44, 61, 88])
    lo = [rng.randint(2, 220) for _ in names]
    ips = {h: _loop(lo[i]) for i, h in enumerate(names)}
    n12, n23 = f"10.{p2}.12", f"10.{p2}.23"     # prefixes; ".0" added where a network is meant
    devs = [
        _R(names[0], 120, 90, {"Loopback0": {"ip": f"{ips[names[0]]}/32"},
                               "GigabitEthernet0/0": {"ip": f"{n12}.1/24"}}),
        _R(names[1], 340, 90, {"Loopback0": {"ip": f"{ips[names[1]]}/32"},
                               "GigabitEthernet0/0": {"ip": f"{n12}.2/24"},
                               "GigabitEthernet0/1": {"ip": f"{n23}.2/24"}}),
        _R(names[2], 560, 90, {"Loopback0": {"ip": f"{ips[names[2]]}/32"},
                               "GigabitEthernet0/1": {"ip": f"{n23}.3/24"}}),
    ]
    return devs, ips, n12, n23


# ---------------------------------------------------------------- template E
def _passive_interface(rng: random.Random, lab_id: str) -> dict:
    """Ch20: OSPF is up everywhere but the loopbacks are still advertised by
    a network statement — the student must make the loopbacks passive."""
    pid = rng.choice([1, 1, 10, 42])
    devs, ips, n12, n23 = _line_topology(rng)
    r1_lo, r2_lo, r3_lo = ips["R1"], ips["R2"], ips["R3"]

    def preconfig(devices):
        by = {d["hostname"]: d for d in devices}
        spec = {"R1": ([(n12 + ".0", 24)], r1_lo),
                "R2": ([(n12 + ".0", 24), (n23 + ".0", 24)], r2_lo),
                "R3": ([(n23 + ".0", 24)], r3_lo)}
        for h, (nets, lo) in spec.items():
            routers = [{"net": n, "pref": p, "area": 0, "wild": "0.0.0.255"}
                       for n, p in nets]
            routers.append({"net": lo, "pref": 32, "area": 0, "wild": "0.0.0.0"})
            by[h]["ospf"] = {"pid": pid, "area": 0, "routers": routers}

    def passive_on(t, host):
        d = M.by_name(t, host)
        o = d.get("ospf") or {}
        return any(str(x).startswith(("Lo", "loop", "Loop"))
                   for x in (o.get("passive") or [])) or all(
            c.get("ospfPassive") for n, c in d["intf"].items()
            if n.startswith(("Lo", "loop", "Loop")) and c.get("ip"))

    chk = [
        {"id": "nbrs", "desc": "All three adjacencies are FULL",
         "test": lambda t: all(len([n for n in M.ospf_neighbors(t, M.by_name(t, h))
                                    if n["state"] == "FULL"]) == (2 if h == "R2" else 1)
                               for h in ("R1", "R2", "R3"))},
        {"id": "lo-r1", "desc": "R1's loopback is passive",
         "test": lambda t: passive_on(t, "R1")},
        {"id": "lo-r2", "desc": "R2's loopback is passive",
         "test": lambda t: passive_on(t, "R2")},
        {"id": "lo-r3", "desc": "R3's loopback is passive",
         "test": lambda t: passive_on(t, "R3")},
        {"id": "still-advertised",
         "desc": f"R3 still learns {r1_lo}/32 (passive does not stop advertisement)",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R3"), r1_lo, 32, "ospf")},
        {"id": "reach", "desc": f"R3 can reach {r1_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
    ]

    solution = []
    for h, lo in (("R1", r1_lo), ("R2", r2_lo), ("R3", r3_lo)):
        solution += [f"! {h}", "conf t", f"router ospf {pid}",
                     " passive-interface Loopback0", " exit", "end",
                     "show ip ospf interface brief"]

    return {
        "id": lab_id,
        "title": f"Generated — Passive Interface on the Loopbacks (process {pid})",
        "difficulty": "Warm-up",
        "blueprint": "ENARSI 3.1.d / CCNA 3.4 — passive interfaces",
        "minutes": 12,
        "brief": "OSPF is already running everywhere and every loopback is advertised by a "
                 "network statement. Hellos are being sent out of loopbacks that have no possible "
                 "neighbour. Stop that without dropping the loopback from OSPF.",
        "topology": {"devices": devs, "preconfig": preconfig},
        "tasks": [
            "Confirm every adjacency is FULL before you change anything.",
            "Make the loopback on each router passive.",
            "Prove the loopback subnets are still advertised after the change.",
            "Check `show ip ospf interface brief` — a passive interface shows no neighbours.",
        ],
        "hint": "`passive-interface Loopback0` under `router ospf` stops Hellos on that "
                "interface but the network statement still places the prefix in OSPF. It is not "
                "the same as removing the network statement.",
        "solution": solution,
        "checks": chk,
        "generated": True,
    }


# ---------------------------------------------------------------- template F
def _default_route(rng: random.Random, lab_id: str) -> dict:
    """Ch20: R2 has no OSPF at all on the R2-R3 side; R3 must learn a default."""
    pid = rng.choice([1, 1, 7, 55])
    devs, ips, n12, n23 = _line_topology(rng)
    r1_lo, r2_lo, r3_lo = ips["R1"], ips["R2"], ips["R3"]

    def preconfig(devices):
        by = {d["hostname"]: d for d in devices}
        by["R1"]["ospf"] = {"pid": pid, "area": 0, "routers": [
            {"net": n12 + ".0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
            {"net": r1_lo, "pref": 32, "area": 0, "wild": "0.0.0.0"}]}
        by["R2"]["ospf"] = {"pid": pid, "area": 0, "routers": [
            {"net": n12 + ".0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
            {"net": n23 + ".0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
            {"net": r2_lo, "pref": 32, "area": 0, "wild": "0.0.0.0"}]}
        by["R3"]["ospf"] = {"pid": pid, "area": 0, "routers": [
            {"net": n23 + ".0", "pref": 24, "area": 0, "wild": "0.0.0.255"},
            {"net": r3_lo, "pref": 32, "area": 0, "wild": "0.0.0.0"}]}

    chk = [
        {"id": "full", "desc": "R1↔R2 and R2↔R3 are FULL",
         "test": lambda t: all(len([n for n in M.ospf_neighbors(t, M.by_name(t, h))
                                    if n["state"] == "FULL"]) == (2 if h == "R2" else 1)
                               for h in ("R1", "R2", "R3"))},
        {"id": "default-orig", "desc": "R1 runs `default-information originate`",
         "test": lambda t: bool((M.by_name(t, "R1").get("ospf") or {}).get("defaultOriginate"))},
        {"id": "r3-default", "desc": "R3 installs a default route learned over OSPF",
         "test": lambda t: any(r["net"] == "0.0.0.0" and r["pref"] == 0 and "O" in r["code"]
                               for r in M.routing_table(t, M.by_name(t, "R3")))},
        {"id": "r3-reach-r1lo", "desc": f"R3 can reach {r1_lo} through the default",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
    ]

    solution = [
        "! R1 — originate the default that already points at R2",
        "conf t",
        f"ip route 0.0.0.0 0.0.0.0 {n12}.2   ! the default the router should advertise",
        "router ospf " + str(pid),
        " default-information originate",
        " exit", "end",
        "show ip ospf database",
        "! R3 — verify you now have a /0 via OSPF",
        "show ip route ospf",
    ]

    return {
        "id": lab_id,
        "title": "Generated — OSPF Default Route Injection",
        "difficulty": "Core skill",
        "blueprint": "ENARSI 3.1.e / CCNA 3.4 — default-information originate",
        "minutes": 15,
        "brief": f"OSPF is fully converged but R3 has no path to anything outside the OSPF domain. "
                 f"R1 already has a static default pointing at R2; make R3 learn a default over OSPF.",
        "topology": {"devices": devs, "preconfig": preconfig},
        "tasks": [
            "Verify the adjacencies are FULL and R3 has only OSPF routes.",
            "Give R1 a static default route pointing at R2.",
            "Inject the default into OSPF on R1.",
            "Confirm R3 installs a default (0.0.0.0/0) learned over OSPF.",
        ],
        "hint": "`default-information originate` under `router ospf` only advertises a default "
                "if the router already has one. Add `always` if you want to advertise it without "
                "a local default route.",
        "solution": solution,
        "checks": chk,
        "generated": True,
    }


# ---------------------------------------------------------------- template G
def _router_id(rng: random.Random, lab_id: str) -> dict:
    """Ch20: duplicate router-ids break the OSPF domain. Fix and pin the RID."""
    pid = rng.choice([1, 1, 9, 27])
    devs, ips, n12, n23 = _line_topology(rng)
    r1_lo, r2_lo, r3_lo = ips["R1"], ips["R2"], ips["R3"]
    want_rid = rng.choice(["99.99.99.99", "100.100.100.100", "200.200.200.200"])

    def preconfig(devices):
        by = {d["hostname"]: d for d in devices}
        spec = {"R1": ([(n12 + ".0", 24)], r1_lo, None),
                "R2": ([(n12 + ".0", 24), (n23 + ".0", 24)], r2_lo, r1_lo),   # duplicate!
                "R3": ([(n23 + ".0", 24)], r3_lo, None)}
        for h, (nets, lo, rid) in spec.items():
            routers = [{"net": n, "pref": p, "area": 0, "wild": "0.0.0.255"}
                       for n, p in nets]
            routers.append({"net": lo, "pref": 32, "area": 0, "wild": "0.0.0.0"})
            by[h]["ospf"] = {"pid": pid, "area": 0, "routers": routers, "rid": rid}

    chk = [
        {"id": "no-conflict", "desc": "No two routers share a router-id",
         "test": lambda t: not M.ospf_rid_conflict(t)},
        {"id": "r2-rid", "desc": f"R2 has the explicit router-id {want_rid}",
         "test": lambda t: (M.by_name(t, "R2").get("ospf") or {}).get("rid") == want_rid},
        {"id": "nbrs", "desc": "All adjacencies are FULL again",
         "test": lambda t: all(len([n for n in M.ospf_neighbors(t, M.by_name(t, h))
                                    if n["state"] == "FULL"]) == (2 if h == "R2" else 1)
                               for h in ("R1", "R2", "R3"))},
        {"id": "reach", "desc": f"R3 can reach {r1_lo}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), r1_lo)},
    ]

    return {
        "id": lab_id,
        "title": "Generated — Duplicate Router-ID",
        "difficulty": "Tricky",
        "blueprint": "ENARSI 3.2.c / CCNA 3.4 — OSPF router-id",
        "minutes": 15,
        "brief": "R2 was cloned from R1's configuration and kept its router-id. Nothing forms. "
                 "Give R2 the router-id the design calls for and bring the domain back.",
        "topology": {"devices": devs, "preconfig": preconfig},
        "tasks": [
            "Read each router's RID with `show ip ospf` and spot the clash.",
            f"Set R2's router-id explicitly to {want_rid}.",
            "Confirm every adjacency returns to FULL.",
            f"Verify R3 has an OSPF route to {r1_lo}.",
        ],
        "hint": f"Under `router ospf {pid}` run `router-id {want_rid}`. A duplicate RID means both "
                f"routers claim the same identity, so neither accepts the other's LSAs. In real IOS "
                f"you need `clear ip ospf process` for a new RID to take effect.",
        "solution": ["! R2", "conf t", f"router ospf {pid}", f" router-id {want_rid}",
                     " exit", "end", "clear ip ospf process", "show ip ospf",
                     "show ip ospf neighbor"],
        "checks": chk,
        "generated": True,
        "_fault": "router-id",
    }


# ---------------------------------------------------------------- template H
def _cost_routing(rng: random.Random, lab_id: str) -> dict:
    """Ch19: two equal-cost paths already exist; make one the primary by cost."""
    pid = rng.choice([1, 1, 12, 33])
    p2 = rng.choice([10, 20, 40])
    lo = [rng.randint(2, 220) for _ in range(4)]
    l1, l2, l3, l4 = (_loop(x) for x in lo)
    b12, b23 = f"10.{p2}.12", f"10.{p2}.23"
    b14, b43 = f"10.{p2}.14", f"10.{p2}.43"
    a12, a23, a14, a43 = f"{b12}.0", f"{b23}.0", f"{b14}.0", f"{b43}.0"

    devs = [
        _R("R1", 110, 60, {"Loopback0": {"ip": f"{l1}/32"},
                           "GigabitEthernet0/0": {"ip": f"{b12}.1/24"},
                           "GigabitEthernet0/1": {"ip": f"{b14}.1/24"}}),
        _R("R2", 330, 60, {"Loopback0": {"ip": f"{l2}/32"},
                           "GigabitEthernet0/0": {"ip": f"{b12}.2/24"},
                           "GigabitEthernet0/1": {"ip": f"{b23}.2/24"}}),
        _R("R3", 550, 60, {"Loopback0": {"ip": f"{l3}/32"},
                           "GigabitEthernet0/1": {"ip": f"{b23}.3/24"},
                           "GigabitEthernet0/0": {"ip": f"{b43}.3/24"}}),
        _R("R4", 330, 210, {"Loopback0": {"ip": f"{l4}/32"},
                            "GigabitEthernet0/1": {"ip": f"{b14}.4/24"},
                            "GigabitEthernet0/0": {"ip": f"{b43}.4/24"}}),
    ]

    def preconfig(devices):
        by = {k["hostname"]: k for k in devices}
        spec = {"R1": ([a12, a14], l1), "R2": ([a12, a23], l2),
                "R3": ([a23, a43], l3), "R4": ([a14, a43], l4)}
        for h, (nets, l) in spec.items():
            routers = [{"net": n, "pref": 24, "area": 0, "wild": "0.0.0.255"} for n in nets]
            routers.append({"net": l, "pref": 32, "area": 0, "wild": "0.0.0.0"})
            by[h]["ospf"] = {"pid": pid, "area": 0, "routers": routers}

    def next_hop_ifs(t, host, target_lo):
        rows = [r for r in M.routing_table(t, M.by_name(t, host))
                if r["net"] == target_lo and r["pref"] == 32]
        return rows

    def next_hops(t, host, target_lo):
        """Both next-hops R1's SPF can reach the prefix through."""
        return {r["viaNh"] for r in M.ospf_routes(t, M.by_name(t, host))
                if r["net"] == target_lo and r["pref"] == 32}

    # Every check must describe the FINISHED state: the lab already starts at
    # partial credit (the solvability test asserts it does not start solved), so
    # a check asserting the broken starting condition would fail on success.
    chk = [
        {"id": "cost", "desc": "The R1↔R2↔R3 path is cheaper than R1↔R4↔R3",
         "test": lambda t: (M.by_name(t, "R1")["intf"]["GigabitEthernet0/0"].get("ospfCost", 1)
                            < M.by_name(t, "R1")["intf"]["GigabitEthernet0/1"].get("ospfCost", 1))},
        {"id": "one-path", "desc": "R1 now shows a single path to R3's loopback",
         "test": lambda t: len(next_hops(t, "R1", l3)) == 1},
        {"id": "via-r2", "desc": f"The surviving path to {l3} is via R2",
         "test": lambda t: any(str(r.get("viaNh", "")).startswith(f"{b12}.2")
                               for r in next_hop_ifs(t, "R1", l3))},
        {"id": "reach", "desc": f"R3 can still reach {l1}",
         "test": lambda t: M.can_reach(t, M.by_name(t, "R3"), l1)},
    ]

    return {
        "id": lab_id,
        "title": "Generated — OSPF Cost and Path Selection",
        "difficulty": "Core skill",
        "blueprint": "ENARSI 3.1.c / CCNA 3.4 — OSPF cost",
        "minutes": 18,
        "brief": f"R1 reaches R3's loopback {l3} over two equal-cost paths, R1→R2→R3 and "
                 f"R1→R4→R3, so it load-balances. Engineering wants all traffic to prefer the "
                 f"upper path through R2.",
        "topology": {"devices": devs, "preconfig": preconfig},
        "tasks": [
            "Confirm R1 currently installs two equal-cost paths.",
            "Raise the cost of R1's interface towards R4 so it is no longer preferred.",
            "Confirm R1 keeps a single path and that it goes via R2.",
        ],
        "hint": "Cost is additive per interface: total = sum of the outgoing interface costs "
                "along the path. Changing `ip ospf cost` on R1's R4-facing interface makes that "
                "whole path more expensive. The default cost is reference-bandwidth/bandwidth, "
                "with a 100 Mbps reference so anything 100 Mbps or faster is cost 1.",
        "solution": ["! R1", "conf t", "interface g0/1",
                     " ip ospf cost 100", " exit", "end",
                     "show ip route ospf", "show ip ospf interface brief"],
        "checks": chk,
        "generated": True,
    }


# ------------------------------------------------------------------- BGP
# Every imported topic used to be handed an OSPF lab, whichever subject it was
# about. These templates give BGP chapters labs that exercise BGP itself, so a
# surprise draw in a BGP topic stays in scope.


def _bgp_line(rng, ebgp_on_left: bool):
    """Three routers where R1 is in its own AS and R2/R3 share one."""
    as_org, as_isp = rng.sample([100, 200, 300, 65000, 65001, 65100, 65200, 64500], 2)
    p2 = rng.choice([17, 24, 30, 44, 61, 88])
    lo = [rng.randint(2, 220) for _ in range(3)]
    r1_lo, r2_lo, r3_lo = (_loop(x) for x in lo)
    n12, n23 = f"10.{p2}.12", f"10.{p2}.23"
    devs = [
        _R("R1", 120, 90, {"Loopback0": {"ip": f"{r1_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{n12}.1/24"}}),
        _R("R2", 340, 90, {"Loopback0": {"ip": f"{r2_lo}/32"},
                           "GigabitEthernet0/0": {"ip": f"{n12}.2/24"},
                           "GigabitEthernet0/1": {"ip": f"{n23}.2/24"}}),
        _R("R3", 560, 90, {"Loopback0": {"ip": f"{r3_lo}/32"},
                           "GigabitEthernet0/1": {"ip": f"{n23}.3/24"}}),
    ]
    return devs, dict(as_org=as_org, as_isp=as_isp, n12=n12, n23=n23,
                      r1_lo=r1_lo, r2_lo=r2_lo, r3_lo=r3_lo)


def _bgp_dict(asn, neighbors, networks=None) -> dict:
    """A preconfigured BGP process in the exact shape the model expects."""
    return {"as": asn, "routerId": None, "neighbors": list(neighbors),
            "networks": list(networks or []), "nextHopSelf": False}


def _bgp_sessions(rng: random.Random, lab_id: str) -> dict:
    """Ch: bring up one eBGP session and one iBGP session."""
    devs, v = _bgp_line(rng, True)
    as_org, as_isp = v["as_org"], v["as_isp"]
    n12, n23 = v["n12"], v["n23"]
    r1_lo, r2_lo, r3_lo = v["r1_lo"], v["r2_lo"], v["r3_lo"]

    def sess(t, host, ip):
        d = M.by_name(t, host)
        for n in (d.get("bgp") or {}).get("neighbors") or []:
            if n["ip"] == ip:
                return M.bgp_session_up(t, d, n)
        return None

    chk = [
        {"id": "ebgp-up", "desc": f"R1 and R2 have an established eBGP session",
         "test": lambda t: sess(t, "R1", f"{n12}.2") is not None},
        {"id": "ibgp-up", "desc": f"R2 and R3 have an established iBGP session",
         "test": lambda t: sess(t, "R2", f"{n23}.3") is not None},
        {"id": "as-org", "desc": f"R2 and R3 both run AS {as_org}",
         "test": lambda t: all(int((M.by_name(t, h).get("bgp") or {}).get("as", -1)) == as_org
                               for h in ("R2", "R3"))},
        {"id": "as-isp", "desc": f"R1 runs AS {as_isp}",
         "test": lambda t: int((M.by_name(t, "R1").get("bgp") or {}).get("as", -1)) == as_isp},
        {"id": "r2-learns-r1", "desc": f"R2 learns {r1_lo}/32 over BGP",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R2"), r1_lo, 32, "bgp")},
    ]

    solution = [
        "! R1", "conf t", f"router bgp {as_isp}",
        f" neighbor {n12}.2 remote-as {as_org}",
        f" network {r1_lo} mask 255.255.255.255", " exit", "end",
        "show ip bgp summary",
        "! R2", "conf t", f"router bgp {as_org}",
        f" neighbor {n12}.1 remote-as {as_isp}",
        f" neighbor {n23}.3 remote-as {as_org}", " exit", "end",
        "show ip bgp summary",
        "! R3", "conf t", f"router bgp {as_org}",
        f" neighbor {n23}.2 remote-as {as_org}", " exit", "end",
        "show ip bgp summary",
    ]

    return {
        "id": lab_id,
        "title": f"Generated — eBGP and iBGP sessions (AS {as_isp} to AS {as_org})",
        "difficulty": "Warm-up",
        "blueprint": "ENARSI 3.2 — eBGP and iBGP neighbor relationships",
        "minutes": 15,
        "brief": f"R1 is in AS {as_isp}; R2 and R3 are both in AS {as_org}. The cable R1-R2 "
                 f"must carry an eBGP session and R2-R3 an iBGP session. Advertise R1's "
                 f"loopback and confirm R2 learns it over BGP.",
        "topology": {"devices": devs},
        "tasks": [
            f"Start BGP on R1 with AS {as_isp}, R2 and R3 with AS {as_org}.",
            f"Peer R1 with {n12}.2 (eBGP: different AS numbers).",
            f"Peer R2 with {n23}.3 and R3 with {n23}.2 (iBGP: same AS number).",
            f"Advertise {r1_lo}/32 with a network statement so R2 installs it.",
            "Check with show ip bgp summary — the state must read Established.",
        ],
        "hint": "A session comes up only when BOTH sides list each other with matching AS "
                "numbers. eBGP here is R1<->R2 because the AS numbers differ.",
        "solution": solution,
        "checks": chk,
        "generated": True,
    }


def _bgp_remote_as(rng: random.Random, lab_id: str) -> dict:
    """Troubleshooting: one side has the wrong remote-as, so the session hangs."""
    devs, v = _bgp_line(rng, True)
    as_org, as_isp = v["as_org"], v["as_isp"]
    n12, n23, r1_lo = v["n12"], v["n23"], v["r1_lo"]
    wrong_as = as_org + 100 if as_org < 65000 else as_org + 7

    def preconfig(devices):
        by = {d["hostname"]: d for d in devices}
        by["R1"]["bgp"] = _bgp_dict(as_isp, [{"ip": f"{n12}.2", "pref": 24, "remoteAs": as_org}],
                                    [{"net": r1_lo, "pref": 32}])
        # R2 peers with R1 but names the WRONG remote AS
        by["R2"]["bgp"] = _bgp_dict(as_org, [{"ip": f"{n12}.1", "pref": 24, "remoteAs": wrong_as},
                                             {"ip": f"{n23}.3", "pref": 24, "remoteAs": as_org}])
        by["R3"]["bgp"] = _bgp_dict(as_org, [{"ip": f"{n23}.2", "pref": 24, "remoteAs": as_org}])

    def sess(t, host, ip):
        d = M.by_name(t, host)
        for n in (d.get("bgp") or {}).get("neighbors") or []:
            if n["ip"] == ip:
                return M.bgp_session_up(t, d, n)
        return None

    chk = [
        {"id": "r2-remote-as", "desc": f"R2 names R1 with remote-as {as_isp}",
         "test": lambda t: any(n["ip"] == f"{n12}.1" and int(n["remoteAs"]) == as_isp
                               for n in ((M.by_name(t, "R2").get("bgp") or {})
                                         .get("neighbors") or []))},
        {"id": "ebgp-up", "desc": "The R1-R2 eBGP session is established",
         "test": lambda t: sess(t, "R1", f"{n12}.2") is not None},
        {"id": "r2-learns-r1", "desc": f"R2 learns {r1_lo}/32 over BGP",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R2"), r1_lo, 32, "bgp")},
    ]

    return {
        "id": lab_id,
        "title": f"Generated — Wrong remote-as breaks eBGP (AS {as_isp})",
        "difficulty": "Troubleshooting",
        "blueprint": "ENARSI 3.2 — BGP neighbor state and remote-as mismatch",
        "minutes": 12,
        "brief": f"R1 and R2 refuse to establish eBGP. R2's show ip bgp summary lists R1 but "
                 f"the session never leaves Active. Find the mismatch and fix it without "
                 f"changing R1's configuration.",
        "topology": {"devices": devs, "preconfig": preconfig},
        "tasks": [
            "Check show ip bgp summary on both routers.",
            "Compare the AS number each side expects.",
            f"Set R2's neighbour {n12}.1 to remote-as {as_isp}, matching R1's real AS.",
            f"Confirm R2 installs {r1_lo}/32 over BGP.",
        ],
        "hint": "remote-as must name the AS the REMOTE router actually runs — R1 runs "
                f"AS {as_isp}, so R2 must say remote-as {as_isp}.",
        "solution": ["! R2", "conf t", "router bgp " + str(as_org),
                     # re-entering the neighbour replaces it, which is IOS-like:
                     # a second `neighbor x remote-as y` overwrites the first
                     f" neighbor {n12}.1 remote-as {as_isp}", " exit", "end",
                     "show ip bgp summary", "show ip route bgp"],
        "checks": chk,
        "generated": True,
    }


def _bgp_advertise(rng: random.Random, lab_id: str) -> dict:
    """Ch: advertise loopbacks with network statements so the far side installs them."""
    devs, v = _bgp_line(rng, True)
    as_org, as_isp = v["as_org"], v["as_isp"]
    n12, n23 = v["n12"], v["n23"]
    r1_lo, r2_lo, r3_lo = v["r1_lo"], v["r2_lo"], v["r3_lo"]

    def preconfig(devices):
        by = {d["hostname"]: d for d in devices}
        by["R1"]["bgp"] = _bgp_dict(as_isp, [{"ip": f"{n12}.2", "pref": 24, "remoteAs": as_org}])
        by["R2"]["bgp"] = _bgp_dict(as_org, [{"ip": f"{n12}.1", "pref": 24, "remoteAs": as_isp},
                                             {"ip": f"{n23}.3", "pref": 24, "remoteAs": as_org}])
        by["R3"]["bgp"] = _bgp_dict(as_org, [{"ip": f"{n23}.2", "pref": 24, "remoteAs": as_org}])

    chk = [
        {"id": "r1-session", "desc": "The R1-R2 eBGP session is up",
         "test": lambda t: bool(M.by_name(t, "R1").get("bgp")) and any(
             M.bgp_session_up(t, M.by_name(t, "R1"), n)
             for n in M.by_name(t, "R1")["bgp"]["neighbors"])},
        {"id": "r1-advertises", "desc": f"R1 advertises {r1_lo}/32 with a network statement",
         "test": lambda t: any(n["net"] == r1_lo for n in
                               (M.by_name(t, "R1").get("bgp") or {}).get("networks") or [])},
        {"id": "r3-learns", "desc": f"R3 learns {r1_lo}/32 over BGP",
         "test": lambda t: M.route_via_protocol(t, M.by_name(t, "R3"), r1_lo, 32, "bgp")},
        {"id": "r2-pass-through", "desc": f"R2 passes the prefix to its iBGP peer R3",
         "test": lambda t: any(r["net"] == r1_lo for r in M.bgp_routes(t, M.by_name(t, "R2")))},
    ]

    return {
        "id": lab_id,
        "title": f"Generated — Advertise prefixes with BGP network statements",
        "difficulty": "Intermediate",
        "blueprint": "ENARSI 3.2 — BGP network statement and prefix advertisement",
        "minutes": 18,
        "brief": f"All three sessions are already established, but no prefixes are being "
                 f"advertised — every neighbour table is empty. Advertise {r1_lo}/32 on R1 "
                 f"and confirm it reaches R3 two hops away.",
        "topology": {"devices": devs, "preconfig": preconfig},
        "tasks": [
            "Verify all sessions are Established with show ip bgp summary.",
            f"Advertise {r1_lo}/32 on R1 using a network statement.",
            "Watch the prefix arrive on R2 over eBGP.",
            f"On R2 set next-hop-self for its iBGP neighbour {n23}.3 so R3 can reach the "
            "prefix, then confirm R3 installs it.",
        ],
        "hint": "BGP only advertises a prefix that exists as an exact match in the routing "
                "table — a /32 loopback needs `network x.x.x.x mask 255.255.255.255`. "
                "By default iBGP also leaves NEXT_HOP untouched, so R3 cannot resolve "
                "R1's 10.x address: fix that with `neighbor x next-hop-self` on R2.",
        "solution": ["! R1", "conf t", f"router bgp {as_isp}",
                     f" network {r1_lo} mask 255.255.255.255", " exit", "end",
                     "show ip bgp",
                     "! R2", "conf t", f"router bgp {as_org}",
                     f" neighbor {n23}.3 next-hop-self", " exit", "end",
                     "show ip bgp", "show ip route bgp",
                     "! R3", "show ip route bgp"],
        "checks": chk,
        "generated": True,
    }


TEMPLATES = {
    "gen-static-routes": _static_routes,
    "gen-bgp-sessions": _bgp_sessions,
    "gen-bgp-remote-as": _bgp_remote_as,
    "gen-bgp-advertise": _bgp_advertise,
    "gen-ospf-single-area": _single_area,
    "gen-ospf-mtu": _mtu_fault,
    "gen-ospf-multiarea": _multiarea,
    "gen-ospf-nettype": _network_types,
    "gen-ospf-passive": _passive_interface,
    "gen-ospf-default-inject": _default_route,
    "gen-ospf-router-id": _router_id,
    "gen-ospf-cost": _cost_routing,
}


def generate(template_id: str = "gen-ospf-single-area",
             seed: int | None = None) -> dict:
    """Build a fresh random lab from a template."""
    if template_id not in TEMPLATES:
        raise KeyError(f"unknown lab template {template_id!r}")
    rng = random.Random(seed)
    lab = TEMPLATES[template_id](rng, template_id)
    lab["seed"] = seed
    lab["label"] = f"seed {seed}" if seed is not None else "random"
    return lab


# Each chapter owns a set of lab templates. A chapter offers a *choice* of lab
# (build / troubleshoot / multi-area) rather than a single fixed one.
# Each chapter owns a set of lab templates, filtered to what that chapter
# actually teaches. Every chapter offers several so a student can re-draw a
# different lab, the same way each chapter has its own question bank.
CHAPTER_LABS: dict[str, list[str]] = {
    "ch19": ["gen-ospf-single-area", "gen-ospf-multiarea",
             "gen-ospf-cost", "gen-ospf-default-inject"],
    "ch20": ["gen-ospf-single-area", "gen-ospf-multiarea", "gen-ospf-mtu",
             "gen-ospf-passive", "gen-ospf-router-id", "gen-ospf-default-inject"],
    "ch21": ["gen-ospf-nettype", "gen-ospf-mtu",
             "gen-ospf-passive", "gen-ospf-single-area"],
}

# Chapters whose protocol we worked out at import time, so the answer survives a
# restart without re-parsing the document.
CHAPTER_PROTOCOL: dict[str, str] = {}

# One-line descriptions shown under the lab name in the menu.
LAB_LABELS: dict[str, str] = {
    "gen-ospf-single-area": "Build single-area OSPF",
    "gen-ospf-mtu": "Troubleshoot a broken adjacency",
    "gen-ospf-multiarea": "Multi-area with an ABR",
    "gen-ospf-nettype": "Fix a network-type mismatch",
    "gen-ospf-passive": "Passive interfaces on loopbacks",
    "gen-ospf-default-inject": "Inject a default route",
    "gen-ospf-router-id": "Duplicate router-id",
    "gen-ospf-cost": "Steer traffic with OSPF cost",
    "gen-bgp-sessions": "Build eBGP and iBGP sessions",
    "gen-bgp-remote-as": "Fix a wrong remote-as",
    "gen-bgp-advertise": "Advertise prefixes with network",
    "gen-static-routes": "Reach a remote loopback with static routes",
}


# ------------------------------------------------------------------ protocols
# Which routing protocol a lab template drills. A chapter may only hand out
# labs whose protocol it actually teaches: drawing an OSPF adjacency exercise
# while the student is on a BGP chapter is the bug this table prevents.
TEMPLATE_PROTOCOL: dict[str, str] = {
    "gen-ospf-single-area": "ospf",
    "gen-ospf-mtu": "ospf",
    "gen-ospf-multiarea": "ospf",
    "gen-ospf-nettype": "ospf",
    "gen-ospf-passive": "ospf",
    "gen-ospf-default-inject": "ospf",
    "gen-ospf-router-id": "ospf",
    "gen-ospf-cost": "ospf",
    "gen-bgp-sessions": "bgp",
    "gen-bgp-remote-as": "bgp",
    "gen-bgp-advertise": "bgp",
    "gen-static-routes": "static",
}

# Heading/prose evidence for each protocol. These are *topic* words — things a
# chapter is about — not generic networking vocabulary, or every chapter would
# light up for every protocol.
PROTOCOL_WORDS: dict[str, list[str]] = {
    "bgp": [
        r"\bbgp\b", r"\bibgp\b", r"\bebgp\b", r"\bexternal bgp\b", r"\binternal bgp\b",
        r"autonomous system", r"\bas\s?number\b", r"\basn\b", r"\bas_path\b|\bas path\b",
        r"\bpeering\b", r"\bpeer group\b", r"\broute reflector\b", r"\bconfederation\b",
        r"\bnext[- ]hop[- ]self\b", r"\bprefix list\b", r"\bcommunities\b",
        r"\bmultihomed\b|\bmulti-homed\b", r"\brouter bgp\b",
    ],
    "static": [
        r"\bstatic route", r"\bip route\b", r"\bdefault route\b", r"\bfloating static\b",
        r"\badministrative distance\b", r"\bnext[- ]hop\b",
    ],
    "ospf": [
        r"\bospf\b", r"\bospfv2\b", r"\bospfv3\b", r"\blsa\b", r"\blsdb\b",
        r"\bspf\b", r"\barea 0\b", r"\barea\b", r"\bhello\b", r"\bdead interval\b",
        r"\bdr\b|\bbdr\b", r"\babr\b", r"\basbr\b", r"\brouter-id\b",
        r"\bpassive interface\b", r"\bnetwork type\b", r"\bpoint-to-point\b",
    ],
}

# Protocol families the generator can build today. A chapter teaching a protocol
# with no templates ships no generated labs rather than the wrong ones.
def detect_protocol(chapter: dict) -> str | None:
    """Work out which routing protocol a chapter is about, from headings + prose.

    Diagrams are ignored: an ASCII picture that happens to contain "area" or
    "AS 65000" is not evidence that the chapter teaches that protocol.
    """
    import re
    from .pdfimport import DIAGRAMISH, _walk

    nodes = [n for n in _walk(chapter.get("summary") or [])
             if not DIAGRAMISH.match(n.get("body") or "")]
    # Headings are stronger evidence than prose, so weight them accordingly.
    # The chapter *title* is deliberately not counted: someone who retitles a
    # chapter "BGP, revised" and then rewrites the body about OSPF still wants
    # OSPF labs, and the body is the better evidence of what the chapter now
    # teaches. The title is only consulted when the body says nothing at all.
    heading_text = " ".join(n.get("heading") or "" for n in nodes)
    prose_text = " ".join(n.get("body") or "" for n in nodes)

    def score(text_h, text_b):
        out = {}
        for proto, words in PROTOCOL_WORDS.items():
            out[proto] = (sum(len(re.findall(w, text_h, re.I)) * 3 for w in words)
                          + sum(len(re.findall(w, text_b, re.I)) for w in words))
        return out

    scores = score(heading_text, prose_text)
    if not scores or max(scores.values()) == 0:
        # nothing in the body: the title is the only clue left
        scores = score("", chapter.get("title") or "")
    if not scores:
        return None
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else None


def templates_for_protocol(proto: str | None) -> list[str]:
    """Every template that drills `proto`, in menu order."""
    if proto is None:
        return []
    return [t for t, p in TEMPLATE_PROTOCOL.items() if p == proto]


def chapter_protocol(chapter_id: str) -> str | None:
    """Which routing protocol this chapter is about, if we can tell.

    Explicit registrations win; otherwise the importer's stored verdict, and
    finally the chapter's own title/prose.
    """
    if chapter_id in CHAPTER_PROTOCOL:
        return CHAPTER_PROTOCOL[chapter_id]
    declared = CHAPTER_LABS.get(chapter_id) or []
    protos = {TEMPLATE_PROTOCOL[t] for t in declared if t in TEMPLATE_PROTOCOL}
    if len(protos) == 1:
        return protos.pop()
    from . import chapters as _chapters
    ch = _chapters.by_id(chapter_id)
    return detect_protocol(ch) if ch else None


def lab_pool(chapter_id: str) -> list[str]:
    """The exact set of templates a chapter may draw from.

    Explicit pools are kept as curation (a chapter that only wants four of the
    eight OSPF drills); chapters with no explicit pool inherit every template
    of their own protocol. A chapter teaching a protocol we cannot generate
    labs for gets an empty pool — never a lab from a different protocol.
    """
    explicit = CHAPTER_LABS.get(chapter_id)
    if explicit:
        return list(explicit)
    return templates_for_protocol(chapter_protocol(chapter_id))


def labs_for_chapter(chapter_id: str) -> list[dict]:
    """The lab menu a chapter should display."""
    return [{"id": t, "label": LAB_LABELS.get(t, t)}
            for t in lab_pool(chapter_id)]


def generate_for_chapter(chapter_id: str, seed: int | None = None,
                         template: str | None = None,
                         avoid: str | None = None) -> dict:
    """Build a lab for a chapter.

    `template` names a specific lab (what the menu buttons do). With no template
    the draw is random from the chapter's own pool and will avoid repeating
    `avoid` — the lab the student just finished — so "another one" really is
    a different lab, the same way re-drawing a quiz gives fresh questions.
    """
    pool = lab_pool(chapter_id)
    if not pool:
        raise KeyError(f"chapter {chapter_id} offers no generated labs")
    if template is not None:
        if template not in pool:
            raise KeyError(f"{template!r} is not offered by chapter {chapter_id}")
        return generate(template, seed)
    import random as _r
    choices = [t for t in pool if t != avoid] or list(pool)
    return generate(_r.choice(choices), seed)
