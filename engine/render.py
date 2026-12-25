"""IOS-style 'show' output rendering, all derived from live device state."""
from __future__ import annotations

from .net import (
    in_subnet, int_to_ip, ip_to_int, mask_to_prefix, net_addr, net_of,
    prefix_to_mask,
)
from . import model as M


def _pad(text, width):
    text = str(text)
    return (text + " " * width)[:width]


def _lpad(text, width):
    text = str(text)
    return (" " * width + text)[-width:]


# ------------------------------------------------------------------- version
def show_version(dev):
    is_sw = dev.get("role") == "switch"
    kind = "Virtual Ethernet Switch" if is_sw else "Virtual Router"
    model = "C9300-24T (X86) processor with 1633452K/6147K bytes of memory." if is_sw \
        else "ISR4331/K9 (1RU) processor with 1796239K/6147K bytes of memory."
    return [
        "Cisco IOS XE Software, Version 17.09.04a",
        f"Cisco IOS Software [Cupertino], {kind} Software (X86_64_LINUX_IOSD-UNIVERSALK9-M), "
        "Version 17.9.4a, RELEASE SOFTWARE (fc2)",
        "Copyright (c) 1986-2023 by Cisco Systems, Inc.",
        "CCNP-NetSim virtual instance",
        "",
        f"{dev['hostname']} uptime is 4 days, 2 hours, 17 minutes",
        "System returned to ROM by reload",
        'System image file is "bootflash:cat9k_iosxe.17.09.04a.SPA.bin"',
        "",
        f"cisco {model}",
        "Processor board ID CCNPNSIM0001",
        "4 Gigabit Ethernet interfaces",
        "32768K bytes of non-volatile configuration memory.",
        "8388608K bytes of physical memory.",
        "Configuration register is 0x2102",
    ]


def _ifarea(dev, name):
    """Area of this interface (its own `ip ospf N area A` or matching network
    statement), falling back to the process default."""
    a = M.iface_area(dev, name)
    return a if a is not None else dev["ospf"].get("area", 0)


# --------------------------------------------------------------- ip int brief
def show_ip_int_brief(dev):
    rows = ["Interface              IP-Address      OK? Method Status                Protocol"]
    for name, c in dev["intf"].items():
        if name.startswith(("Lo", "vlan", "Vlan")) and not c.get("ip"):
            continue
        if name.startswith("e") and c.get("kind") == "mgmt" and not c.get("ip"):
            continue
        ip = c.get("ip") or "unassigned"
        method = "manual" if c.get("ip") else "unset"
        status = "up" if c.get("adminUp") else "administratively down"
        proto = "up" if c.get("adminUp") else "down"
        rows.append(_pad(name, 23) + _pad(ip, 16) + "YES "
                    + _pad(method, 22) + _pad(status, 22) + proto)
    return rows


# ----------------------------------------------------------------- interfaces
def show_interface(dev, name):
    if not name:
        return [ln for n in dev["intf"] for ln in _iface_block(dev, n)]
    resolved = M.norm_if(dev, name)
    if resolved not in dev["intf"]:
        return ["% Invalid input detected at '^' marker."]
    return _iface_block(dev, resolved)


def _iface_block(dev, name):
    c = dev["intf"][name]
    up = c.get("adminUp")
    speed = "1000" if name.startswith("Gig") else "100" if name.startswith("Fa") else "1544"
    mtu = c.get("mtu") or 1500
    bw = "1000000" if name.startswith("Gig") else "1544" if name.startswith("Serial") else "100000"
    return [
        f"{name} is {'up' if up else 'administratively down'}, "
        f"line protocol is {'up' if (up and c.get('ip')) else 'down'}",
        f"  Hardware is {'Loopback' if name.startswith('Lo') else 'WIC-2T serial' if name.startswith('Serial') else 'iGbE'}",
        f"  Description: {c.get('desc') or ''}",
        f"  Internet address is {c['ip']}/{c['pref']}" if c.get("ip") else "  Internet address is unassigned",
        f"  MTU {mtu} bytes, BW {bw} Kbit/sec, DLY 10 usec,",
        "     reliability 255/255, txload 1/255, rxload 1/255",
        f"  Encapsulation {'HDLC' if name.startswith('Serial') else 'ARPA'}, loopback not set",
        "  Keepalive set (10 sec)",
        f"  Full-duplex, {speed}{'Kbit' if name.startswith('Serial') else 'Mb/s'}, media type is RJ45",
        "  output flow-control is unsupported, input flow-control is unsupported",
        "  ARP type: ARPA, ARP Timeout 04:00:00",
        "  Last input 00:00:00, output 00:00:00, output hang never",
        '  Last clearing of "show interface" counters never',
        "  Input queue: 0/75/0/0 (size/max/drops/flushes); Total output drops: 0",
        "  Queueing strategy: fifo",
        "  Output queue: 0/40 (size/max)",
        "  5 minute input rate 0 bits/sec, 0 packets/sec",
        "  5 minute output rate 0 bits/sec, 0 packets/sec",
        "     0 packets input, 0 bytes, 0 no buffer",
        "     0 input errors, 0 CRC, 0 frame, 0 overrun, 0 ignored",
        "     0 output errors, 0 collisions, 0 interface resets",
        "     0 unknown protocol drops",
    ]


# ---------------------------------------------------------------------- OSPF
REASONS = {
    "AREA": "area mismatch",
    "MTU": "MTU mismatch (use ip ospf mtu-ignore)",
    "RID": "router-id conflict",
    "PASSIVE": "passive interface suppresses hellos",
    "NO_OSPF": "neighbor not running OSPF",
    "DUP_IP": "duplicate IP address",
    "HELLO": "hello/dead interval mismatch",
}


def show_ospf_neighbors(topo, dev):
    if not dev.get("ospf"):
        return ["% OSPF is not enabled"]
    nbrs = M.ospf_neighbors(topo, dev)
    out = ["Neighbor ID     Pri   State           Dead Time   Address         Interface"]
    for n in nbrs:
        if n["state"] == "FULL":
            state = "FULL/" + n["role"].rjust(7) if n["role"] != "-" else "FULL/  -"
        else:
            state = "DOWN/   -"
        out.append(_pad(n["nbrRid"], 16) + str(n.get("prio", 1)).ljust(4)
                   + _pad(state, 16)
                   + _pad(n["dead"], 12) + _pad(n["nbrIp"], 16) + n["iface"])
    if not nbrs:
        out.append("")
    bad = next((n for n in nbrs if n["state"] != "FULL"), None)
    if bad:
        why = REASONS.get(bad["reason"], "adjacency failed")
        out += ["", f"%OSPF-5-ADJCHG: Neighbor {bad['nbrRid']} on {bad['iface']} "
                     f"stuck DOWN ({why})"]
    return out


def show_ospf_int_brief(topo, dev):
    if not dev.get("ospf"):
        return ["% OSPF is not enabled"]
    out = ["Interface              PID   Area            IP Address/Mask    Cost  State Nbrs F/C"]
    nbrs = M.ospf_neighbors(topo, dev)
    for name, c in dev["intf"].items():
        if not c.get("ip"):
            continue
        matched = any(in_subnet(c["ip"], r["net"], r["pref"]) for r in dev["ospf"]["routers"])
        enabled = matched or name in dev["ospf"]["enabled"] or c.get("ospfIf")
        if not enabled and not name.startswith("Lo"):
            continue
        passive = name.startswith("Lo") or name in dev["ospf"].get("passive", []) or c.get("ospfPassive")
        full = sum(1 for n in nbrs if n["iface"] == name and n["state"] == "FULL")
        out.append(_pad(name, 23) + _pad(dev["ospf"]["pid"], 6)
                   + _pad(_ifarea(dev, name), 16)
                   + _pad(f"{c['ip']}/{c['pref']}", 19)
                   + _pad(c.get("ospfCost") or 1, 6)
                   + ("PASSIVE " if passive else "DR      ")
                   + f"  {full}/{full}")
    return out


def show_ospf_interface(topo, dev, only=None):
    if not dev.get("ospf"):
        return ["% OSPF is not enabled"]
    nbrs = M.ospf_neighbors(topo, dev)
    out = []
    for name, c in dev["intf"].items():
        if only and name != only:
            continue
        if not c.get("ip") or (name.startswith("e") and c.get("kind") == "mgmt"):
            continue
        matched = any(in_subnet(c["ip"], r["net"], r["pref"]) for r in dev["ospf"]["routers"])
        if not matched and name not in dev["ospf"]["enabled"] and not name.startswith("Lo"):
            continue
        here = [n for n in nbrs if n["iface"] == name]
        passive = name.startswith("Lo") or name in dev["ospf"].get("passive", []) or c.get("ospfPassive")
        out += [
            f"{name} is {'up' if c.get('adminUp') else 'administratively down'}, "
            f"line protocol is {'up' if c.get('adminUp') else 'down'}",
            f"  Internet Address {c['ip']}/{c['pref']}"
            + (f", Area {_ifarea(dev, name)}, Attached via Interface Enable" if c.get("ospfIf")
               else f", Area {_ifarea(dev, name)}, Attached via Network Statement"),
            f"  Process ID {dev['ospf']['pid']}, Router ID {M.rid_of(dev) or '0.0.0.0'}, "
            f"Network Type {'POINT_TO_POINT' if c.get('ospfNet') == 'point-to-point' else 'BROADCAST'}",
            f"  Cost: {c.get('ospfCost') or 1}, Transmit Delay is 1 sec, "
            f"State {'LOOPBACK' if passive else (here[0]['role'].strip() if here else 'DR')}, "
            f"Priority {c.get('ospfPrio') if c.get('ospfPrio') is not None else (0 if passive else 1)}",
            f"  Timer intervals configured, Hello {c.get('ospfHello') or 10}, "
            f"Dead {(c.get('ospfHello') or 10) * 4}, Wait 40, Retransmit 5",
            "  Hello due in 00:00:03",
            "  Index 1/1, flood queue length 0",
            "  Next 0x0(0)/0x0(0)",
            "  Last flood scan length is 1, maximum is 1",
            "  Last flood scan time is 0 msec, maximum is 0 msec",
            f"  Neighbor Count is {len(here)}, Adjacent neighbor count is "
            f"{sum(1 for n in here if n['state'] == 'FULL')}",
            "  Suppress hello for 0 neighbor(s)",
            "",
        ]
    return out


def show_ospf_db(dev):
    if not dev.get("ospf"):
        return ["% OSPF is not enabled"]
    area = dev["ospf"].get("area", 0)
    rid = M.rid_of(dev) or "0.0.0.0"
    out = [f"            OSPF Router with ID ({rid}) (Process ID {dev['ospf']['pid']})", ""]
    if dev["ospf"]["routers"]:
        out += [f"                Router Link States (Area {area})", "",
                "Link ID         ADV Router      Age         Seq#       Checksum Link count"]
        for _ in dev["ospf"]["routers"]:
            out.append(_pad(rid, 16) + _pad(rid, 16) + _pad("34", 12)
                       + _pad("0x80000005", 11) + "0xA3F1" + "    1")
        out += ["", f"                Net Link States (Area {area})", "",
                "Link ID         ADV Router      Age         Seq#       Checksum"]
        for r in dev["ospf"]["routers"]:
            out.append(_pad(r["net"], 16) + _pad(rid, 16) + _pad("34", 12)
                       + _pad("0x80000003", 11) + "0x77C2")
        out.append("")
    return out


def show_ospf_process(dev):
    if not dev.get("ospf"):
        return ["% OSPF is not enabled"]
    o = dev["ospf"]
    return [
        f" Routing Process \"ospf {o['pid']}\" with ID {M.rid_of(dev) or '0.0.0.0'}",
        " Start time: 00:00:12.188, Time elapsed: 4d02h",
        " Supports only single TOS(TOS0) routes",
        " Supports opaque LSA",
        " Supports Link-local Signaling (LLS)",
        " Supports area transit capability",
        " Router is not originating router-LSAs with maximum metric",
        " Initial SPF schedule delay 5000 msecs",
        " Minimum hold time between two consecutive SPFs 10000 msecs",
        " Maximum wait time between two consecutive SPFs 10000 msecs",
        " Incremental-SPF disabled",
        " Minimum LSA interval 5 secs",
        " Number of external LSA 0. Checksum Sum 0x000000",
        " Number of areas in this router is 1. 1 normal 0 stub 0 nssa",
        f" Area {o.get('area', 0)}",
        f"     Number of interfaces in this area is "
        f"{sum(1 for c in dev['intf'].values() if c.get('ip'))}",
        "     Area has no authentication",
        "     It is a normal area",
        "     SPF algorithm last executed 00:12:31.124 ago",
        "     SPF algorithm executed 8 times",
        "     Reference bandwidth unit is 100 mbps",
        "     Number of LSA 3. Checksum Sum 0x00E635",
        "     Number of DCbitless LSA 0",
        "     Number of indication LSA 0",
        "     Number of DoNotAge LSA 0",
        "     Flood list length 0",
    ]


# --------------------------------------------------------------- show ip route
def show_ip_route(topo, dev, filter_ip=None):
    routes = M.routing_table(topo, dev)
    out = [
        "Codes: L - local, C - connected, S - static, R - RIP, M - mobile, B - BGP",
        "       D - EIGRP, EX - EIGRP external, O - OSPF, IA - OSPF inter area",
        "       N1 - OSPF NSSA external type 1, N2 - OSPF NSSA external type 2",
        "       E1 - OSPF external type 1, E2 - OSPF external type 2",
        "       i - IS-IS, su - IS-IS summary, L1 - IS-IS level-1, L2 - IS-IS level-2",
        "       ia - IS-IS inter area, * - candidate default, U - per-user static route",
        "",
    ]
    default = next((r for r in routes if r["pref"] == 0), None)
    out += [f"Gateway of last resort is {default['viaNh'] if default else 'not set'}", ""]

    if filter_ip:
        best = M.lookup_route(topo, dev, filter_ip)
        if not best:
            return ["% Subnet not in table"]
        if best["source"] == "connected":
            via = f"directly connected, {best['iface']}"
        elif best.get("viaNh"):
            via = f"[{best['ad']}/{best['metric']}] via {best['viaNh']}"
            if best.get("iface"):
                via += f", {best['iface']}"
        else:
            via = ""
        out += [f"Routing entry for {best['net']}/{best['pref']}",
                f"  Known via \"{best['source']}\", distance {best['ad']}, "
                f"metric {best['metric']}, type intra area",
                "  Routing Descriptor Blocks:",
                f"  * {via}"]
        return out

    ordered = sorted(routes, key=lambda r: (ip_to_int(r["net"]), -r["pref"]))
    for r in ordered:
        if r["source"] == "connected":
            via = f"is directly connected, {r['iface']}"
        elif r.get("viaNh"):
            via = f"[{r['ad']}/{r['metric']}] via {r['viaNh']}"
            if r.get("iface"):
                via += f", {r['iface']}"
        else:
            via = ""
        code = r["code"]
        out.append(_pad(code, 6) + f"{r['net']}/{r['pref']} {via}")
    if not ordered:
        out.append("      (empty table)")
    return out


def show_ip_route_filtered(topo, dev, proto):
    codes = {"ospf": ("O ",), "eigrp": ("D ",), "bgp": ("B ",),
             "static": ("S ", "S*"), "connected": ("C ",)}
    table = M.routing_table(topo, dev)
    rows = []
    for r in sorted(table, key=lambda r: (ip_to_int(r["net"]), -r["pref"])):
        if r["source"] != proto:
            continue
        if r["source"] == "connected":
            via = f"is directly connected, {r['iface']}"
        elif r.get("viaNh"):
            via = f"[{r['ad']}/{r['metric']}] via {r['viaNh']}"
            if r.get("iface"):
                via += f", {r['iface']}"
        else:
            via = ""
        rows.append(_pad(r["code"], 6) + f"{r['net']}/{r['pref']} {via}")
    label = codes[proto][0].strip()
    out = [f"Codes: {label} - {proto}", "",
           "Gateway of last resort is not set", ""]
    return out + (rows or [""])


def show_ip_protocols(topo, dev):
    out = ["*** IP Routing is NSF aware ***", "",
           'Routing Protocol is "application"', "  Routing for Networks:", "",
           'Routing Protocol is "connected"']
    if dev.get("ospf"):
        o = dev["ospf"]
        nets = "\n    ".join(f"{r['net']} {r.get('wild', prefix_to_mask(r['pref']))} {r['area']}"
                             for r in o["routers"])
        passive = "\n    ".join(o.get("passive", [])) or "none"
        out += ["", f'Routing Protocol is "ospf {o["pid"]}"',
                "  Outgoing update filter list for all interfaces is not set",
                f"  Router ID {M.rid_of(dev) or '0.0.0.0'}",
                "  Number of areas in this router is 1. 1 normal 0 stub 0 nssa",
                "  Maximum path: 4",
                "  Routing for Networks:",
                f"    {nets}",
                "  Passive Interface(s):",
                f"    {passive}",
                "  Routing Information Sources:",
                "    Gateway         Distance      Last Update",
                "    0.0.0.0              110      00:03:14",
                "  Distance: (default is 110)"]
    return out


# --------------------------------------------------------------------- EIGRP
def show_eigrp_neighbors(topo, dev):
    if not dev.get("eigrp"):
        return [" % EIGRP is not enabled"]
    asn = dev["eigrp"]["as"]
    nbrs = M.eigrp_neighbors(topo, dev)
    out = [f"EIGRP-IPv4 Neighbors for AS({asn})",
           "H   Address                 Interface              Hold Uptime   SRTT   RTO  Q  Seq",
           "                                                   (sec)         (ms)       Cnt Num"]
    for i, n in enumerate(nbrs):
        out.append(f"{i + 1}   " + _pad(n["nbrIp"], 24) + _pad(n["iface"], 23)
                   + n["hold"] + " " + n["uptime"] + _lpad(n["srtt"], 7)
                   + _lpad(n["rto"], 6) + f"  {n['q']}  {n['seq']}")
    if not nbrs:
        out.append("")
    return out


def show_eigrp_topology(topo, dev):
    if not dev.get("eigrp"):
        return ["% EIGRP is not enabled"]
    out = [f"EIGRP-IPv4 Topology Table for AS({dev['eigrp']['as']})/ID({M.rid_of(dev) or '0.0.0.0'})",
           "Codes: P - Passive, A - Active, U - Update, Q - Query, R - Reply,",
           "       r - Reply status, s - sia status", ""]
    seen = set()
    for r in M.routing_table(topo, dev):
        if r["source"] == "connected":
            out += [f"P {r['net']}/{r['pref']}, 1 successors, FD is 0",
                    f"        via Connected, {r['iface']}"]
        elif r["source"] == "eigrp" and f"{r['net']}/{r['pref']}" not in seen:
            seen.add(f"{r['net']}/{r['pref']}")
            out += [f"P {r['net']}/{r['pref']}, 1 successors, FD is {r['metric']}",
                    f"        via {r['viaNh']} ({r['metric']}/0), {r['iface']}"]
    return out


# ----------------------------------------------------------------------- BGP
def show_bgp_summary(topo, dev):
    if not dev.get("bgp"):
        return ["% BGP not active"]
    b = dev["bgp"]
    out = [f"BGP router identifier {b.get('routerId') or M.rid_of(dev) or '0.0.0.0'}, "
           f"local AS number {b['as']}",
           "BGP table version is 3, main routing table version 3", "",
           "Neighbor        V           AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd"]
    for n in b["neighbors"]:
        up = M.bgp_session_up(topo, dev, n) is not None
        out.append(_pad(n["ip"], 16) + "4 " + _lpad(n["remoteAs"], 12)
                   + "      12      12        3    0    0 "
                   + ("00:04:22" if up else "never   ") + " " + ("1" if up else "Idle"))
    out += ["", f"Total number of neighbors {len(b['neighbors'])}"]
    return out


# --------------------------------------------------------------------- VLANs
def show_vlan(dev):
    out = ["VLAN Name                             Status    Ports"]
    vlans = [{"id": 1, "name": "default", "active": True}] + list(dev.get("vlans") or [])
    seen = set()
    for v in vlans:
        if v["id"] in seen:
            continue
        seen.add(v["id"])
        ports = ", ".join(n for n, vp in dev["vlanPorts"].items()
                          if vp.get("mode") == "access" and vp.get("vlan") == v["id"])
        name = v.get("name") or f"VLAN{str(v['id']).zfill(4)}            "
        out.append(_pad(v["id"], 4) + " " + _pad(name, 32) + " "
                   + _pad("active" if v.get("active", True) else "act/unsup", 9) + " " + ports)
    out += ["", "VLAN Type  SAID       MTU   Parent RingNo BridgeNo Stp  BrdgMode Trans1 Trans2",
            " ---- ----- ---------- ----- ------ ------ -------- ---- -------- ------ ------",
            " 1    enet  100001     1500  -      -      -        -    -        0      0"]
    return out


def show_switchport(dev, name):
    names = [M.norm_if(dev, name)] if name else \
        [n for n in dev["intf"] if n.startswith(("Gig", "Fa", "Eth"))]
    out = []
    for n in names:
        vp = dev["vlanPorts"].get(n) or {"mode": "access", "vlan": 1}
        out += [f"Name: {n}",
                f"Switchport: {'Disabled' if vp.get('mode') == 'routed' else 'Enabled'}",
                f"Administrative Mode: {'trunk' if vp.get('mode') == 'trunk' else 'static access'}",
                f"Operational Mode: {'trunk' if vp.get('mode') == 'trunk' else 'static access'}",
                "Administrative Trunking Encapsulation: dot1q",
                "Operational Trunking Encapsulation: dot1q",
                "Negotiation of Trunking: On",
                f"Access Mode VLAN: {vp.get('vlan', 1)} ((default))",
                f"Trunking Native Mode VLAN: {vp.get('native', 1)} (default)", ""]
    return out or ["% No switchports"]


# ---------------------------------------------------------------------- ACLs
def _rule_text(rule):
    if isinstance(rule.get("src"), dict):
        def addr(a):
            if a["ip"] == "any":
                return "any"
            if a["wild"] == "0.0.0.0":
                return f"host {a['ip']}"
            return f"{a['ip']} {a['wild']}"
        text = f"{rule['action']} {rule['proto']} {addr(rule['src'])}"
        if rule.get("srcPort"):
            text += f" eq {rule['srcPort']}"
        text += f" {addr(rule['dst'])}"
        if rule.get("dstPort"):
            text += f" eq {rule['dstPort']}"
        return text
    if rule.get("src") == "any":
        return f"{rule['action']} any"
    if rule.get("wild") == "0.0.0.0":
        return f"{rule['action']} host {rule['src']}"
    return f"{rule['action']} {rule['src']} {rule.get('wild', '')}".rstrip()


def show_access_lists(dev):
    out = []
    for a in dev.get("aclStandard") or []:
        out.append(f"Standard IP access list {a['name']}")
        out += [f"    {i + 1} {_rule_text(r)}" for i, r in enumerate(a["rules"])]
    for a in dev.get("aclExtended") or []:
        out.append(f"Extended IP access list {a['name']}")
        out += [f"    {i + 1} {_rule_text(r)}" for i, r in enumerate(a["rules"])]
    return out or [""]


# ----------------------------------------------------------------------- misc
def show_arp(topo, dev):
    out = ["Protocol  Address          Age (min)  Hardware Addr   Type   Interface"]
    for mine in M.up_ifs(dev):
        for other in topo["devices"]:
            if other is dev:
                continue
            for theirs in M.up_ifs(other):
                if in_subnet(theirs["ip"], mine["ip"], mine["pref"]):
                    out.append("Internet  " + _pad(theirs["ip"], 16)
                               + "      2      aabb.cc00.0a01  ARPA   " + mine["name"])
    return out


def show_dhcp_binding(dev):
    if not dev.get("dhcp"):
        return [""]
    out = ["IP address      Client-ID/              Lease expiration        Type",
           "                Hardware address"]
    for p in dev["dhcp"]["pools"]:
        if p.get("net"):
            out.append(f"---- pool {p['name']} {p['net']}  (dynamic)")
    return out


def show_dhcp_pool(dev):
    if not dev.get("dhcp") or not dev["dhcp"]["pools"]:
        return [""]
    out = [f"Total number of pools: {len(dev['dhcp']['pools'])}"]
    for e in dev["dhcp"].get("excluded") or []:
        out.append("ip dhcp excluded-address "
                   + (e["low"] if e["low"] == e["high"] else f"{e['low']} {e['high']}"))
    for p in dev["dhcp"]["pools"]:
        out += [f"Pool {p['name']} :",
                f"  Network : {p['net']} {prefix_to_mask(p['pref'])}" if p.get("net")
                else "  Network : <no network>"]
        if p.get("router"):
            out.append(f"  Default router : {p['router']}")
        if p.get("dns"):
            out.append(f"  DNS server : {p['dns']}")
        out.append(f"  Lease : {p.get('leaseRaw') or '1 day'}")
    return out


def show_ntp(dev):
    if not dev.get("ntpServer"):
        return ["     assoc     address        ref clock        st   when   poll reach  delay  offset   disp",
                " * sys.peer 0.0.0.0"]
    return [f"Clock is synchronized, stratum 3, reference is {dev['ntpServer']}",
            "nominal freq is 250.0000 Hz, actual freq is 250.0000 Hz, precision is 2**20",
            "ntp uptime is 124000 (1/100 of seconds), resolution is 4000",
            "reference time is E5D4A2C1.24F9B4C0 (14:12:31.144 UTC Tue Nov 24 2026)",
            "clock offset is 0.0071 msec, root delay is 4.13 msec",
            "root dispersion is 8.82 msec, peer dispersion is 3.25 msec",
            "loopfilter state is 'CTRL' (Normal), drift is 0.000000 s/s"]


def show_ntp_assoc(dev):
    return ["  address         ref clock     st   when   poll reach  delay  offset   disp",
            f"* {dev.get('ntpServer') or '10.1.1.1'}      .NTP.         3     28     64   377   4.13   0.007   8.71",
            " * sys.peer"]


def ping(topo, dev, target):
    if not M.is_valid_ip(target):
        return ["% Unrecognized host or address"]
    ok = M.can_reach(topo, dev, target)
    return ["Type escape sequence to abort.",
            f"Sending 5, 100-byte ICMP Echos to {target}, timeout is 2 seconds:",
            "!!!!!" if ok else ".....",
            "Success rate is 100 percent (5/5), round-trip min/avg/max = 1/2/4 ms" if ok
            else "Success rate is 0 percent (0/5)"]


def traceroute(topo, dev, target):
    ok = M.can_reach(topo, dev, target)
    head = ["Type escape sequence to abort.", f"Tracing the route to {target}", "",
            "VRF info: (vrf in name/id, vrf out tag/id)"]
    if ok:
        return head + [f" 1 {target} 1 msec 1 msec 1 msec"]
    return head + [" 1  *  *  *", " 2  *  *  *", " 3  *  *  *"]


# ------------------------------------------------------------- running config
def render_running(topo, dev):
    L = ["Building configuration...", "", "Current configuration : 2148 bytes", "!", "version 17.9"]
    if dev.get("svcPwd"):
        L.append("service password-encryption")
    L += ["!", f"hostname {dev['hostname']}", "!"]

    for v in dev.get("vlans") or []:
        L.append(f"vlan {v['id']}")
        if v.get("name"):
            L.append(f" name {v['name']}")
    if dev.get("vlans"):
        L.append("!")

    for u in dev.get("users") or []:
        L.append(f"username {u['name']} privilege 15 secret 9 $9${str(u['secret'])[:10]}$encrypted")
    if dev.get("users"):
        L.append("!")

    if dev.get("ntpServer"):
        L += [f"ntp server {dev['ntpServer']}", "!"]

    if dev.get("dhcp"):
        for e in dev["dhcp"].get("excluded") or []:
            L.append("ip dhcp excluded-address "
                     + (e["low"] if e["low"] == e["high"] else f"{e['low']} {e['high']}"))
        for p in dev["dhcp"]["pools"]:
            L += ["!", f"ip dhcp pool {p['name']}"]
            if p.get("net"):
                L.append(f" network {p['net']} {prefix_to_mask(p['pref'])}")
            if p.get("router"):
                L.append(f" default-router {p['router']}")
            if p.get("dns"):
                L.append(f" dns-server {p['dns']}")
            if p.get("domain"):
                L.append(f" domain-name {p['domain']}")
            L.append(f" lease {p.get('leaseRaw') or '1'}")
        L.append("!")

    for name, c in dev["intf"].items():
        if name.startswith(("Lo", "vlan", "Vlan")) and not c.get("ip"):
            continue
        L.append(f"interface {name}")
        if not c.get("adminUp"):
            L.append(" shutdown")
        if c.get("desc"):
            L.append(f" description {c['desc']}")
        if c.get("ip"):
            L.append(f" ip address {c['ip']} {c.get('mask') or prefix_to_mask(c['pref'])}")
        if c.get("mtu") and c["mtu"] != 1500:
            L.append(f" mtu {c['mtu']}")
        if c.get("helper"):
            L.append(f" ip helper-address {c['helper']}")
        if c.get("ospfCost"):
            L.append(f" ip ospf cost {c['ospfCost']}")
        if c.get("ospfHello"):
            L.append(f" ip ospf hello-interval {c['ospfHello']}")
        if c.get("ospfPrio") is not None:
            L.append(f" ip ospf priority {c['ospfPrio']}")
        if c.get("ospfNet") == "point-to-point":
            L.append(" ip ospf network point-to-point")
        if c.get("ospfPassive"):
            L.append(" ip ospf passive-interface")
        if c.get("mtuIgnore"):
            L.append(" ip ospf mtu-ignore")
        if c.get("summary"):
            L.append(" ip summary-address ospf "
                     + f"{dev['ospf']['pid'] if dev.get('ospf') else 1} "
                     + f"{c['summary']['ip']} {prefix_to_mask(c['summary']['pref'])}")
        if dev.get("ospf") and name in dev["ospf"]["enabled"] and not any(
                c.get("ip") and in_subnet(c["ip"], r["net"], r["pref"])
                for r in dev["ospf"]["routers"]):
            L.append(f" ip ospf {dev['ospf']['pid']} area {_ifarea(dev, name)}")
        if c.get("aclIn"):
            L.append(f" ip access-group {c['aclIn']} in")
        if c.get("aclOut"):
            L.append(f" ip access-group {c['aclOut']} out")

        vp = dev["vlanPorts"].get(name)
        if vp and vp.get("mode") == "trunk":
            L += [" switchport trunk encapsulation dot1q", " switchport mode trunk"]
            if vp.get("native") is not None:
                L.append(f" switchport trunk native vlan {vp['native']}")
        elif vp and vp.get("mode") == "access":
            L += [f" switchport access vlan {vp['vlan']}", " switchport mode access"]
        elif vp and vp.get("mode") == "routed":
            L.append(" no switchport")
        elif dev.get("role") == "switch" and name.startswith(("Gig", "Fa")):
            L += [" switchport mode access", " switchport access vlan 1"]
        L.append("!")

    if dev.get("ospf"):
        o = dev["ospf"]
        L.append(f"router ospf {o['pid']}")
        for r in o["routers"]:
            L.append(f" network {r['net']} {r.get('wild', prefix_to_mask(r['pref']))} "
                     f"area {r['area']}")
        if o.get("rid"):
            L.append(f" router-id {o['rid']}")
        if o.get("defaultOriginate"):
            L.append(" default-information originate")
        for p in o.get("passive") or []:
            L.append(f" passive-interface {p}")
        if o.get("autoCost") and o["autoCost"] != 100:
            L.append(f" auto-cost reference-bandwidth {o['autoCost']}")
        if o.get("distance") and o["distance"] != 110:
            L.append(f" distance {o['distance']}")
        L.append("!")

    if dev.get("eigrp"):
        e = dev["eigrp"]
        L += [f"router eigrp {e['as']}", f" address-family ipv4 autonomous-system {e['as']}"]
        for n in e["networks"]:
            L.append(f"  network {n['net']} {n.get('wild', prefix_to_mask(n['pref']))}")
        if e.get("rid"):
            L.append(f"  eigrp router-id {e['rid']}")
        for p in e.get("passive") or []:
            L.append(f"  passive-interface {p}")
        if e.get("variance") and e["variance"] > 1:
            L.append(f"  variance {e['variance']}")
        if e.get("stub"):
            L.append(f"  eigrp stub {e['stub']}")
        L += [" exit-address-family", "!"]

    if dev.get("bgp"):
        b = dev["bgp"]
        L += [f"router bgp {b['as']}",
              f" bgp router-id {b.get('routerId') or M.rid_of(dev) or '0.0.0.0'}"]
        for n in b["neighbors"]:
            L.append(f" neighbor {n['ip']} remote-as {n['remoteAs']}")
        for n in b["networks"]:
            L.append(f" network {n['net']} mask {prefix_to_mask(n['pref'])}")
        L.append("!")

    for s in dev["statics"]:
        if s.get("defaultGw"):
            L.append(f"ip default-gateway {s['nh']}")
        elif s.get("iface"):
            L.append(f"ip route {s['net']} {prefix_to_mask(s['pref'])} {s['iface']}")
        else:
            L.append(f"ip route {s['net']} {prefix_to_mask(s['pref'])} {s['nh']}")
    if dev["statics"]:
        L.append("!")

    for a in dev.get("aclStandard") or []:
        L.append(f"ip access-list standard {a['name']}")
        L += [f" {_rule_text(r)}" for r in a["rules"]]
        L.append("!")
    for a in dev.get("aclExtended") or []:
        L.append(f"ip access-list extended {a['name']}")
        L += [f" {_rule_text(r)}" for r in a["rules"]]
        L.append("!")

    L += ["line con 0", " logging synchronous", "line vty 0 4"]
    vty = dev["lineVty"]
    if vty.get("password"):
        L.append(f" password {vty['password']}")
    if vty.get("loginLocal"):
        L.append(" login local")
    elif vty.get("login") is False:
        L.append(" no login")
    else:
        L.append(" login")
    L += [f" transport input {vty.get('transport', 'telnet')}", "!"]
    L += ["end", ""]
    return L
