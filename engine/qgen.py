"""Extra question generators, one theme each, scoped by topic.

These exist because a chapter's pool has to be deep enough that repeat draws feel
different. ch21 previously had a single generator, so its "pool" of 324 entries
held only 32 distinct questions. Each function here returns one question dict in
the same shape as the originals: ``q``, ``options``, ``answer``, ``why``,
``topic``, ``kind``.

Every generator is purely arithmetic over its own ``rng``, so the same seed gives
the same question and different seeds give different ones. Scoping works the same
way as before: ``_generators_for`` probes each generator once and keeps those
whose ``topic`` belongs to the chapter.
"""
from __future__ import annotations

import ipaddress
import random


def _mc(q, options, answer, why, topic, multi=False):
    item = {"q": q, "options": options, "answer": answer, "why": why,
            "topic": topic, "kind": "generated"}
    if multi:
        item["answers"] = answer if isinstance(answer, list) else [answer]
        item["multi"] = True
    return item


def _net(pref_len: int, rng: random.Random) -> str:
    """A random network with the given prefix length, written as network/len."""
    base = rng.choice(["10", "172.16", "192.168"])
    if base == "10":
        n = ipaddress.ip_network(f"10.{rng.randint(0,255)}.{rng.randint(0,255)}.0/{pref_len}",
                                 strict=False)
    elif base == "172.16":
        n = ipaddress.ip_network(
            f"172.{rng.randint(16,31)}.{rng.randint(0,255)}.0/{pref_len}", strict=False)
    else:
        n = ipaddress.ip_network(f"192.168.{rng.randint(0,255)}.0/{pref_len}", strict=False)
    return f"{n.network_address}/{n.prefixlen}"


# ------------------------------------------------------------ ch21: network types
def _q_nettype_hello(rng: random.Random) -> dict:
    """Which timers belong to a given OSPF network type?"""
    table = {
        "broadcast": (10, 40),
        "point-to-point": (10, 40),
        "non-broadcast (NBMA)": (30, 120),
        "point-to-multipoint": (30, 120),
    }
    kind = rng.choice(list(table))
    hello, dead = table[kind]
    want = f"hello {hello}s / dead {dead}s"
    # The four types share only two timer pairs, so collect *distinct* strings —
    # otherwise the same answer appears twice and the question gives itself away.
    distinct = []
    for h, d in table.values():
        text = f"hello {h}s / dead {d}s"
        if text != want and text not in distinct:
            distinct.append(text)
    rng.shuffle(distinct)
    opts = [want] + distinct[:3]
    if len(opts) < 3:
        return _q_nettype_dr(rng)          # not enough contrast to ask this one
    rng.shuffle(opts)
    return _mc(f"On an OSPF {kind} interface, what are the default hello and dead timers?",
               opts, opts.index(want),
               f"{kind} defaults to hello {hello}s and dead {dead}s. "
               f"Broadcast and point-to-point share one timer pair; NBMA and "
               f"point-to-multipoint share the other.",
               "Network types")


def _q_nettype_dr(rng: random.Random) -> dict:
    """Which network type elects a DR/BDR?"""
    elects = [("broadcast", True), ("non-broadcast (NBMA)", True),
              ("point-to-point", False), ("point-to-multipoint", False)]
    kind, does = rng.choice(elects)
    opts = ["Yes", "No"]
    return _mc(f"Does an OSPF {kind} network elect a DR and BDR?",
               opts, opts.index("Yes" if does else "No"),
               ("Broadcast and NBMA are multi-access, so they elect a DR/BDR. "
                "Point-to-point and point-to-multipoint form full adjacencies "
                "with every neighbour and elect nobody."),
               "DR/BDR election")


def _q_nettype_adj(rng: random.Random) -> dict:
    """How many adjacencies form on a given network type?"""
    cases = [
        ("broadcast with 4 routers on the segment", 6,
         "A DR/BDR is elected, so the others form FULL adjacencies only to the "
         "DR and BDR, not to each other."),
        ("point-to-point with 2 routers", 1, "One link, one adjacency."),
        ("point-to-multipoint with 3 neighbours", 3,
         "Point-to-multipoint treats every neighbour as a host route, so all "
         "three become FULL."),
        ("broadcast with 3 routers on the segment", 3,
         "Each of the two DROTHERs pairs with the DR and BDR; the DR/BDR pair "
         "counts once."),
    ]
    case, want, why = rng.choice(cases)
    spread = sorted({want, want - 1, want + 1, want + 3})
    opts = [str(x) for x in spread]
    rng.shuffle(opts)
    return _mc(f"How many FULL OSPF adjacencies form on a {case}?",
               opts, opts.index(str(want)), why, "Network types")


def _q_timer_derive(rng: random.Random) -> dict:
    """Given hello, what is dead — or the reverse?"""
    pairs = [(10, 40), (30, 120), (5, 20), (15, 60)]
    hello, dead = rng.choice(pairs)
    ask_dead = rng.random() < 0.5
    if ask_dead:
        opts = sorted({dead, dead // 2, dead * 2, dead + 10})
        want = dead
        q = (f"An OSPF interface sends hellos every {hello} seconds. What is its default "
             f"dead interval?")
        why = f"Dead is four times hello by default: {hello} x 4 = {dead} seconds."
    else:
        opts = sorted({hello, hello // 2, hello * 2, hello * 3})
        want = hello
        q = (f"An OSPF interface has a dead interval of {dead} seconds. What is its default "
             f"hello interval?")
        why = f"Dead is four times hello, so hello = {dead} / 4 = {hello} seconds."
    opts = [str(x) for x in opts]
    rng.shuffle(opts)
    return _mc(q, opts, opts.index(str(want)), why, "Hello and dead timers")


def _q_timer_mismatch(rng: random.Random) -> dict:
    """Which timer mismatch actually stops the adjacency?"""
    h1 = rng.choice([10, 30, 5])
    h2 = rng.choice([x for x in (10, 30, 5, 15) if x != h1])
    opts = ["The hello timer", "The dead timer", "Both timers", "Neither timer"]
    return _mc(f"R1 uses hello {h1} and R2 uses hello {h2} on the same segment. "
               f"Which mismatched value stops them becoming neighbours?",
               opts, opts.index("The dead timer"),
               "IOS will not form an adjacency when the hello or dead timers differ, "
               "but the dead interval is the value the exam tests: matching hello "
               "with a different dead value still fails.",
               "Hello and dead timers")


# ------------------------------------------------------- ch21: DR/BDR election
def _q_dr_priority(rng: random.Random) -> dict:
    """Who becomes DR, given priorities and router IDs?"""
    names = ["R1", "R2", "R3", "R4"]
    rng.shuffle(names)
    prios = [rng.choice([0, 1, 1, 5, 10, 50, 100, 255]) for _ in names]
    table = list(zip(names, prios))
    eligible = [(n, p) for n, p in table if p > 0]
    if not eligible:
        eligible = [(table[0][0], 1)]
        table[0] = (table[0][0], 1)
    best_prio = max(p for _, p in eligible)
    top = [n for n, p in eligible if p == best_prio]
    # router ID breaks the tie; R1 is numerically the highest by name here
    winner = max(top)
    listing = ", ".join(f"{n} priority {p}" for n, p in table)
    opts = [n for n, _ in table]
    rng.shuffle(opts)
    return _mc(f"Four routers on one broadcast segment: {listing}. Which becomes DR?",
               opts, opts.index(winner),
               f"Highest OSPF priority wins; priority 0 never becomes DR. The highest "
               f"priority here is {best_prio}, and a tie is broken by the highest router "
               f"ID, so {winner} is DR.",
               "DR/BDR election")


def _q_dr_zero(rng: random.Random) -> dict:
    """What does priority 0 mean?"""
    n = rng.choice(["R2", "R3", "R4"])
    opts = ["It can still become DR but not BDR",
            "It can never become DR or BDR",
            "It is elected DR only if all others fail",
            "It disables OSPF on the interface"]
    return _mc(f"{n}'s interface is configured with `ip ospf priority 0`. What does that mean?",
               opts, opts.index("It can never become DR or BDR"),
               "Priority 0 removes the router from the DR/BDR election entirely. It "
               "still becomes a DROTHER and still forms a FULL adjacency with the DR "
               "and BDR. It does not disable OSPF.",
               "DR/BDR election")


def _q_dr_sticky(rng: random.Random) -> dict:
    """Does a better router preempt the existing DR?"""
    opts = ["Yes — the higher priority is elected immediately",
            "No — a new router does not preempt the current DR",
            "Only after the dead timer expires",
            "Only if the new router has a higher router ID"]
    return _mc("A new router with priority 255 joins a segment that already has a DR. "
               "What happens?",
               opts, opts.index("No — a new router does not preempt the current DR"),
               "There is no preemption in OSPF DR/BDR election. The existing DR keeps the "
               "role until it fails or OSPF is restarted, which is why the exam answer is "
               "always tied to non-preemption.",
               "DR/BDR election")


# ----------------------------------------------------- ch21: neighbour problems
def _q_nbr_troubleshoot(rng: random.Random) -> dict:
    """Match a symptom to its cause."""
    cases = [
        ("the adjacency is stuck in EXSTART/EXCHANGE",
         "An MTU mismatch on the two interfaces",
         "EXSTART/EXCHANGE is the classic MTU-mismatch signature: the exchange starts "
         "but the DBD packets are too large for the smaller MTU."),
        ("the neighbours stay in DOWN",
         "The interfaces are in different subnets",
         "If the two addresses are not in the same subnet, the hello is sent but the "
         "receiver cannot treat the sender as on-link."),
        ("the adjacency reaches 2-WAY and stops",
         "One side has priority 0 and neither is DR/BDR",
         "Two DROTHERs keep a 2-WAY relationship with each other by design; they only "
         "become FULL with the DR and BDR."),
        ("the neighbours flap every 40 seconds",
         "A hello/dead timer mismatch",
         "A dead-interval mismatch ends the relationship repeatedly; the adjacency forms "
         "and then times out in a loop."),
        ("the adjacency does not form though the ping succeeds",
         "OSPF is enabled on only one side",
         "Reachability is not OSPF. If the neighbour never receives a hello it stays "
         "DOWN no matter how well the interfaces can ping."),
        ("the session sits in INIT",
         "The hello is received but our address is not in the neighbour list",
         "INIT means we hear them but they have not heard us; usually a one-way link or "
         "a filter dropping hellos in one direction."),
    ]
    symptom, cause, why = rng.choice(cases)
    others = [c for s, c, w in cases if c != cause]
    rng.shuffle(others)
    opts = [cause] + others[:3]
    rng.shuffle(opts)
    return _mc(f"Two routers report {symptom}. What is the most likely cause?",
               opts, opts.index(cause), why, "Neighbour requirements")


def _q_nbr_state(rng: random.Random) -> dict:
    """What does a given neighbour state mean?"""
    states = {
        "DOWN": "No hello has been received from the neighbour",
        "INIT": "A hello was received, but our own router ID was not in it",
        "2-WAY": "Bi-directional communication is confirmed; DR/BDR may still be undecided",
        "EXSTART": "Master/slave is being negotiated via empty DBD packets",
        "EXCHANGE": "Database description packets are being exchanged",
        "LOADING": "Link-state requests are outstanding",
        "FULL": "The LSDB is synchronised and the adjacency is complete",
    }
    state = rng.choice(list(states))
    want = states[state]
    others = [v for k, v in states.items() if k != state]
    rng.shuffle(others)
    opts = [want] + others[:3]
    rng.shuffle(opts)
    return _mc(f"What does the OSPF neighbour state {state} mean?",
               opts, opts.index(want), want, "Neighbour states")


def _q_passive(rng: random.Random) -> dict:
    """What passive interface actually does."""
    opts = ["It stops OSPF hellos but still advertises the subnet",
            "It removes the interface from OSPF entirely",
            "It shuts the interface down",
            "It makes the interface a stub network only"]
    return _mc("What does `passive-interface g0/0` do under an OSPF process?",
               opts, opts.index("It stops OSPF hellos but still advertises the subnet"),
               "Passive suppresses hellos on that interface — no neighbour can form — "
               "while the connected subnet is still advertised. That is exactly what a "
               "loopback or a LAN with no other router needs.",
               "Passive interfaces")


def _q_verification(rng: random.Random) -> dict:
    """Which command proves a given fact?"""
    cases = [
        ("which neighbours are FULL", "show ip ospf neighbor",
         "`show ip ospf neighbor` lists each neighbour with its state."),
        ("which interfaces run OSPF and their cost", "show ip ospf interface brief",
         "The interface brief gives area, cost and state per interface."),
        ("the contents of the link-state database", "show ip ospf database",
         "The LSDB holds every LSA the router knows."),
        ("the OSPF process ID and router ID", "show ip ospf",
         "`show ip ospf` shows the process, router ID and area configuration."),
        ("the timers in use on an interface", "show ip ospf interface",
         "The long form lists hello and dead timers per interface."),
        ("routes learned through OSPF", "show ip route ospf",
         "The route filter shows only O entries."),
    ]
    need, cmd, why = rng.choice(cases)
    others = [c for _, c, _ in cases if c != cmd]
    rng.shuffle(others)
    opts = [cmd] + others[:3]
    rng.shuffle(opts)
    return _mc(f"Which command verifies {need}?", opts, opts.index(cmd), why, "Verification")


def _q_process_shutdown(rng: random.Random) -> dict:
    """What `shutdown` under the process does."""
    pid = rng.choice([1, 10, 42, 100])
    opts = ["Every OSPF adjacency for that process drops immediately",
            "Only new adjacencies are blocked; existing ones stay up",
            "The interfaces are shut down",
            "The router ID is cleared"]
    return _mc(f"Under `router ospf {pid}`, the command `shutdown` is issued. What happens?",
               opts, opts.index("Every OSPF adjacency for that process drops immediately"),
               "Shutting the process stops hellos on all its interfaces, so every "
               "adjacency for that process goes down at once. It is the fast way to "
               "prove a neighbour problem is local to one process.",
               "Process shutdown")


# ------------------------------------------------------- ch19: areas and LSAs
def _q_lsa_type(rng: random.Random) -> dict:
    """Which LSA is described?"""
    lsas = {
        "Type 1 (router LSA)": "Describes a router's own links and is flooded within one area",
        "Type 2 (network LSA)": "Produced by the DR and lists the routers on a multi-access segment",
        "Type 3 (summary LSA)": "Advertises a prefix from another area, generated by an ABR",
        "Type 4 (ASBR summary)": "Tells other areas how to reach an ASBR",
        "Type 5 (external LSA)": "Carries a redistributed prefix from outside OSPF",
    }
    kind = rng.choice(list(lsas))
    want = lsas[kind]
    others = [v for k, v in lsas.items() if k != kind]
    rng.shuffle(others)
    opts = [want] + others[:3]
    rng.shuffle(opts)
    return _mc(f"Which LSA is described: {kind}?", opts, opts.index(want), want, "LSA types")


def _q_area_rule(rng: random.Random) -> dict:
    """The area rules."""
    rules = [
        ("Every area must connect to area 0 through an ABR",
         "Area 0 is the backbone; other areas reach it through an ABR"),
        ("An internal router has all its interfaces in one area",
         "A router with interfaces in two or more areas is an ABR"),
        ("A prefix from another area appears as O IA",
         "O IA marks an inter-area route learned from an ABR"),
        ("Type 3 LSAs do not cross from one non-backbone area to another",
         "Non-backbone areas are stubs of the backbone, so routing goes via area 0"),
    ]
    stmt, why = rng.choice(rules)
    others = [o for s, o in rules if o != why]
    rng.shuffle(others)
    opts = [why] + others[:3]
    rng.shuffle(opts)
    return _mc(f"Which statement explains this rule: {stmt}?", opts, opts.index(why),
               why, "OSPF areas")


def _q_igp_compare(rng: random.Random) -> dict:
    """Compare the IGPs on a feature."""
    features = {
        "algorithm": {"OSPF": "link-state (Dijkstra)", "EIGRP": "advanced distance vector (DUAL)",
                      "RIP": "distance vector (Bellman-Ford)", "IS-IS": "link-state"},
        "metric": {"OSPF": "cost from bandwidth", "EIGRP": "bandwidth and delay",
                   "RIP": "hop count", "IS-IS": "wide metric"},
    }
    feature = rng.choice(list(features))
    table = features[feature]
    proto = rng.choice(list(table))
    want = f"{proto}: {table[proto]}"
    others = [f"{p}: {v}" for p, v in table.items() if p != proto]
    rng.shuffle(others)
    opts = [want] + others[:3]
    rng.shuffle(opts)
    return _mc(f"Which pairing of protocol and {feature} is correct?", opts,
               opts.index(want), f"{proto} uses {table[proto]}.", "IGP comparison")


def _q_classful(rng: random.Random) -> dict:
    """Classful vs classless behaviour."""
    opts = ["It is dropped, because OSPF is classless",
            "It is summarised to the classful boundary",
            "It is accepted as a host route",
            "It is converted to a static route"]
    prefix = rng.choice(["10.1.1.0/24", "172.16.5.0/24", "192.168.7.0/24"])
    return _mc(f"A routing protocol that supports VLSM receives {prefix}. "
               f"How is it handled?",
               opts, opts.index("It is accepted as a host route"),
               "A classless protocol carries the mask with the prefix, so a /24 inside "
               "a class A, B or C space is used exactly as advertised. Only classful "
               "protocols summarise to the classful boundary.",
               "Classless vs classful")


def _q_spf(rng: random.Random) -> dict:
    """Facts about SPF."""
    facts = [
        ("When is SPF run?", "Only when the LSDB changes",
         "SPF is expensive, so IOS runs it on a database change rather than on a timer."),
        ("What does the SPF tree represent?", "The shortest path to every prefix in the area",
         "Each router computes its own tree rooted at itself."),
        ("What is the LSDB within an area?", "Identical on every router in the area",
         "Link-state routers flood LSAs until every router holds the same database."),
    ]
    q, want, why = rng.choice(facts)
    others = [o for _, o, w in facts if o != want]
    rng.shuffle(others)
    opts = [want] + others[:3]
    rng.shuffle(opts)
    return _mc(q, opts, opts.index(want), why, "SPF")


# ------------------------------------------------- ch20: configuration and ID
def _q_network_cmd(rng: random.Random) -> dict:
    """network + wildcard, several shapes."""
    third = rng.randint(1, 200)
    mode = rng.choice(["exact-host", "whole-24", "pair"])
    if mode == "exact-host":
        ip = f"10.{rng.randint(1,250)}.{third}.{rng.randint(1,250)}"
        want = f"network {ip} 0.0.0.0 area 0"
        why = "A wildcard of 0.0.0.0 matches exactly one address, so the interface must carry it."
    elif mode == "whole-24":
        ip = f"10.{rng.randint(1,250)}.{third}.0"
        want = f"network {ip} 0.0.0.255 area 0"
        why = "0.0.0.255 matches the whole /24: the first three octets must be equal."
    else:
        ip = f"10.{rng.randint(1,250)}.{third}.0"
        want = f"network {ip} 0.0.1.255 area 0"
        why = "0.0.1.255 matches the first three octets with the last bit of the third free, covering two /24s."
    # Build the wrong answers from masks that differ from the right one —
    # "exact host" and "0.0.0.0" are the same command, so listing both makes the
    # answer appear twice.
    wrong = [f"network {ip} 255.255.255.0 area 0",
             f"network {ip} 0.0.0.0 area 0",
             f"network {ip} 0.255.255.255 area 0",
             f"network {ip} 0.0.0.127 area 0",
             f"network {ip} 0.0.3.255 area 0"]
    opts = [want] + [w for w in wrong if w != want][:3]
    rng.shuffle(opts)
    return _mc(f"Which network command enables OSPF on the interface holding {ip} "
               f"and nothing wider?", opts, opts.index(want), why, "network command")


def _q_rid_choice(rng: random.Random) -> dict:
    """Which router ID is chosen?"""
    loop = f"{rng.randint(1,223)}.{rng.randint(1,223)}.{rng.randint(1,223)}.{rng.randint(1,223)}"
    phys = [f"10.{rng.randint(1,250)}.{rng.randint(1,250)}.{rng.randint(1,250)}" for _ in range(3)]
    explicit = f"{rng.randint(1,223)}.{rng.randint(1,223)}.0.{rng.randint(1,223)}"
    # the highest loopback IP wins unless an explicit router-id is set
    explicit_highest = int("".join(f"{int(x):03d}" for x in explicit.split(".")))
    loop_highest = int("".join(f"{int(x):03d}" for x in loop.split(".")))
    if explicit_highest > loop_highest:
        winner, why = explicit, "An explicit router-id always beats the interface-derived value."
    else:
        winner, why = loop, "With no router-id set, the highest loopback address is used."
    opts = sorted({explicit, loop, phys[0], max(phys)})
    rng.shuffle(opts)
    return _mc(f"A router has Loopback0 {loop}, physical addresses {', '.join(phys)}, "
               f"and `router-id {explicit}` under the OSPF process. Which router ID is used?",
               opts, opts.index(winner), why, "Router ID")


def _q_default_originate(rng: random.Random) -> dict:
    """What default-information originate needs."""
    HAVE = "It injects a default route into OSPF as an external LSA"
    NOHAVE = "Nothing is advertised until a default route exists or `always` is added"
    others = ["It creates a static default route pointing to the OSPF backbone",
              "It makes the router an ABR",
              "It has no effect in a single-area network"]
    if rng.random() < 0.5:
        q = ("Under `router ospf 1`, `default-information originate` is configured on a "
             "router that already has a default route in its table. What happens?")
        want, why = HAVE, ("With a default route already present, the command advertises it "
                           "as a Type 5 external LSA.")
    else:
        q = ("Under `router ospf 1`, `default-information originate` is configured on a "
             "router with no default route in its table and no `always` keyword. What "
             "happens?")
        want, why = NOHAVE, ("default-information originate only injects a default when one "
                             "already exists in the table; `always` removes that condition.")
    opts = [want] + others
    rng.shuffle(opts)
    return _mc(q, opts, opts.index(want), why, "OSPF default route")


# --------------------------------------------------- ch19: distances and routing
def _q_ad_value(rng: random.Random) -> dict:
    """Which protocol has this administrative distance?"""
    table = {"Connected": 0, "Static": 1, "eBGP": 20, "EIGRP (internal)": 90,
             "OSPF": 110, "IS-IS": 115, "RIP": 120, "iBGP": 200}
    proto = rng.choice(list(table))
    want = str(table[proto])
    others = {str(v) for k, v in table.items() if k != proto}
    pool_ = sorted(others - {want}, key=lambda x: int(x))
    picks = rng.sample(pool_, 3)
    opts = [want] + picks
    rng.shuffle(opts)
    return _mc(f"What is the default administrative distance of {proto}?",
               opts, opts.index(want),
               f"{proto} has AD {table[proto]}. Lower wins, and connected is always 0.",
               "Administrative distance")


def _q_longest_match(rng: random.Random) -> dict:
    """Longest prefix match beats AD."""
    a, b = rng.sample(range(1, 250), 2)
    shorter = f"10.{a}.0.0/16"
    longer = f"10.{a}.{b}.0/24"
    host = f"10.{a}.{b}.{rng.randint(1, 250)}"
    opts = [shorter, longer, "The default route", "Equal-cost load balance between them"]
    rng.shuffle(opts)
    return _mc(f"The table holds {shorter} via OSPF and {longer} via RIP. "
               f"Which route forwards a packet to {host}?",
               opts, opts.index(longer),
               "The longest matching prefix always wins, regardless of administrative "
               "distance. Only prefixes of the same length are compared by AD.",
               "IP routing")


def _q_metric_calc(rng: random.Random) -> dict:
    """OSPF cost from bandwidth."""
    ref = rng.choice([100, 10])
    bw = rng.choice([1, 10, 100, 1000, 10000])
    cost = max(1, ref * 1_000_000 // (bw * 1_000_000)) if ref == 100 else max(1, ref * 1_000_000 // (bw * 1_000_000))
    cost = max(1, round(ref * 1000 / bw))
    opts = sorted({cost, max(1, cost // 2), cost * 2, cost + 1})
    opts = [str(x) for x in opts]
    rng.shuffle(opts)
    q = (f"With `auto-cost reference-bandwidth {ref}` (Mbps), what is the OSPF cost of a "
         f"{bw} Mbps interface?")
    return _mc(q, opts, opts.index(str(cost)),
               f"Cost = reference bandwidth / interface bandwidth = {ref} / {bw * 1000 if bw >= 1 else bw} "
               f"-> {cost}. Anything below 1 is rounded up to 1.",
               "OSPF cost")


def _q_equal_cost(rng: random.Random) -> dict:
    """What happens with equal costs?"""
    n = rng.choice([2, 3, 4])
    opts = [f"All {n} paths are installed and traffic is load-balanced",
            "Only the first path is installed",
            "Only the path with the lowest next-hop IP is installed",
            "OSPF refuses to install any of them"]
    rng.shuffle(opts)
    want = f"All {n} paths are installed and traffic is load-balanced"
    return _mc(f"{n} OSPF routes to the same prefix have identical cost. What does IOS do?",
               opts, opts.index(want),
               "OSPF supports equal-cost multipath: every path with the same cost is "
               "installed, which is what ECMP means on the exam.",
               "OSPF cost")


EXTRA_GENERATORS = [
    _q_nettype_hello, _q_nettype_dr, _q_nettype_adj,
    _q_timer_derive, _q_timer_mismatch,
    _q_dr_priority, _q_dr_zero, _q_dr_sticky,
    _q_nbr_troubleshoot, _q_nbr_state, _q_passive, _q_verification,
    _q_process_shutdown,
    _q_lsa_type, _q_area_rule, _q_igp_compare, _q_classful, _q_spf,
    _q_network_cmd, _q_rid_choice, _q_default_originate,
    _q_ad_value, _q_longest_match, _q_metric_calc, _q_equal_cost,
]
