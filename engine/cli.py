"""IOS-like command parser and handlers."""
from __future__ import annotations

import re

from .net import (
    in_subnet, int_to_ip, ip_to_int, is_valid_ip, mask_to_prefix, net_addr,
    net_of, parse_ip, prefix_to_mask, wild_to_prefix, pref_to_wild,
)
from . import model as M
from . import render as R

TOKEN_EXPAND = {
    "sh": "show", "conf": "configure", "int": "interface", "e": "exit",
    "ex": "exit", "en": "enable", "dis": "disable", "wr": "write",
    "ro": "router", "net": "network", "pass": "passive-interface",
    "desc": "description",
}

_PROMPT_MODE = {"user": ">", "privileged": "#"}


def new_session(hostname: str) -> dict:
    return {"hostname": hostname, "mode": "user", "submode": None,
            "submodeId": None, "history": []}


def full_prompt(topo: dict, hostname: str, sess: dict) -> str:
    dev = M.by_name(topo, hostname)
    host = dev["hostname"] if dev else hostname
    mode = sess["mode"]
    if mode == "user":
        return host + ">"
    if mode == "privileged":
        return host + "#"
    sub = sess.get("submode")
    label = {
        "interface": "config-if", "router": "config-router",
        "router-ospf": "config-router", "router-eigrp": "config-router",
        "router-bgp": "config-router", "line": "config-line",
        "vlan": "config-vlan", "acl-std": "config-std-nacl",
        "acl-ext": "config-ext-nacl", "ip": "config-dhcp",
    }.get(sub, "config")
    return f"{host}({label})#"


# ------------------------------------------------------------------ tokenize
def tokenize(line: str) -> list[dict]:
    return [{"s": m.group(1), "i": m.start()} for m in re.finditer(r"(\S+)", line)]


def expand(tok: str) -> str:
    return TOKEN_EXPAND.get(tok.lower(), tok.lower())


# -------------------------------------------------------------------- matcher
def try_match(tokens: list[dict], pat: list[str]):
    """Return a list of captured args, or None. Supports :ip :mask :num :name
    :word :iface :rest and {optional} segments."""
    args: list[str] = []
    ti = 0
    for raw in pat:
        optional = raw.startswith("{") and raw.endswith("}")
        body = raw[1:-1] if optional else raw

        if body == ":rest":
            if ti < len(tokens):
                args.append(" ".join(t["s"] for t in tokens[ti:]))
                ti = len(tokens)
            continue

        if body.startswith(":"):
            if ti >= len(tokens):
                if optional:
                    continue
                return None
            tok = tokens[ti]["s"]
            nxt = tokens[ti + 1]["s"] if ti + 1 < len(tokens) else None
            if body == ":ip":
                if not is_valid_ip(tok):
                    return None
                args.append(tok)
                ti += 1
            elif body == ":mask":
                if not is_valid_ip(tok):
                    return None
                args.append(tok)
                ti += 1
            elif body == ":num":
                if not tok.isdigit():
                    return None
                args.append(tok)
                ti += 1
            elif body == ":name":
                if not re.fullmatch(r"[\w.\-]+", tok):
                    return None
                args.append(tok)
                ti += 1
            elif body == ":word":
                if not tok or tok.startswith("?"):
                    return None
                args.append(tok)
                ti += 1
            elif body == ":iface":
                if not re.fullmatch(r"[A-Za-z][A-Za-z\-/0-9.]*", tok):
                    return None
                args.append(tok)
                ti += 1
            else:
                return None
            continue

        if ti >= len(tokens):
            if optional:
                continue
            return None
        tok = tokens[ti]["s"].lower()
        full = expand(tok)
        lit = body.lower()
        if not (tok == lit or full == lit or (lit.startswith(tok) and tok)):
            if optional:
                continue
            return None
        ti += 1

    if ti < len(tokens):
        return None
    return args


def match_command(tokens: list[dict], patterns: list[tuple]):
    """First match wins, but literal keywords beat parameter placeholders.

    Without this ranking ``show ip interface brief`` would be captured by
    ``show ip interface :word`` before the literal pattern is ever tried.
    """
    best = None
    best_rank = None
    for pat, handler in patterns:
        args = try_match(tokens, pat)
        if args is None:
            continue
        params = sum(1 for p in pat if p.strip("{}").startswith(":"))
        rank = (params, -len(pat))
        if best_rank is None or rank < best_rank:
            best, best_rank = (handler, args), rank
        if params == 0:
            break  # fully literal match is optimal
    if best is None:
        return None, None
    return best


# --------------------------------------------------------------- mode tables
def cmds_for(mode: str, sub=None):
    """Return [(pattern, handler)] for the given mode/submode."""
    P = lambda *lits: list(lits)

    show_common = [
        (P("show", "version"), "showVersion"),
        (P("show", "clock"), "showClock"),
        (P("show", "running-config"), "showRun"),
        (P("show", "ip", "interface", "brief"), "showIpIntBrief"),
        (P("show", "ip", "ospf", "neighbor"), "showOspfNbr"),
        (P("show", "ip", "route"), "showIpRoute"),
        (P("show", "vlan", "brief"), "showVlanBrief"),
        (P("show", "interfaces"), "showInterfacesAll"),
        (P("show", "interfaces", ":word"), "showInterface"),
    ]

    if mode == "user":
        return [(P("enable"), "enable")] + show_common

    if mode == "privileged":
        return [
            (P("enable"), "enable"),
            (P("configure", "terminal"), "configTerm"),
            (P("configure"), "configTerm"),
            (P("write", "memory"), "writeMem"),
            (P("write"), "writeMem"),
            (P("disable"), "disable"),
            (P("show", "startup-config"), "showStartup"),
            (P("show", "running-config", "interface", ":word"), "showRunIf"),
            (P("show", "ip", "interface", ":word"), "showIpInterface"),
            (P("show", "ip", "ospf", "interface", "brief"), "showOspfIntBrief"),
            (P("show", "ip", "ospf", "interface", ":iface"), "showOspfIntOne"),
            (P("show", "ip", "ospf", "interface"), "showOspfInt"),
            (P("show", "ip", "ospf", "database"), "showOspfDb"),
            (P("show", "ip", "ospf"), "showOspf"),
            (P("show", "ip", "route", "ospf"), "showIpRouteOspf"),
            (P("show", "ip", "route", "eigrp"), "showIpRouteEigrp"),
            (P("show", "ip", "route", "bgp"), "showIpRouteBgp"),
            (P("show", "ip", "route", "static"), "showIpRouteStatic"),
            (P("show", "ip", "route", "connected"), "showIpRouteConnected"),
            (P("show", "ip", "route", ":ip"), "showIpRouteFor"),
            (P("show", "ip", "protocols"), "showIpProto"),
            (P("show", "ip", "eigrp", "neighbors"), "showEigrpNbr"),
            (P("show", "ip", "eigrp", "topology"), "showEigrpTopo"),
            (P("show", "ip", "bgp", "summary"), "showBgpSum"),
            (P("show", "ip", "bgp"), "showBgpSum"),
            (P("show", "ip", "dhcp", "binding"), "showDhcpBind"),
            (P("show", "ip", "dhcp", "pool"), "showDhcpPool"),
            (P("show", "vlan"), "showVlanBrief"),
            (P("show", "interfaces", "switchport"), "showSwitchport"),
            (P("show", "interfaces", ":word", "switchport"), "showSwitchportIf"),
            (P("show", "access-lists"), "showAcls"),
            (P("show", "arp"), "showArp"),
            (P("show", "ntp", "status"), "showNtp"),
            (P("show", "ntp", "associations"), "showNtpAssoc"),
            (P("show", "spanning-tree"), "showSpanning"),
            (P("ping", ":ip"), "ping"),
            (P("traceroute", ":ip"), "traceroute"),
            (P("clear", "ip", "ospf", "process"), "clearOspf"),
            (P("terminal", "length", ":num"), "termLen"),
            (P("undebug", "all"), "undebugAll"),
        ] + show_common

    global_cfg = [
        (P("hostname", ":name"), "cfgHostname"),
        (P("no", "hostname"), "cfgNoHostname"),
        (P("ip", "routing"), "cfgIpRouting"),
        (P("interface", ":iface"), "cfgInterface"),
        (P("no", "interface", ":iface"), "cfgNoInterface"),
        (P("router", "ospf", ":num"), "cfgRouterOspf"),
        (P("router", "eigrp", ":num"), "cfgRouterEigrp"),
        (P("router", "bgp", ":num"), "cfgRouterBgp"),
        (P("no", "router", "ospf", ":num"), "cfgNoRouter"),
        (P("no", "router", "eigrp", ":num"), "cfgNoRouter"),
        (P("ip", "route", ":ip", ":mask", ":ip"), "cfgIpRoute"),
        (P("ip", "route", ":ip", ":mask", ":word"), "cfgIpRouteIf"),
        (P("no", "ip", "route", ":ip", ":mask", ":ip"), "cfgNoIpRoute"),
        (P("no", "ip", "route", ":ip", ":mask", ":word"), "cfgNoIpRoute"),
        (P("ip", "default-gateway", ":ip"), "cfgDefaultGw"),
        (P("vlan", ":num"), "cfgVlan"),
        (P("no", "vlan", ":num"), "cfgNoVlan"),
        (P("ip", "access-list", "standard", ":name"), "cfgAclStd"),
        (P("no", "ip", "access-list", "standard", ":name"), "cfgNoAclStd"),
        (P("ip", "access-list", "extended", ":name"), "cfgAclExt"),
        (P("no", "ip", "access-list", "extended", ":name"), "cfgNoAclExt"),
        (P("line", "vty", ":num", ":num"), "cfgLineVty"),
        (P("line", "vty", ":num"), "cfgLineVty"),
        (P("line", "vty"), "cfgLineVty"),
        (P("line", "console", ":num"), "cfgLineCon"),
        (P("line", "console"), "cfgLineCon"),
        (P("service", "password-encryption"), "cfgSvcPwd"),
        (P("no", "service", "password-encryption"), "cfgNoSvcPwd"),
        (P("ip", "dhcp", "pool", ":name"), "cfgDhcpPool"),
        (P("no", "ip", "dhcp", "pool", ":name"), "cfgNoDhcpPool"),
        (P("ip", "dhcp", "excluded-address", ":ip", ":ip"), "cfgDhcpExcl"),
        (P("ip", "dhcp", "excluded-address", ":ip"), "cfgDhcpExcl"),
        (P("no", "ip", "dhcp", "excluded-address"), "cfgNoDhcpExcl"),
        (P("ntp", "server", ":ip"), "cfgNtp"),
        (P("no", "ntp", "server"), "cfgNoNtp"),
        (P("banner", "motd", ":rest"), "cfgBanner"),
        (P("no", "banner", "motd"), "cfgNoBanner"),
        (P("username", ":name", "privilege", ":num", "secret", ":word"), "cfgUserAdv"),
        (P("username", ":name", "secret", ":word"), "cfgUser"),
        (P("username", ":name", "privilege", ":num", "password", ":word"), "cfgUserAdv"),
        (P("username", ":name", "password", ":word"), "cfgUser"),
        (P("no", "username", ":name"), "cfgNoUser"),
        (P("do", ":rest"), "cfgDo"),
        (P("end"), "cfgEnd"),
        (P("exit"), "cfgExit"),
    ]

    if mode == "config" and sub is None:
        return global_cfg

    if mode == "config" and sub == "interface":
        return [
            (P("ip", "address", ":ip", ":mask"), "ifIpAddr"),
            (P("no", "ip", "address"), "ifNoIp"),
            (P("ip", "ospf", ":num", "area", ":num"), "ifIpOspf"),
            (P("no", "ip", "ospf", ":num", "area", ":num"), "ifNoIpOspf"),
            (P("ip", "ospf", "cost", ":num"), "ifOspfCost"),
            (P("no", "ip", "ospf", "cost"), "ifNoOspfCost"),
            (P("ip", "ospf", "network", "point-to-point"), "ifOspfP2P"),
            (P("ip", "ospf", "network", "broadcast"), "ifOspfBcast"),
            (P("no", "ip", "ospf", "network", "point-to-point"), "ifNoOspfNet"),
            (P("no", "ip", "ospf", "network", "broadcast"), "ifNoOspfNet"),
            (P("no", "ip", "ospf", "network"), "ifNoOspfNet"),
            (P("ip", "ospf", "hello-interval", ":num"), "ifOspfHello"),
            (P("ip", "ospf", "dead-interval", ":num"), "ifOspfDead"),
            (P("ip", "ospf", "priority", ":num"), "ifOspfPrio"),
            (P("ip", "ospf", "mtu-ignore"), "ifOspfMtu"),
            (P("no", "ip", "ospf", "mtu-ignore"), "ifNoOspfMtu"),
            (P("ip", "ospf", "passive-interface"), "ifOspfPassive"),
            (P("no", "ip", "ospf", "passive-interface"), "ifNoOspfPassive"),
            (P("ip", "summary-address", ":ip", ":mask"), "ifSummary"),
            (P("no", "ip", "summary-address", ":ip", ":mask"), "ifNoSummary"),
            (P("description", ":rest"), "ifDesc"),
            (P("no", "description"), "ifNoDesc"),
            (P("shutdown"), "ifShut"),
            (P("no", "shutdown"), "ifNoShut"),
            (P("mtu", ":num"), "ifMtu"),
            (P("ip", "mtu", ":num"), "ifIpMtu"),
            (P("duplex", "auto"), "ifNoop"),
            (P("speed", "auto"), "ifNoop"),
            (P("bandwidth", ":num"), "ifBw"),
            (P("switchport", "mode", "access"), "swModeAccess"),
            (P("switchport", "mode", "trunk"), "swModeTrunk"),
            (P("switchport", "access", "vlan", ":num"), "swAccVlan"),
            (P("switchport", "trunk", "encapsulation", "dot1q"), "ifNoop"),
            (P("switchport", "trunk", "native", "vlan", ":num"), "swTrunkNative"),
            (P("no", "switchport"), "swNoSwitchport"),
            (P("ip", "helper-address", ":ip"), "ifHelper"),
            (P("no", "ip", "helper-address"), "ifNoHelper"),
            (P("ip", "access-group", ":name", "in"), "ifAclIn"),
            (P("ip", "access-group", ":name", "out"), "ifAclOut"),
            (P("no", "ip", "access-group", ":name", "in"), "ifNoAclIn"),
            (P("no", "ip", "access-group", ":name", "out"), "ifNoAclOut"),
            (P("ip", "policy-route-map", ":word"), "ifNoop"),
        ] + global_cfg

    if mode == "config" and sub == "router-ospf":
        return [
            (P("network", ":ip", ":mask", "area", ":num"), "ospfNetwork"),
            (P("network", ":ip", "area", ":num"), "ospfNetworkClassful"),
            (P("no", "network", ":ip", ":mask", "area", ":num"), "ospfNoNetwork"),
            (P("no", "network", ":ip", ":mask"), "ospfNoNetwork"),
            (P("no", "network", ":ip"), "ospfNoNetworkClassful"),
            (P("router-id", ":ip"), "ospfRouterId"),
            (P("no", "router-id"), "ospfNoRouterId"),
            (P("passive-interface", "default"), "ospfPassiveDefault"),
            (P("passive-interface", ":word"), "ospfPassive"),
            (P("no", "passive-interface", "default"), "ospfNoPassive"),
            (P("no", "passive-interface", ":word"), "ospfNoPassive"),
            (P("default-information", "originate"), "ospfDefaultOrig"),
            (P("no", "default-information", "originate"), "ospfNoDefaultOrig"),
            (P("auto-cost", "reference-bandwidth", ":num"), "ospfAutoCost"),
            (P("maximum-paths", ":num"), "ospfMaxPaths"),
            (P("distance", ":num"), "ospfDistance"),
            (P("area", ":num", "nssa"), "ospfNssa"),
            (P("area", ":num", "stub"), "ospfStub"),
            (P("area", ":num", "virtual-link", ":ip"), "ospfVlink"),
        ] + global_cfg

    if mode == "config" and sub == "router-eigrp":
        return [
            (P("network", ":ip", ":mask"), "eigrpNetwork"),
            (P("network", ":ip"), "eigrpNetworkClassful"),
            (P("no", "network", ":ip", ":mask"), "eigrpNoNetwork"),
            (P("no", "network", ":ip"), "eigrpNoNetworkClassful"),
            (P("eigrp", "router-id", ":ip"), "eigrpRouterId"),
            (P("passive-interface", "default"), "eigrpPassiveDefault"),
            (P("passive-interface", ":word"), "eigrpPassive"),
            (P("no", "passive-interface", "default"), "eigrpNoPassive"),
            (P("no", "passive-interface", ":word"), "eigrpNoPassive"),
            (P("variance", ":num"), "eigrpVariance"),
            (P("maximum-paths", ":num"), "eigrpMaxPaths"),
            (P("no", "auto-summary"), "eigrpNoAutoSummary"),
            (P("auto-summary"), "eigrpAutoSummary"),
            (P("eigrp", "stub", "connected", "summary", "redistributed"), "eigrpStub"),
            (P("eigrp", "stub", "connected", "summary"), "eigrpStub"),
            (P("eigrp", "stub", "connected"), "eigrpStub"),
            (P("eigrp", "stub"), "eigrpStub"),
            (P("no", "eigrp", "stub"), "eigrpNoStub"),
        ] + global_cfg

    if mode == "config" and sub == "router-bgp":
        return [
            (P("bgp", "router-id", ":ip"), "bgpRouterId"),
            (P("neighbor", ":ip", "remote-as", ":num"), "bgpNeighbor"),
            (P("no", "neighbor", ":ip"), "bgpNoNeighbor"),
            (P("neighbor", ":ip", "next-hop-self"), "bgpNextHopSelf"),
            (P("network", ":ip", "mask", ":mask"), "bgpNetwork"),
            (P("network", ":ip"), "bgpNetworkClassful"),
            (P("no", "network", ":ip", "mask", ":mask"), "bgpNoNetwork"),
            (P("default-metric", ":num"), "bgpDefaultMetric"),
            (P("bgp", "log-neighbor-changes"), "ifNoop"),
            (P("address-family", "ipv4"), "ifNoop"),
        ] + global_cfg

    if mode == "config" and sub == "line":
        return [
            (P("password", ":word"), "linePassword"),
            (P("no", "password"), "lineNoPassword"),
            (P("transport", "input", "ssh"), "lineTransportSsh"),
            (P("transport", "input", "telnet"), "lineTransportTelnet"),
            (P("transport", "input", "none"), "lineTransportNone"),
            (P("login", "local"), "lineLoginLocal"),
            (P("login"), "lineLogin"),
            (P("no", "login"), "lineNoLogin"),
            (P("exec-timeout", ":num", ":num"), "ifNoop"),
            (P("logging", "synchronous"), "ifNoop"),
        ]

    if mode == "config" and sub == "vlan":
        return [
            (P("name", ":name"), "vlanName"),
            (P("no", "name"), "vlanNoName"),
        ]

    if mode == "config" and sub == "ip":
        return [
            (P("network", ":ip", ":mask"), "dhcpNetwork"),
            (P("no", "network", ":ip", ":mask"), "dhcpNoNetwork"),
            (P("default-router", ":ip"), "dhcpDefRouter"),
            (P("no", "default-router"), "dhcpNoDefRouter"),
            (P("dns-server", ":ip"), "dhcpDns"),
            (P("no", "dns-server"), "dhcpNoDns"),
            (P("domain-name", ":name"), "dhcpDomain"),
            (P("lease", ":num", ":num", ":num"), "dhcpLease"),
            (P("lease", ":num"), "dhcpLease"),
        ] + [(P("exit"), "cfgExit"), (P("end"), "cfgEnd")]

    return []


# --------------------------------------------------------------- help output
def help_for(tokens, sess, patterns):
    if not tokens or len(tokens) <= 1:
        firsts = sorted({p[0][0].strip("{}") for p, _ in patterns})
        return ["Exec commands:"] + ["  " + f for f in firsts] + [""]
    words = [t["s"].lower() for t in tokens[:-1]]
    options = []
    for pat, _ in patterns:
        if len(pat) < len(tokens):
            continue
        ok = True
        for i, w in enumerate(words):
            lit = pat[i].strip("{}")
            if lit.startswith(":"):
                continue
            if not (expand(w) == lit.lower() or lit.lower().startswith(expand(w))):
                ok = False
                break
        if not ok:
            continue
        lit = pat[len(tokens) - 1].strip("{}")
        if lit.startswith(":"):
            continue
        if lit not in options:
            options.append(lit)
    return [", ".join(options)] if options else ["% Unrecognized command"]


# ------------------------------------------------------------------ handlers
def _if(dev, sess):
    return dev["intf"].get(sess["submodeId"])


def _pool(dev, sess):
    if not dev.get("dhcp"):
        return None
    return next((p for p in dev["dhcp"]["pools"] if p["name"] == sess["submodeId"]), None)


def _acl(dev, sess):
    pool = dev["aclStandard"] if sess["submode"] == "acl-std" else dev["aclExtended"]
    return next((a for a in pool if a["name"] == sess["submodeId"]), None)


def _wild_from_mask(mask: str) -> str:
    return int_to_ip((~ip_to_int(mask)) & 0xFFFFFFFF)


def acl_rule(ctx, tokens):
    sess, dev = ctx["sess"], ctx["dev"]
    acl = _acl(dev, sess)
    if not acl:
        return {"out": ["% ACL not found"], "err": True}
    toks = [t["s"] for t in tokens]
    if not toks:
        return {"out": ["% Incomplete command."], "err": True}
    if toks[0] == "no":
        if acl["rules"]:
            acl["rules"].pop()
        return {"out": []}
    action = toks[0]
    if action not in ("permit", "deny"):
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}

    if sess["submode"] == "acl-std":
        rest = toks[1:]
        if rest and rest[0] == "any":
            acl["rules"].append({"action": action, "src": "any", "wild": "0.0.0.0"})
            return {"out": []}
        if len(rest) >= 2 and is_valid_ip(rest[0]) and is_valid_ip(rest[1]):
            acl["rules"].append({"action": action, "src": rest[0], "wild": rest[1]})
            return {"out": []}
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}

    # extended
    i = 1
    if i >= len(toks):
        return {"out": ["% Incomplete command."], "err": True}
    proto = toks[i]
    i += 1
    if proto not in ("ip", "tcp", "udp", "icmp", "eigrp", "ospf", "gre", "esp"):
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}

    def parse_addr():
        nonlocal i
        if i < len(toks) and toks[i] == "any":
            i += 1
            return {"ip": "any", "wild": "255.255.255.255"}
        if i < len(toks) and toks[i] == "host":
            if i + 1 >= len(toks) or not is_valid_ip(toks[i + 1]):
                raise ValueError
            ip = toks[i + 1]
            i += 2
            return {"ip": ip, "wild": "0.0.0.0"}
        if i + 1 >= len(toks) or not is_valid_ip(toks[i]) or not is_valid_ip(toks[i + 1]):
            raise ValueError
        ip, wild = toks[i], toks[i + 1]
        i += 2
        return {"ip": ip, "wild": wild}

    try:
        src = parse_addr()
        sport = None
        if i < len(toks) and toks[i] == "eq":
            sport = toks[i + 1]
            i += 2
        dst = parse_addr()
        dport = None
        if i < len(toks) and toks[i] == "eq":
            dport = toks[i + 1]
            i += 2
    except (ValueError, IndexError):
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    if i != len(toks):
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    acl["rules"].append({"action": action, "proto": proto, "src": src, "dst": dst,
                         "srcPort": sport, "dstPort": dport})
    return {"out": []}


HANDLERS = {
    # --- exec
    "enable": lambda c: {"mode": "privileged", "submode": None, "submodeId": None},
    "disable": lambda c: {"mode": "user", "submode": None, "submodeId": None},
    "configTerm": lambda c: {"mode": "config", "submode": None, "submodeId": None},
    "cfgEnd": lambda c: {"mode": "privileged", "submode": None, "submodeId": None},
    "cfgExit": lambda c: {"mode": "privileged", "submode": None, "submodeId": None},
    "writeMem": lambda c: {"out": ["Building configuration...", "", "[OK]"]},
    "showVersion": lambda c: {"out": R.show_version(c["dev"])},
    "showClock": lambda c: {"out": ["*09:12:44.318 UTC Sat Nov 28 2026"]},
    "showRun": lambda c: {"out": R.render_running(c["topo"], c["dev"])},
    "showStartup": lambda c: {"out": ["Using 1234 out of 65536 bytes", "!", "end"]},
    "showIpIntBrief": lambda c: {"out": R.show_ip_int_brief(c["dev"])},
    "showInterface": lambda c: {"out": R.show_interface(c["dev"], c["args"][0])},
    "showInterfacesAll": lambda c: {"out": R.show_interface(c["dev"], None)},
    "showIpInterface": lambda c: {"out": R.show_interface(c["dev"], c["args"][0])},
    "showOspfNbr": lambda c: {"out": R.show_ospf_neighbors(c["topo"], c["dev"])},
    "showOspfIntBrief": lambda c: {"out": R.show_ospf_int_brief(c["topo"], c["dev"])},
    "showOspfIntOne": lambda c: {"out": R.show_ospf_interface(
        c["topo"], c["dev"], M.norm_if(c["dev"], c["args"][0]))},
    "showOspfInt": lambda c: {"out": R.show_ospf_interface(c["topo"], c["dev"])},
    "showOspfDb": lambda c: {"out": R.show_ospf_db(c["dev"])},
    "showOspf": lambda c: {"out": R.show_ospf_process(c["dev"])},
    "showIpRoute": lambda c: {"out": R.show_ip_route(c["topo"], c["dev"])},
    "showIpRouteFor": lambda c: {"out": R.show_ip_route(c["topo"], c["dev"], c["args"][0])},
    "showIpRouteOspf": lambda c: {"out": R.show_ip_route_filtered(c["topo"], c["dev"], "ospf")},
    "showIpRouteEigrp": lambda c: {"out": R.show_ip_route_filtered(c["topo"], c["dev"], "eigrp")},
    "showIpRouteBgp": lambda c: {"out": R.show_ip_route_filtered(c["topo"], c["dev"], "bgp")},
    "showIpRouteStatic": lambda c: {"out": R.show_ip_route_filtered(c["topo"], c["dev"], "static")},
    "showIpRouteConnected": lambda c: {"out": R.show_ip_route_filtered(c["topo"], c["dev"], "connected")},
    "showIpProto": lambda c: {"out": R.show_ip_protocols(c["topo"], c["dev"])},
    "showEigrpNbr": lambda c: {"out": R.show_eigrp_neighbors(c["topo"], c["dev"])},
    "showEigrpTopo": lambda c: {"out": R.show_eigrp_topology(c["topo"], c["dev"])},
    "showBgpSum": lambda c: {"out": R.show_bgp_summary(c["topo"], c["dev"])},
    "showVlanBrief": lambda c: {"out": R.show_vlan(c["dev"])},
    "showSwitchport": lambda c: {"out": R.show_switchport(c["dev"], None)},
    "showSwitchportIf": lambda c: {"out": R.show_switchport(c["dev"], c["args"][0])},
    "showAcls": lambda c: {"out": R.show_access_lists(c["dev"])},
    "showArp": lambda c: {"out": R.show_arp(c["topo"], c["dev"])},
    "showDhcpBind": lambda c: {"out": R.show_dhcp_binding(c["dev"])},
    "showDhcpPool": lambda c: {"out": R.show_dhcp_pool(c["dev"])},
    "showNtp": lambda c: {"out": R.show_ntp(c["dev"])},
    "showNtpAssoc": lambda c: {"out": R.show_ntp_assoc(c["dev"])},
    "showSpanning": lambda c: {"out": ["", "VLAN0001", "  Spanning tree enabled protocol ieee",
                                       "  Root ID    Priority    32769"]},
    "termLen": lambda c: {"out": []},
    "undebugAll": lambda c: {"out": ["All possible debugging has been turned off"]},
    "clearOspf": lambda c: ({"out": ["OSPF process reset"]} if c["dev"].get("ospf")
                            else {"out": ["%OSPF: Clear received for an instance not running"], "err": True}),
    "ping": lambda c: {"out": R.ping(c["topo"], c["dev"], c["args"][0])},
    "traceroute": lambda c: {"out": R.traceroute(c["topo"], c["dev"], c["args"][0])},
    "ifNoop": lambda c: {"out": []},

    # --- global config
    "cfgHostname": lambda c: _set_hostname(c, c["args"][0]),
    "cfgNoHostname": lambda c: _set_hostname(c, "Router"),
    "cfgIpRouting": lambda c: {"out": []},
    "cfgInterface": lambda c: _cfg_interface(c),
    "cfgNoInterface": lambda c: _cfg_no_interface(c),
    "cfgRouterOspf": lambda c: _cfg_router_ospf(c),
    "cfgRouterEigrp": lambda c: _cfg_router_eigrp(c),
    "cfgRouterBgp": lambda c: _cfg_router_bgp(c),
    "cfgNoRouter": lambda c: _cfg_no_router(c),
    "cfgIpRoute": lambda c: _cfg_ip_route(c, iface_route=False),
    "cfgIpRouteIf": lambda c: _cfg_ip_route(c, iface_route=True),
    "cfgNoIpRoute": lambda c: _cfg_no_ip_route(c),
    "cfgDefaultGw": lambda c: _cfg_default_gw(c),
    "cfgVlan": lambda c: _cfg_vlan(c),
    "cfgNoVlan": lambda c: _cfg_no_vlan(c),
    "vlanName": lambda c: _vlan_name(c),
    "vlanNoName": lambda c: _vlan_name(c, None),
    "cfgAclStd": lambda c: _cfg_acl(c, "standard"),
    "cfgNoAclStd": lambda c: _cfg_no_acl(c, "standard"),
    "cfgAclExt": lambda c: _cfg_acl(c, "extended"),
    "cfgNoAclExt": lambda c: _cfg_no_acl(c, "extended"),
    "cfgLineVty": lambda c: _cfg_line(c, "vty"),
    "cfgLineCon": lambda c: _cfg_line(c, "con"),
    "cfgSvcPwd": lambda c: c["dev"].update(svcPwd=True) or {"out": []},
    "cfgNoSvcPwd": lambda c: c["dev"].update(svcPwd=False) or {"out": []},
    "cfgDhcpPool": lambda c: _cfg_dhcp_pool(c),
    "cfgNoDhcpPool": lambda c: _cfg_no_dhcp_pool(c),
    "cfgDhcpExcl": lambda c: _cfg_dhcp_excl(c),
    "cfgNoDhcpExcl": lambda c: _cfg_no_dhcp_excl(c),
    "cfgNtp": lambda c: c["dev"].update(ntpServer=c["args"][0]) or {"out": []},
    "cfgNoNtp": lambda c: c["dev"].update(ntpServer=None) or {"out": []},
    "cfgBanner": lambda c: c["dev"].update(banner=c["args"][0]) or {"out": []},
    "cfgNoBanner": lambda c: c["dev"].update(banner=None) or {"out": []},
    "cfgUser": lambda c: _cfg_user(c, c["args"][0], c["args"][1]),
    "cfgUserAdv": lambda c: _cfg_user(c, c["args"][0], c["args"][2]),
    "cfgNoUser": lambda c: _cfg_no_user(c),
    "cfgDo": lambda c: _cfg_do(c),

    # --- interface
    "ifIpAddr": lambda c: _if_ip(c),
    "ifNoIp": lambda c: _clear_ip(c),
    "ifIpOspf": lambda c: _if_ospf(c),
    "ifNoIpOspf": lambda c: _if_no_ospf(c),
    "ifOspfCost": lambda c: _set_if(c, "ospfCost", int(c["args"][0])),
    "ifNoOspfCost": lambda c: _set_if(c, "ospfCost", None),
    "ifOspfP2P": lambda c: _set_if(c, "ospfNet", "point-to-point"),
    "ifOspfBcast": lambda c: _set_if(c, "ospfNet", "broadcast"),
    # `no ip ospf network ...` reverts to the interface default (broadcast on Ethernet)
    "ifNoOspfNet": lambda c: _clr_if(c, "ospfNet"),
    "ifOspfHello": lambda c: _set_if(c, "ospfHello", int(c["args"][0])),
    "ifOspfDead": lambda c: _set_if(c, "ospfDead", int(c["args"][0])),
    "ifOspfPrio": lambda c: _set_if(c, "ospfPrio", int(c["args"][0])),
    "ifOspfMtu": lambda c: _set_if(c, "mtuIgnore", True),
    "ifNoOspfMtu": lambda c: _set_if(c, "mtuIgnore", False),
    "ifOspfPassive": lambda c: _set_if(c, "ospfPassive", True),
    "ifNoOspfPassive": lambda c: _set_if(c, "ospfPassive", False),
    "ifSummary": lambda c: _if_summary(c),
    "ifNoSummary": lambda c: _set_if(c, "summary", None),
    "ifDesc": lambda c: _set_if(c, "desc", c["args"][0]),
    "ifNoDesc": lambda c: _set_if(c, "desc", None),
    "ifShut": lambda c: _set_if(c, "adminUp", False),
    "ifNoShut": lambda c: _set_if(c, "adminUp", True),
    "ifMtu": lambda c: _set_if(c, "mtu", int(c["args"][0])),
    "ifIpMtu": lambda c: _set_if(c, "mtu", int(c["args"][0]) + 14),
    "ifBw": lambda c: _set_if(c, "bw", int(c["args"][0])),
    "swModeAccess": lambda c: _sw_mode(c, "access"),
    "swModeTrunk": lambda c: _sw_mode(c, "trunk"),
    "swAccVlan": lambda c: _sw_vlan(c, int(c["args"][0])),
    "swTrunkNative": lambda c: _sw_native(c, int(c["args"][0])),
    "swNoSwitchport": lambda c: c["dev"]["vlanPorts"].update({c["sess"]["submodeId"]: {"mode": "routed", "vlan": 1}}) or {"out": []},
    "ifHelper": lambda c: _set_if(c, "helper", c["args"][0]),
    "ifNoHelper": lambda c: _set_if(c, "helper", None),
    "ifAclIn": lambda c: _set_if(c, "aclIn", c["args"][0]),
    "ifAclOut": lambda c: _set_if(c, "aclOut", c["args"][0]),
    "ifNoAclIn": lambda c: _set_if(c, "aclIn", None),
    "ifNoAclOut": lambda c: _set_if(c, "aclOut", None),

    # --- ospf
    "ospfNetwork": lambda c: _ospf_network(c),
    "ospfNetworkClassful": lambda c: _ospf_network_classful(c),
    "ospfNoNetwork": lambda c: _ospf_no_network(c),
    "ospfNoNetworkClassful": lambda c: _ospf_no_network_classful(c),
    "ospfRouterId": lambda c: _ospf_set(c, "rid", c["args"][0]),
    "ospfNoRouterId": lambda c: _ospf_set(c, "rid", None),
    "ospfPassive": lambda c: _ospf_passive(c, True),
    "ospfPassiveDefault": lambda c: _ospf_passive_default(c),
    "ospfNoPassive": lambda c: _ospf_passive(c, False),
    "ospfDefaultOrig": lambda c: _ospf_set(c, "defaultOriginate", True),
    "ospfNoDefaultOrig": lambda c: _ospf_set(c, "defaultOriginate", False),
    "ospfAutoCost": lambda c: _ospf_set(c, "autoCost", int(c["args"][0])),
    "ospfMaxPaths": lambda c: _ospf_set(c, "maxPaths", int(c["args"][0])),
    "ospfDistance": lambda c: _ospf_set(c, "distance", int(c["args"][0])),
    "ospfNssa": lambda c: _ospf_set(c, "nssa", int(c["args"][0])),
    "ospfStub": lambda c: _ospf_set(c, "stub", int(c["args"][0])),
    "ospfVlink": lambda c: _ospf_set(c, "vlinks", [c["args"][1]]),

    # --- eigrp
    "eigrpNetwork": lambda c: _eigrp_network(c),
    "eigrpNetworkClassful": lambda c: _eigrp_network_classful(c),
    "eigrpNoNetwork": lambda c: _eigrp_no_network(c),
    "eigrpNoNetworkClassful": lambda c: _eigrp_no_network_classful(c),
    "eigrpRouterId": lambda c: _eigrp_set(c, "rid", c["args"][0]),
    "eigrpPassive": lambda c: _eigrp_passive(c, True),
    "eigrpPassiveDefault": lambda c: _eigrp_passive_default(c),
    "eigrpNoPassive": lambda c: _eigrp_passive(c, False),
    "eigrpVariance": lambda c: _eigrp_set(c, "variance", int(c["args"][0])),
    "eigrpMaxPaths": lambda c: _eigrp_set(c, "maxPaths", int(c["args"][0])),
    "eigrpNoAutoSummary": lambda c: _eigrp_set(c, "autoSummary", False),
    "eigrpAutoSummary": lambda c: _eigrp_set(c, "autoSummary", True),
    "eigrpStub": lambda c: _eigrp_set(c, "stub", "connected"),
    "eigrpNoStub": lambda c: _eigrp_set(c, "stub", None),

    # --- bgp
    "bgpRouterId": lambda c: _bgp_set(c, "routerId", c["args"][0]),
    "bgpNeighbor": lambda c: _bgp_neighbor(c),
    "bgpNoNeighbor": lambda c: _bgp_no_neighbor(c),
    "bgpNextHopSelf": lambda c: _bgp_set(c, "nextHopSelf", True),
    "bgpNetwork": lambda c: _bgp_network(c),
    "bgpNetworkClassful": lambda c: _bgp_network_classful(c),
    "bgpNoNetwork": lambda c: _bgp_no_network(c),
    "bgpDefaultMetric": lambda c: _bgp_set(c, "defaultMetric", int(c["args"][0])),

    # --- line
    "linePassword": lambda c: _line_password(c),
    "lineNoPassword": lambda c: _line_password(c, None),
    "lineTransportSsh": lambda c: c["dev"]["lineVty"].update(transport="ssh") or {"out": []},
    "lineTransportTelnet": lambda c: c["dev"]["lineVty"].update(transport="telnet") or {"out": []},
    "lineTransportNone": lambda c: c["dev"]["lineVty"].update(transport="none") or {"out": []},
    "lineLogin": lambda c: c["dev"]["lineVty"].update(login=True) or {"out": []},
    "lineNoLogin": lambda c: c["dev"]["lineVty"].update(login=False) or {"out": []},
    "lineLoginLocal": lambda c: c["dev"]["lineVty"].update(loginLocal=True) or {"out": []},

    # --- dhcp pool
    "dhcpNetwork": lambda c: _dhcp_network(c),
    "dhcpNoNetwork": lambda c: _dhcp_network(c, clear=True),
    "dhcpDefRouter": lambda c: _dhcp_field(c, "router", c["args"][0]),
    "dhcpNoDefRouter": lambda c: _dhcp_field(c, "router", None),
    "dhcpDns": lambda c: _dhcp_field(c, "dns", c["args"][0]),
    "dhcpNoDns": lambda c: _dhcp_field(c, "dns", None),
    "dhcpDomain": lambda c: _dhcp_field(c, "domain", c["args"][0]),
    "dhcpLease": lambda c: _dhcp_field(c, "leaseRaw", " ".join(c["args"])),
}


# ---- small config helpers -------------------------------------------------
def _set_hostname(ctx, name):
    dev = ctx["dev"]
    dev["hostname"] = name
    sess = ctx["sess"]
    sess["hostname"] = name          # prompt follows the new name
    return {"out": []}


def _clr_if(ctx, key):
    c = ctx["dev"]["intf"].get(ctx["sess"]["submodeId"])
    if c is not None:
        c.pop(key, None)
    return {"out": []}


def _set_if(ctx, key, val):
    c = _if(ctx["dev"], ctx["sess"])
    if c is not None:
        c[key] = val
    return {"out": []}


def _cfg_interface(ctx):
    dev, tok = ctx["dev"], ctx["args"][0]
    canonical = M.canon_if(tok)
    if not canonical:
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    name = M.norm_if(dev, tok)
    if name not in dev["intf"]:
        if not re.match(r"^(GigabitEthernet|FastEthernet|Serial|Loopback|VLAN|Tunnel)", name):
            return {"out": ["% Invalid input detected at '^' marker."], "err": True}
        dev["intf"][name] = {"ip": None, "mask": None, "pref": None, "adminUp": False,
                             "desc": None, "kind": "loopback" if name.startswith("Lo") else "physical",
                             "mtu": 1500, "_created": True}
    return {"mode": "config", "submode": "interface", "submodeId": name}


def _cfg_no_interface(ctx):
    dev, name = ctx["dev"], M.norm_if(ctx["dev"], ctx["args"][0])
    if dev["intf"].get(name, {}).get("_created"):
        del dev["intf"][name]
    return {"out": []}


def _cfg_router_ospf(ctx):
    dev, pid = ctx["dev"], int(ctx["args"][0])
    if not dev.get("ospf"):
        dev["ospf"] = {"pid": pid, "area": 0, "routers": [], "rid": None, "passive": [],
                       "defaultOriginate": False, "distance": 110, "enabled": [], "autoCost": 100}
    elif dev["ospf"]["pid"] != pid:
        return {"out": [f"% OSPF is already running with process id {dev['ospf']['pid']}"], "err": True}
    return {"mode": "config", "submode": "router-ospf", "submodeId": "ospf"}


def _cfg_router_eigrp(ctx):
    dev, asn = ctx["dev"], int(ctx["args"][0])
    if not dev.get("eigrp"):
        dev["eigrp"] = {"as": asn, "networks": [], "rid": None, "passive": [], "variance": 1}
    elif dev["eigrp"]["as"] != asn:
        return {"out": [f"% EIGRP is already running with AS {dev['eigrp']['as']}"], "err": True}
    return {"mode": "config", "submode": "router-eigrp", "submodeId": "eigrp"}


def _cfg_router_bgp(ctx):
    dev, asn = ctx["dev"], int(ctx["args"][0])
    if not dev.get("bgp"):
        dev["bgp"] = {"as": asn, "routerId": M.rid_of(dev) or "0.0.0.0",
                      "neighbors": [], "networks": [], "nextHopSelf": False}
    elif dev["bgp"]["as"] != asn:
        return {"out": [f"% BGP is already running with AS {dev['bgp']['as']}"], "err": True}
    return {"mode": "config", "submode": "router-bgp", "submodeId": "bgp"}


def _cfg_no_router(ctx):
    ctx["dev"]["ospf"] = None
    ctx["dev"]["eigrp"] = None
    return {"out": []}


def _cfg_ip_route(ctx, iface_route: bool):
    dev = ctx["dev"]
    net, mask, target = ctx["args"][0], ctx["args"][1], ctx["args"][2]
    pref = mask_to_prefix(mask)
    if pref < 0:
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    if iface_route:
        dev["statics"].append({"net": net, "pref": pref, "iface": M.norm_if(dev, target), "ad": 0})
    else:
        if not is_valid_ip(target):
            return {"out": ["% Invalid input detected at '^' marker."], "err": True}
        dev["statics"].append({"net": net, "pref": pref, "nh": target, "ad": 1})
    return {"out": []}


def _cfg_no_ip_route(ctx):
    dev, net, mask, target = ctx["dev"], ctx["args"][0], ctx["args"][1], ctx["args"][2]
    pref = mask_to_prefix(mask)
    if pref >= 0:
        dev["statics"] = [s for s in dev["statics"]
                          if not (s["net"] == net and s["pref"] == pref
                                  and (s.get("nh") == target or s.get("iface") == target))]
    return {"out": []}


def _cfg_default_gw(ctx):
    dev = ctx["dev"]
    dev["statics"] = [s for s in dev["statics"] if not s.get("defaultGw")]
    dev["statics"].append({"net": "0.0.0.0", "pref": 0, "nh": ctx["args"][0], "ad": 1, "defaultGw": True})
    return {"out": []}


def _cfg_vlan(ctx):
    dev, vid = ctx["dev"], int(ctx["args"][0])
    if not any(v["id"] == vid for v in dev["vlans"]):
        dev["vlans"].append({"id": vid, "name": None, "active": True})
    return {"mode": "config", "submode": "vlan", "submodeId": int(vid)}


def _cfg_no_vlan(ctx):
    ctx["dev"]["vlans"] = [v for v in ctx["dev"]["vlans"] if v["id"] != int(ctx["args"][0])]
    return {"out": []}


def _vlan_name(ctx, name="__keep__"):
    vid = ctx["sess"].get("submodeId")
    try:
        vid = int(vid)
    except (TypeError, ValueError):
        return {"out": ["% VLAN submode not active"], "err": True}
    if name == "__keep__":
        name = ctx["args"][0]
    for v in ctx["dev"]["vlans"]:
        if v["id"] == vid:
            v["name"] = name
    return {"out": []}


def _cfg_acl(ctx, kind):
    dev = ctx["dev"]
    pool = dev["aclStandard"] if kind == "standard" else dev["aclExtended"]
    if not any(a["name"] == ctx["args"][0] for a in pool):
        pool.append({"name": ctx["args"][0], "rules": []})
    return {"mode": "config",
            "submode": "acl-std" if kind == "standard" else "acl-ext",
            "submodeId": ctx["args"][0]}


def _cfg_no_acl(ctx, kind):
    dev = ctx["dev"]
    key = "aclStandard" if kind == "standard" else "aclExtended"
    dev[key] = [a for a in dev[key] if a["name"] != ctx["args"][0]]
    return {"out": []}


def _cfg_line(ctx, kind):
    args = ctx["args"]
    try:
        start = int(args[0])
    except (IndexError, ValueError):
        start = 0
    end = int(args[1]) if len(args) > 1 else start
    return {"mode": "config", "submode": "line", "submodeId": {"kind": kind, "from": start, "to": end}}


def _line_password(ctx, value="__keep__"):
    dev = ctx["dev"]
    if value == "__keep__":
        value = ctx["args"][0]
    if isinstance(ctx["sess"]["submodeId"], dict) and ctx["sess"]["submodeId"]["kind"] == "vty":
        dev["lineVty"]["password"] = value
    return {"out": []}


def _cfg_dhcp_pool(ctx):
    dev = ctx["dev"]
    if not dev.get("dhcp"):
        dev["dhcp"] = {"pools": [], "excluded": []}
    dev["dhcp"]["pools"].append({"name": ctx["args"][0], "net": None, "pref": 24,
                                 "router": None, "dns": None, "lease": 1})
    return {"mode": "config", "submode": "ip", "submodeId": ctx["args"][0]}


def _cfg_no_dhcp_pool(ctx):
    if ctx["dev"].get("dhcp"):
        ctx["dev"]["dhcp"]["pools"] = [p for p in ctx["dev"]["dhcp"]["pools"]
                                       if p["name"] != ctx["args"][0]]
    return {"out": []}


def _cfg_dhcp_excl(ctx):
    dev = ctx["dev"]
    if not dev.get("dhcp"):
        dev["dhcp"] = {"pools": [], "excluded": []}
    low = ctx["args"][0]
    high = ctx["args"][1] if len(ctx["args"]) > 1 else low
    dev["dhcp"]["excluded"].append({"low": low, "high": high})
    return {"out": []}


def _cfg_no_dhcp_excl(ctx):
    if ctx["dev"].get("dhcp"):
        ctx["dev"]["dhcp"]["excluded"] = []
    return {"out": []}


def _cfg_user(ctx, name, secret):
    ctx["dev"]["users"].append({"name": name, "secret": secret})
    return {"out": []}


def _cfg_no_user(ctx):
    ctx["dev"]["users"] = [u for u in ctx["dev"]["users"] if u["name"] != ctx["args"][0]]
    return {"out": []}


def _cfg_do(ctx):
    tmp = {"hostname": ctx["dev"]["hostname"], "mode": "privileged",
           "submode": None, "submodeId": None, "history": []}
    res = run_command(ctx["topo"], ctx["dev"]["hostname"], tmp, ctx["args"][0])
    return {"out": res.get("out", [])}


def _if_ip(ctx):
    c = _if(ctx["dev"], ctx["sess"])
    if c is None:
        return {"out": ["% Interface not present"], "err": True}
    ip, mask = ctx["args"][0], ctx["args"][1]
    pref = mask_to_prefix(mask)
    if pref < 0:
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    c.update(ip=ip, mask=mask, pref=pref)
    return {"out": []}


def _clear_ip(ctx):
    c = _if(ctx["dev"], ctx["sess"])
    if c is not None:
        c.update(ip=None, mask=None, pref=None)
    return {"out": []}


def _if_ospf(ctx):
    dev, name = ctx["dev"], ctx["sess"]["submodeId"]
    if not dev.get("ospf"):
        dev["ospf"] = {"pid": int(ctx["args"][0]), "area": int(ctx["args"][1]), "routers": [],
                       "rid": None, "passive": [], "defaultOriginate": False,
                       "distance": 110, "enabled": [], "autoCost": 100}
    c = dev["intf"].get(name)
    if c is not None:
        c["ospfIf"] = True
        c["ospfIfArea"] = int(ctx["args"][1])
    if name not in dev["ospf"]["enabled"]:
        dev["ospf"]["enabled"].append(name)
    return {"out": []}


def _if_no_ospf(ctx):
    dev, name = ctx["dev"], ctx["sess"]["submodeId"]
    if dev.get("ospf"):
        dev["ospf"]["enabled"] = [n for n in dev["ospf"]["enabled"] if n != name]
    c = dev["intf"].get(name)
    if c is not None:
        c["ospfIf"] = False
        c["ospfIfArea"] = None
    return {"out": []}


def _if_summary(ctx):
    c = _if(ctx["dev"], ctx["sess"])
    if c is not None:
        c["summary"] = {"ip": ctx["args"][0], "pref": mask_to_prefix(ctx["args"][1])}
    return {"out": []}


def _sw_mode(ctx, mode):
    dev = ctx["dev"]
    name = ctx["sess"]["submodeId"]
    cur = dev["vlanPorts"].get(name) or {}
    dev["vlanPorts"][name] = {"mode": mode, "vlan": cur.get("vlan", 1)}
    return {"out": []}


def _sw_vlan(ctx, vid):
    dev = ctx["dev"]
    name = ctx["sess"]["submodeId"]
    cur = dev["vlanPorts"].get(name) or {}
    dev["vlanPorts"][name] = {"mode": "access", "vlan": vid,
                              "native": cur.get("native")}
    return {"out": []}


def _sw_native(ctx, vid):
    dev = ctx["dev"]
    name = ctx["sess"]["submodeId"]
    cur = dev["vlanPorts"].get(name) or {}
    dev["vlanPorts"][name] = {"mode": "trunk", "vlan": cur.get("vlan", 1), "native": vid}
    return {"out": []}


def _ospf_network(ctx):
    dev = ctx["dev"]
    pref = wild_to_prefix(ctx["args"][1])
    if pref < 0:
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    area = int(ctx["args"][2])
    net = net_addr(ctx["args"][0], pref)
    dev["ospf"]["routers"].append({"net": net, "pref": pref, "area": area,
                                   "wild": pref_to_wild(pref)})
    dev["ospf"]["area"] = area
    return {"out": []}


def _ospf_network_classful(ctx):
    dev = ctx["dev"]
    parsed = parse_ip(ctx["args"][0])
    if not parsed:
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    ip, pref = parsed
    area = int(ctx["args"][1])
    dev["ospf"]["routers"].append({"net": net_addr(ip, pref), "pref": pref,
                                   "area": area, "wild": pref_to_wild(pref)})
    dev["ospf"]["area"] = area
    return {"out": []}


def _ospf_no_network(ctx):
    dev = ctx["dev"]
    pref = wild_to_prefix(ctx["args"][1])
    net = net_addr(ctx["args"][0], pref) if pref >= 0 else ctx["args"][0]
    dev["ospf"]["routers"] = [r for r in dev["ospf"]["routers"]
                              if not (r["net"] == net and r["pref"] == pref)]
    return {"out": []}


def _ospf_no_network_classful(ctx):
    parsed = parse_ip(ctx["args"][0])
    if parsed:
        ip, pref = parsed
        ctx["dev"]["ospf"]["routers"] = [
            r for r in ctx["dev"]["ospf"]["routers"]
            if not (r["net"] == net_addr(ip, pref) and r["pref"] == pref)]
    return {"out": []}


def _ospf_set(ctx, key, val):
    ctx["dev"]["ospf"][key] = val
    return {"out": []}


def _ospf_passive(ctx, enable):
    dev, name = ctx["dev"], M.norm_if(ctx["dev"], ctx["args"][0])
    passive = dev["ospf"].setdefault("passive", [])
    if enable:
        if name not in passive:
            passive.append(name)
    else:
        dev["ospf"]["passive"] = [n for n in passive if n != name and ctx["args"][0] != "default"]
    return {"out": []}


def _ospf_passive_default(ctx):
    ctx["dev"]["ospf"]["passive"] = list(ctx["dev"]["intf"].keys())
    return {"out": []}


def _eigrp_network(ctx):
    dev = ctx["dev"]
    pref = wild_to_prefix(ctx["args"][1])
    if pref < 0:
        return {"out": ["% Invalid input detected."], "err": True}
    dev["eigrp"]["networks"].append({"net": net_addr(ctx["args"][0], pref), "pref": pref,
                                     "wild": pref_to_wild(pref)})
    return {"out": []}


def _eigrp_network_classful(ctx):
    parsed = parse_ip(ctx["args"][0])
    ip, pref = parsed
    ctx["dev"]["eigrp"]["networks"].append({"net": net_addr(ip, pref), "pref": pref,
                                            "wild": pref_to_wild(pref)})
    return {"out": []}


def _eigrp_no_network(ctx):
    pref = wild_to_prefix(ctx["args"][1])
    net = net_addr(ctx["args"][0], pref) if pref >= 0 else ctx["args"][0]
    ctx["dev"]["eigrp"]["networks"] = [
        n for n in ctx["dev"]["eigrp"]["networks"] if not (n["net"] == net and n["pref"] == pref)]
    return {"out": []}


def _eigrp_no_network_classful(ctx):
    parsed = parse_ip(ctx["args"][0])
    if parsed:
        ip, pref = parsed
        ctx["dev"]["eigrp"]["networks"] = [
            n for n in ctx["dev"]["eigrp"]["networks"]
            if not (n["net"] == net_addr(ip, pref) and n["pref"] == pref)]
    return {"out": []}


def _eigrp_set(ctx, key, val):
    ctx["dev"]["eigrp"][key] = val
    return {"out": []}


def _eigrp_passive(ctx, enable):
    dev, name = ctx["dev"], M.norm_if(ctx["dev"], ctx["args"][0])
    passive = dev["eigrp"].setdefault("passive", [])
    if enable:
        if name not in passive:
            passive.append(name)
    else:
        dev["eigrp"]["passive"] = [n for n in passive if n != name]
    return {"out": []}


def _eigrp_passive_default(ctx):
    ctx["dev"]["eigrp"]["passive"] = list(ctx["dev"]["intf"].keys())
    return {"out": []}


def _bgp_set(ctx, key, val):
    ctx["dev"]["bgp"][key] = val
    return {"out": []}


def _bgp_neighbor(ctx):
    ip, remote_as = ctx["args"][0], int(ctx["args"][1])
    bgp = ctx["dev"]["bgp"]
    peers = [n for n in bgp["neighbors"] if n["ip"] != ip]   # re-adding replaces
    peers.append({"ip": ip, "pref": 24, "remoteAs": remote_as})
    bgp["neighbors"] = peers
    return {"out": []}


def _bgp_no_neighbor(ctx):
    ctx["dev"]["bgp"]["neighbors"] = [n for n in ctx["dev"]["bgp"]["neighbors"]
                                      if n["ip"] != ctx["args"][0]]
    return {"out": []}


def _bgp_network(ctx):
    pref = mask_to_prefix(ctx["args"][1])
    if pref < 0:
        return {"out": ["% Invalid input detected."], "err": True}
    ctx["dev"]["bgp"]["networks"].append({"net": net_addr(ctx["args"][0], pref), "pref": pref})
    return {"out": []}


def _bgp_network_classful(ctx):
    parsed = parse_ip(ctx["args"][0])
    ip, pref = parsed
    ctx["dev"]["bgp"]["networks"].append({"net": net_addr(ip, pref), "pref": pref})
    return {"out": []}


def _bgp_no_network(ctx):
    pref = mask_to_prefix(ctx["args"][1])
    net = net_addr(ctx["args"][0], pref)
    ctx["dev"]["bgp"]["networks"] = [n for n in ctx["dev"]["bgp"]["networks"]
                                     if not (n["net"] == net and n["pref"] == pref)]
    return {"out": []}


def _dhcp_network(ctx, clear=False):
    pool = _pool(ctx["dev"], ctx["sess"])
    if pool:
        if clear:
            pool["net"] = None
        else:
            pool["net"] = ctx["args"][0]
            pool["pref"] = mask_to_prefix(ctx["args"][1])
    return {"out": []}


def _dhcp_field(ctx, key, val):
    pool = _pool(ctx["dev"], ctx["sess"])
    if pool:
        pool[key] = val
    return {"out": []}


# --------------------------------------------------------------- entry point
def _run_command(topo: dict, hostname: str, sess: dict, raw_line: str) -> dict:
    line = raw_line.strip()
    if not line:
        return {"out": []}
    dev = M.by_name(topo, hostname)
    if dev is None:
        return {"out": ["% device not found"], "err": True}

    if re.fullmatch(r"(exit|quit)", line, re.I):
        if sess["mode"] == "config" and sess.get("submode"):
            return {"mode": "config", "submode": None, "submodeId": sess["submodeId"]}
        if sess["mode"] == "config":
            return {"mode": "privileged", "submode": None, "submodeId": None}
        if sess["mode"] == "privileged":
            return {"mode": "user", "submode": None, "submodeId": None}
        return {"out": ["% Press ENTER to get started"]}

    if re.fullmatch(r"end", line, re.I):
        return {"mode": "privileged", "submode": None, "submodeId": None}

    tokens = tokenize(line)
    first = tokens[0]["s"].lower()

    if sess["mode"] == "user" and expand(first) == "enable":
        return {"mode": "privileged", "submode": None, "submodeId": None}

    mode = sess["mode"]
    sub = None
    if mode == "config":
        sub = {
            "interface": "interface", "router-ospf": "router-ospf",
            "router-eigrp": "router-eigrp", "router-bgp": "router-bgp",
            "line": "line", "vlan": "vlan", "ip": "ip",
            "acl-std": "acl", "acl-ext": "acl",
        }.get(sess.get("submode"))

    patterns = cmds_for("config" if mode == "config" else mode, sub)
    if mode == "config" and sess.get("submode") in ("acl-std", "acl-ext"):
        patterns = [(["permit", ":rest"], "__acl"), (["deny", ":rest"], "__acl"),
                    (["no", ":rest"], "__aclNo"), (["no"], "__aclNo"),
                    (["exit"], "__exit_ac"), (["end"], "__end_ac")] + patterns

    if any(t["s"] == "?" for t in tokens):
        return {"out": help_for(tokens, sess, patterns)}

    handler, args = match_command(tokens, patterns)
    if handler is None:
        return _invalid(line, tokens, patterns)
    if handler == "__acl":
        return acl_rule({"topo": topo, "dev": dev, "sess": sess}, _merged_acl_tokens(tokens))
    if handler in ("__aclNo",):
        return acl_rule({"topo": topo, "dev": dev, "sess": sess}, tokens)
    if handler == "__exit_ac":
        return {"mode": "config", "submode": None, "submodeId": sess.get("submodeId")}
    if handler == "__end_ac":
        return {"mode": "privileged", "submode": None, "submodeId": None}

    fn = HANDLERS.get(handler)
    if fn is None:
        return {"out": [f'% " {line} " is not a valid command'], "err": True}

    ctx = {"topo": topo, "dev": dev, "sess": sess, "args": args,
           "tokens": tokens, "line": line}
    result = fn(ctx) or {}
    if result.get("err"):
        return result
    out = result.get("out", [])
    res = {"out": out}
    if "mode" in result:
        res.update(mode=result["mode"], submode=result.get("submode"),
                   submodeId=result["submodeId"] if "submodeId" in result
                   else sess.get("submodeId"))
    return res


def _merged_acl_tokens(tokens):
    """permit/deny handlers want the whole line including the action word."""
    return tokens


def _invalid(line: str, tokens: list[dict], patterns) -> dict:
    best, caret_at = 0, len(line)
    for pat, _ in patterns:
        matched = 0
        for i, raw in enumerate(pat):
            body = raw.strip("{}")
            if body.startswith(":") or body == ":rest":
                break
            if i >= len(tokens):
                break
            tok = expand(tokens[i]["s"].lower())
            if tok == body.lower() or body.lower().startswith(tok):
                matched += 1
            else:
                break
        if matched > best:
            best = matched
            caret_at = tokens[matched]["i"] if matched < len(tokens) else len(line)
    return {"out": ["% Invalid input detected at '^' marker."], "err": True, "caret": caret_at}


# ------------------------------------------------------------ output filters
_FILTERS = {"include": "include", "exclude": "exclude", "begin": "begin",
            "section": "section", "count": "count"}


def _apply_filter(lines, kind, pattern):
    try:
        rx = re.compile(pattern)
    except re.error:
        return None
    if kind == "include":
        return [l for l in lines if rx.search(l)]
    if kind == "exclude":
        return [l for l in lines if not rx.search(l)]
    if kind == "begin":
        for i, l in enumerate(lines):
            if rx.search(l):
                return lines[i:]
        return []
    if kind == "section":
        blocks, cur = [], []
        for l in lines:
            if cur and l[:1] not in (" ", "\t"):
                blocks.append(cur); cur = []
            cur.append(l)
        if cur:
            blocks.append(cur)
        out = []
        for blk in blocks:
            if any(rx.search(l) for l in blk):
                out += [l for l in blk if l.strip() != "!"]
        return out
    return lines


def run_command(topo: dict, hostname: str, sess: dict, raw_line: str) -> dict:
    """Run a command, honouring IOS output modifiers: `| include|exclude|
    begin|section|count <regex>` (any unambiguous prefix, e.g. `| i`, `| sec`)."""
    if "|" not in raw_line or "?" in raw_line:
        return _run_command(topo, hostname, sess, raw_line)
    base, _, tail = raw_line.partition("|")
    parts = tail.strip().split(None, 1)
    if not parts:
        return {"out": ["% Incomplete command."], "err": True}
    word = parts[0].lower()
    kinds = [k for k in _FILTERS if k.startswith(word)]
    if not kinds:
        return {"out": ["% Invalid input detected at '^' marker."], "err": True}
    kind = kinds[0]
    if len(parts) < 2:
        return {"out": ["% Incomplete command."], "err": True}
    pattern = parts[1].strip()
    res = _run_command(topo, hostname, sess, base)
    if res.get("err") or "out" not in res:
        return res
    if kind == "count":
        rx_lines = _apply_filter(res["out"], "include", pattern)
        n = len(rx_lines) if rx_lines is not None else 0
        res["out"] = [f"Number of lines which match regexp = {n}"]
        return res
    filtered = _apply_filter(res["out"], kind, pattern)
    if filtered is None:
        return {"out": ["% Invalid regular expression"], "err": True}
    res["out"] = filtered
    return res
