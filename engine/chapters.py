"""Chapter curriculum: brief -> deep dive -> quiz -> labs.

Structure follows the source book exactly, including sub-headings:

    chapter.summary[]      = the BRIEF layer (one card per top-level section)
    summary[].deep         = the DEEP layer (nested sub-headings, recursively)

Each node in either layer carries:
    heading  — the book's own heading text
    body     — plain-language explanation
    keys     — facts worth memorising
    detail   — finer points, rendered as bullets
    deep     — (optional) child nodes, same shape

A test walks every heading in the source outline and asserts a node exists, so
nothing can be dropped silently.
"""
from __future__ import annotations

CHAPTERS: list[dict] = []


def _node(heading, body, keys=None, detail=None, deep=None):
    n = {"heading": heading, "body": body, "keys": list(keys or []),
         "detail": list(detail or [])}
    if deep:
        n["deep"] = deep
    return n


# ============================================================== CHAPTER 19
CH19_SUMMARY = [
    _node(
        "Comparing Dynamic Routing Protocol Features",
        "Before OSPF makes sense as a protocol, you need the frame it sits in. Every dynamic "
        "routing protocol does the same four jobs, splits into the same two families (inside one "
        "company or between companies), and is compared using the same handful of features — "
        "algorithm, metric, classful or classless, and administrative distance. This section is "
        "that frame.",
        keys=["four routing-protocol functions", "IGP vs EGP", "distance vector vs link-state",
              "metric", "administrative distance"],
        detail=[
            "Four functions: learn routes, advertise routes, choose the best route, converge.",
            "IGPs run inside one autonomous system; EGPs run between them — BGP is the only EGP in use.",
            "OSPF is link-state, uses cost as its metric, is classless, and has AD 110.",
        ],
        deep=[
            _node(
                "Routing Protocol Functions",
                "A router does not forward a packet because a route exists — it forwards because the "
                "routing process put a route in the table. Every IP routing protocol performs the "
                "same four functions to make that happen. Learn them as one list; every question "
                "about 'why does a router need a routing protocol' is answered by this list.",
                keys=["learn", "advertise", "choose best by metric", "converge on change"],
                detail=[
                    "Learn routing information about IP subnets from neighbouring routers.",
                    "Advertise routing information about IP subnets to neighbouring routers.",
                    "If more than one route reaches a subnet, pick the best one by metric.",
                    "When the topology changes, advertise the failure and pick a new best route — "
                    "this is convergence.",
                ]),
            _node(
                "Interior and Exterior Routing Protocols",
                "Routing protocols split into two families by scope. An interior gateway protocol "
                "(IGP) is designed to run inside a single autonomous system (AS) — a network under "
                "one organisation's administrative control. An exterior gateway protocol (EGP) is "
                "designed to run between different autonomous systems. Today BGP is the only EGP "
                "in real use, so 'IGP versus BGP' is the practical version of this distinction.",
                keys=["IGP = inside one AS", "EGP = between ASes", "BGP is the only EGP in use",
                      "AS = one organisation's network under one admin control"],
                detail=[
                    "An AS can be given an AS number (ASN); IANA and the regional registries "
                    "(ARIN, RIPE, AFRINIC and so on) control who gets one.",
                    "'Gateway' survives in these names because routers used to be called gateways.",
                    "Typical design: OSPF or EIGRP inside each AS, BGP between the ASes.",
                ]),
            _node(
                "Comparing IGPs",
                "Once you are choosing an IGP, you are choosing between algorithm families. Three "
                "branches exist: distance vector (Bellman-Ford), advanced distance vector (the old "
                "'balanced hybrid' label), and link-state. Distance vector protocols were invented "
                "first and converged slowly with a real risk of routing loops; link-state protocols "
                "— OSPF and IS-IS — fixed those problems at the cost of more CPU, more memory and "
                "more design work.",
                keys=["distance vector = Bellman-Ford", "advanced distance vector = hybrid",
                      "link-state = OSPF, IS-IS", "link-state costs CPU/memory/planning"],
                detail=[
                    "RIP was the first popular IP distance vector protocol; IGRP came shortly after.",
                    "OSPF and IS-IS solved the slow-convergence and looping problems of distance vector.",
                    "Unless stated otherwise, OSPF in this book means OSPFv2 (IPv4).",
                ],
                deep=[
                    _node(
                        "IGP Routing Protocol Algorithms",
                        "The algorithm decides how a router turns what it learns from neighbours into "
                        "a routing table. Distance vector routers learn only what their neighbours "
                        "tell them ('routing by rumour'), so they can loop. Link-state routers each "
                        "build a complete map and compute their own answer, so they cannot loop on "
                        "that map.",
                        keys=["distance vector: learn from neighbours only",
                              "link-state: build a map, run SPF",
                              "advanced distance vector: EIGRP"],
                        detail=[
                            "Distance vector (Bellman-Ford): periodic full-table advertisements to "
                            "direct neighbours.",
                            "Advanced distance vector (hybrid): EIGRP — neighbour-centric behaviour "
                            "with much faster convergence.",
                            "Link-state: reliable flooding of LSAs so every router holds the same "
                            "database, then Dijkstra SPF per router.",
                        ]),
                    _node(
                        "Metrics",
                        "A metric is the number a protocol uses to compare two routes to the same "
                        "subnet — lower wins. The trap is that each protocol counts something "
                        "different, so 'best' can differ between protocols. RIP counts hops and "
                        "ignores speed, so it happily prefers a one-hop slow serial link over a "
                        "two-hop Gigabit path. OSPF counts the cumulative cost of outgoing "
                        "interfaces, so it prefers the link with the most bandwidth.",
                        keys=["lower metric wins", "RIP = hop count (ignores bandwidth)",
                              "OSPF = cumulative interface cost",
                              "EIGRP = composite (bandwidth + delay)"],
                        detail=[
                            "The classic comparison: a 1544 kbps serial link is one RIP hop but a "
                            "much worse path than two Gigabit links.",
                            "The `bandwidth` interface command does not change the actual link "
                            "speed — it changes what the routing protocol believes, which is what "
                            "the metric is computed from.",
                            "IGP metric comparison (Table 19-2): RIP hops, EIGRP composite, "
                            "OSPF cost.",
                        ]),
                    _node(
                        "Other IGP Comparisons",
                        "Beyond the algorithm and the metric, a few practical features separate the "
                        "IGPs. The two that get tested are classless-versus-classful and how the "
                        "protocol sends its updates. RIPv1 and IGRP are classful: they do not send "
                        "subnet masks, so they cannot carry VLSM. RIPv2, EIGRP, OSPF and IS-IS are "
                        "classless. The newer protocols also use IP multicast instead of broadcast.",
                        keys=["RIPv1 and IGRP are classful",
                              "RIPv2, EIGRP, OSPF, IS-IS are classless",
                              "classful cannot carry VLSM or manual summarisation",
                              "newer IGPs use multicast, not broadcast"],
                        detail=[
                            "Classless protocols include the mask in the message, enabling VLSM and "
                            "manual route summarisation.",
                            "Multicast destinations (224.0.0.5 and 224.0.0.6 for OSPF) are more "
                            "efficient than broadcast and disturb non-routing hosts less.",
                        ]),
                ]),
            _node(
                "Administrative Distance",
                "Administrative distance (AD) answers a question the metric cannot: when two "
                "*different* routing sources offer a route to the same subnet, which one wins? AD "
                "is a trust ranking from 0 to 255 where lower is more trusted. Within one protocol "
                "the metric decides; between protocols the AD decides first, and the metric only "
                "matters inside the winning protocol.",
                keys=["lower AD is more trusted", "connected 0", "static 1", "eBGP 20", "EIGRP 90",
                      "IGRP 100", "OSPF 110", "IS-IS 115", "RIP 120", "EIGRP external 170",
                      "iBGP 200", "DHCP default route 254", "255 = never used"],
                detail=[
                    "`show ip route` prints AD as the first number inside the brackets and the "
                    "metric as the second: [110/2] means AD 110, metric 2.",
                    "You can set a static route's AD: `ip route 10.1.3.0 255.255.255.0 10.1.130.253 "
                    "210` makes it a backup, used only when a routing protocol has no route.",
                    "Floating static routes work exactly this way: a static with a high AD sits "
                    "unused until the primary route disappears.",
                ]),
        ]),
    _node(
        "OSPF Concepts and Operation",
        "This is the heart of chapter 19: what OSPF actually does. Each router floods small "
        "descriptions of the network (LSAs) into a shared database (the LSDB), every router ends "
        "up with an identical map, and then each router independently runs Dijkstra's SPF "
        "algorithm over that map to work out its own best routes. Neighbours are the mechanism "
        "that makes flooding possible, so the section also covers how neighbours form, how "
        "databases are exchanged, and why Ethernet links elect a designated router.",
        keys=["LSAs -> LSDB -> SPF -> routing table", "neighbour states",
              "DR/BDR on Ethernet", "cost = sum of outgoing interface costs"],
        detail=[
            "Flooding makes the databases identical; SPF turns that database into routes.",
            "The metric for an OSPF route is the sum of the OSPF cost of every outgoing interface "
            "along the path.",
            "On Ethernet, neighbours reach FULL only with the DR and BDR; DROthers stay 2-WAY "
            "with each other.",
        ],
        deep=[
            _node(
                "OSPF Overview",
                "OSPF is a link-state IGP. Rather than neighbours telling each other whole routing "
                "tables, every router describes its own links, those descriptions are flooded "
                "everywhere, and each router calculates routes from the resulting map. That is why "
                "OSPF never 'routes by rumour' — a router only trusts its own calculation over a "
                "database it can verify is identical to everyone else's.",
                keys=["link-state IGP", "flood then calculate", "no hop-count limit"],
                detail=[
                    "Three phases: become neighbours, exchange and flood LSAs, run SPF to build "
                    "routes.",
                    "Because every router has the same LSDB, SPF is computed independently on each "
                    "router — which is what makes convergence predictable.",
                ]),
            _node(
                "Topology Information and LSAs",
                "A link-state protocol has to tell everyone almost everything. Each LSA is a small "
                "data structure describing one piece of topology — a router and its links, or a "
                "network segment and the routers attached to it. The link-state database (LSDB) is "
                "simply the collection of all the LSAs that router knows. Flooding is what makes "
                "every router's LSDB identical.",
                keys=["LSA = one piece of topology", "LSDB = all LSAs a router knows",
                      "flooding makes LSDBs identical", "LSA aging timer 30 minutes"],
                detail=[
                    "Routers ask 'do you already have this LSA?' before forwarding it, so LSAs do "
                    "not circulate forever.",
                    "An LSA is reflooded when the topology changes and again when its age timer "
                    "expires (default 30 minutes).",
                ]),
            _node(
                "Applying Dijkstra SPF Math to Find the Best Routes",
                "An identical LSDB still contains no routes — it contains a map. To turn the map "
                "into routes each router runs Dijkstra's shortest path first algorithm, rooted at "
                "itself. You do not need the maths, but you do need to predict the answer: OSPF's "
                "metric for a route is the sum of the interface costs of every outgoing interface "
                "along it, and the lowest total wins.",
                keys=["SPF = Dijkstra, rooted at this router",
                      "route metric = sum of outgoing interface costs", "lowest total wins"],
                detail=[
                    "Worked example (Table 19-6): three candidate paths cost 200, 100 and 125 — SPF "
                    "installs the 100 path.",
                    "Anyone with a diagram, the per-interface costs and a pencil can predict what "
                    "SPF will choose; that is the exam skill.",
                ]),
            _node(
                "Becoming OSPF Neighbors",
                "Before a router can exchange a database it has to find someone to exchange it "
                "with. Neighbours are discovered by sending Hello packets to the multicast address "
                "224.0.0.5 (all OSPF routers). Two routers that agree on the parameters in their "
                "Hellos form a neighbour relationship, and Hellos continue for as long as the "
                "relationship lasts — which is also how a failure is detected.",
                keys=["Hello to 224.0.0.5", "IP protocol 89", "neighbour discovery is dynamic",
                      "failed neighbour triggers reflood and SPF"],
                detail=[
                    "Neighbour relationships let OSPF notice a dead neighbour and recalculate.",
                    "New routers are discovered automatically — no reconfiguration of existing "
                    "routers is needed.",
                ],
                deep=[
                    _node(
                        "The Basics of OSPF Neighbors",
                        "Hellos are small periodic packets. On broadcast and point-to-point links "
                        "the hello interval is 10 seconds and the dead interval is 40 seconds — "
                        "dead is always four times hello. If four Hellos go missing the neighbour "
                        "is declared dead, the LSAs affected by that link are reflooded and SPF "
                        "runs again.",
                        keys=["hello 10s / dead 40s on broadcast and point-to-point",
                              "dead interval = 4 x hello", "224.0.0.5 = all OSPF routers",
                              "224.0.0.6 = all OSPF DRs"],
                        detail=[
                            "The Hello carries the router ID, area, hello/dead timers and the list "
                            "of neighbours already seen — mismatches prevent adjacency.",
                        ]),
                    _node(
                        "Meeting Neighbors and Learning Their Router ID",
                        "Neighbour formation is a sequence of states, not a single event. Two routers "
                        "first reach INIT (I hear you), then 2-WAY (you hear me hearing you). 2-WAY "
                        "is the important milestone: it means the router is available to exchange "
                        "its database. On Ethernet, whether you stay at 2-WAY or progress to FULL "
                        "depends on whether you are the DR or BDR.",
                        keys=["INIT: one-way hello seen", "2-WAY: both directions confirmed",
                              "2-WAY means ready to exchange databases",
                              "FULL = databases exchanged"],
                        detail=[
                            "Each router keeps a state variable per neighbour, which is what "
                            "`show ip ospf neighbor` displays.",
                            "Table 19-5: a 2-WAY neighbour is a neighbour; a FULL neighbour is an "
                            "adjacent neighbour. The two words are not interchangeable.",
                        ]),
                ]),
            _node(
                "Exchanging the LSDB Between Neighbors",
                "Once routers reach 2-WAY they are ready to swap databases. They do not dump the "
                "whole database at each other. They first send each other a summarised list of "
                "what they hold (Database Description packets), compare lists, and then request "
                "only the missing entries. When the last missing LSA has been received the "
                "neighbours are in the FULL state.",
                keys=["DD packets = LSA checklist", "then request only what is missing",
                      "FULL = databases synchronised"],
                detail=[
                    "Intermediate states are EXSTART, EXCHANGE and LOADING.",
                    "EXSTART failing usually means an MTU mismatch — the classic 'stuck in EXSTART' "
                    "symptom.",
                ],
                deep=[
                    _node(
                        "Fully Exchanging LSAs with Neighbors",
                        "The database exchange is a three-step conversation: send a list of LSA "
                        "headers, compare, request what you lack. This is why an OSPF adjacency "
                        "reaches FULL quickly on a healthy link but can sit in EXCHANGE for ever "
                        "when the two sides disagree on something structural like MTU.",
                        keys=["Database Description -> Link State Request -> Link State Update",
                              "FULL means the LSDBs match"],
                        detail=[
                            "ExStart: master/slave and initial sequence numbers are negotiated.",
                            "Exchange: the LSA heading lists are swapped.",
                            "Loading: missing LSAs are requested with LSR and delivered with LSU, "
                            "then both sides go FULL.",
                        ]),
                    _node(
                        "Maintaining Neighbors and the LSDB",
                        "Reaching FULL is not the end. Three small tasks keep the relationship "
                        "healthy: keep sending Hellos so the dead timer never expires, flood any "
                        "changed LSA immediately, and reflood unchanged LSAs when their age timer "
                        "expires.",
                        keys=["keep sending Hellos", "flood changed LSAs at once",
                              "reflood unchanged LSAs every 30 minutes"],
                        detail=[
                            "Silence for the dead interval means the neighbour is declared dead.",
                            "LSA ageing defaults to 30 minutes, which is separate from the Hello "
                            "and dead timers.",
                        ]),
                ]),
            _node(
                "Using Designated Routers on Ethernet Links",
                "On an Ethernet LAN, flooding between every pair of routers would be a mesh of "
                "adjacencies. OSPF avoids that by electing a designated router (DR) and a backup "
                "designated router (BDR) per broadcast segment. Everyone sends to the DR and BDR; "
                "the DR distributes to everyone. DR/BDR election is chapter 21's topic, but the "
                "concept starts here because it explains why not every neighbour is FULL.",
                keys=["DR and BDR elected per broadcast segment",
                      "DR sends one set of updates to all",
                      "DROthers stay 2-WAY with each other", "224.0.0.6 = all OSPF DRs"],
                detail=[
                    "The DR originates the network LSA for that segment.",
                    "Because DROthers never exchange databases directly, `show ip ospf neighbor` on "
                    "a DROther normally lists neighbours stuck at 2-WAY — that is healthy, not a "
                    "fault.",
                ],
                deep=[
                    _node(
                        "BDR",
                        "The backup designated router listens to everything the DR does and keeps a "
                        "complete picture, so that if the DR fails the BDR can take over without a "
                        "new election and without re-flooding the segment from scratch.",
                        keys=["BDR is fully adjacent with all routers on the segment",
                              "takes over if the DR fails"],
                        detail=[
                            "Every router on the segment is fully adjacent with both the DR and "
                            "the BDR.",
                        ]),
                    _node(
                        "Designated Router",
                        "The DR is the segment's hub. It collects LSAs from the routers on the link "
                        "and re-advertises them, and it originates the network LSA that represents "
                        "the segment itself. It is fully adjacent with every router on the link, "
                        "so the segment needs one adjacency per neighbour rather than the N-squared "
                        "mesh.",
                        keys=["DR = flooding hub for the segment",
                              "originates the network LSA",
                              "fully adjacent with every router on the segment"],
                        detail=[
                            "Routers send to 224.0.0.5 (all SPF routers) and 224.0.0.6 (all DRs).",
                            "Because only the DR generates the network LSA, the segment appears "
                            "exactly once in every LSDB.",
                        ]),
                    _node(
                        "Database Exchange Flows",
                        "Put together, the flow on an Ethernet segment is: Hellos discover "
                        "neighbours, a DR/BDR is elected, each router forms a full adjacency with "
                        "the DR and BDR, and only the DR re-advertises the segment's LSAs. Two "
                        "DROthers on the same link deliberately stop at 2-WAY.",
                        keys=["DROther <-> DR: FULL", "DROther <-> BDR: FULL",
                              "DROther <-> DROther: 2-WAY"],
                        detail=[
                            "This is why an Ethernet segment with five routers shows each router "
                            "with two FULL neighbours and the rest at 2-WAY.",
                        ]),
                ]),
            _node(
                "Calculating the Best Routes with SPF",
                "SPF computes every possible path from the router to a subnet, sums the outgoing "
                "interface costs on each path, and installs the lowest total. Two paths with the "
                "same total are both installed — equal-cost multipath. The exam skill is being "
                "able to add up the costs along each candidate path and predict the winner.",
                keys=["metric = sum of outgoing interface costs", "lowest total wins",
                      "equal totals = equal-cost multipath"],
                detail=[
                    "A path's cost depends on the direction of travel: only the interfaces the "
                    "packet leaves count.",
                    "Default cost is reference bandwidth divided by interface bandwidth: a 100 Mbps "
                    "reference, so anything 100 Mbps or faster has cost 1.",
                ]),
        ]),
    _node(
        "OSPF Areas and LSAs",
        "A single flat OSPF domain does not scale: every router holds every LSA and reruns SPF "
        "for every change. Areas fix that by splitting one large database into several smaller "
        "ones. SPF only processes detailed topology inside your own area; other areas are "
        "represented by brief summary LSAs. Three LSA types do almost all of this work: router "
        "LSAs, network LSAs and summary LSAs.",
        keys=["areas shrink the LSDB", "area 0 = backbone",
              "ABR joins an area to the backbone",
              "LSA type 1 router, type 2 network, type 3 summary"],
        detail=[
            "Splitting 1000 routers into 100 areas means each router runs SPF over about 10 "
            "routers instead of 1000.",
            "Every area must connect to the backbone (area 0) directly or through a virtual link.",
            "Routers still learn every subnet — summary LSAs carry subnet IDs and masks, just not "
            "detailed topology.",
        ],
        deep=[
            _node(
                "OSPF Areas",
                "An area is a set of routers and links that shares the same detailed LSDB and does "
                "not share that detail with other areas. Each link belongs to exactly one area. "
                "Area 0 is the backbone; every other area must attach to it through an area border "
                "router (ABR).",
                keys=["one link = one area", "area 0 is the backbone",
                      "ABR: interfaces in area 0 and at least one other area",
                      "backbone router: any router with an interface in area 0",
                      "internal router: all interfaces in one non-backbone area"],
                detail=[
                    "Table 19-7 gives the design vocabulary: ABR, backbone router, internal router "
                    "and area.",
                    "There is no fixed rule for when to use areas — it depends on SPF load, router "
                    "count and stability.",
                ]),
            _node(
                "How Areas Reduce SPF Calculation Time",
                "The mechanism is simple arithmetic. Instead of one LSDB describing the whole "
                "network, each area has an LSDB describing only its own routers and links. SPF then "
                "runs over a much smaller graph, so it completes faster and a flap in one area "
                "does not force a recalculation in every other area.",
                keys=["smaller LSDB = faster SPF",
                      "a flap is contained inside its area",
                      "other areas are summary entries, not topology"],
                detail=[
                    "An ABR keeps a separate LSDB per area, plus summary information for the rest.",
                    "Containing change is the real benefit as networks grow — stability, not just "
                    "raw CPU.",
                ]),
            _node(
                "(OSPFv2) Link-State Advertisements",
                "Three LSA types cover almost everything in a two-level design. Type 1 (router LSA) "
                "is generated by every router and describes its own interfaces and neighbours. Type "
                "2 (network LSA) is generated by the DR on a broadcast segment and represents that "
                "segment. Type 3 (summary LSA) is generated by an ABR and advertises a subnet from "
                "one area into another — a subnet ID and mask, not topology.",
                keys=["type 1 router LSA — one per router",
                      "type 2 network LSA — one per DR segment",
                      "type 3 summary LSA — one per subnet in another area, from the ABR"],
                detail=[
                    "Router LSAs build the intra-area topology; network LSAs complete it by "
                    "representing multi-access segments.",
                    "Summary LSAs are how a router in area 1 learns a subnet that lives in area 2 "
                    "without learning area 2's topology.",
                ],
                deep=[
                    _node(
                        "Router LSAs Build Most of the Intra-Area Topology",
                        "Every router in an area floods exactly one router LSA describing itself: "
                        "its router ID, its interfaces and, for each interface, which neighbours "
                        "sit on it. Collect all the router LSAs in an area and you have enough "
                        "information to draw most of that area's topology map.",
                        keys=["one router LSA per router per area",
                              "lists interfaces and their neighbours",
                              "enough to build most of the area's map"],
                        detail=[
                            "Router LSAs point at network LSAs where a broadcast segment exists, "
                            "which is how SPF stitches the two types together.",
                        ]),
                    _node(
                        "Network LSAs Complete the Intra-Area Topology",
                        "A router LSA can say 'R2 connects to this segment', but on a LAN the "
                        "segment itself needs representing, and the router LSA alone cannot say "
                        "which other routers share it. The DR generates a network LSA listing every "
                        "router on the segment, which completes the picture.",
                        keys=["generated by the DR of the segment",
                              "lists all routers on the segment",
                              "one per broadcast segment, not per router"],
                        detail=[
                            "A point-to-point link needs no network LSA — there is no DR and only "
                            "two routers.",
                            "The book's example: one LAN plus two Ethernet WANs produce three "
                            "network LSAs in area 0.",
                        ]),
                ]),
        ]),
    _node(
        "Chapter Review",
        "The book closes each chapter with a review step — the key topics list, the key terms, and "
        "the instruction to re-answer the 'Do I Know This Already?' questions. Treat this as the "
        "checklist for whether you actually own chapter 19: if you cannot explain each key topic "
        "from memory, you have not finished it.",
        keys=["review key topics", "review key terms", "re-answer the DIKTA questions"],
        detail=[
            "Chapter 19's key topics: the four routing protocol functions, IGP/EGP definitions, "
            "IGP types, the IGP metric table, the 2-WAY state facts, the neighbour state table, "
            "and how OSPF calculates a route's cost.",
        ]),
]


# ============================================================== CHAPTER 20
CH20_SUMMARY = [
    _node(
        "Implementing Single-Area OSPFv2",
        "Chapter 19 explained what OSPF does; chapter 20 is about making it do it. Configuration "
        "comes down to two things: start a process with `router ospf <process-id>`, then tell "
        "that process which interfaces belong to which area. Everything after that is "
        "verification — proving the adjacencies formed and the right routes appeared.",
        keys=["`router ospf process-id`", "`network net wildcard area area-id`",
              "process-id is locally significant (1-65535)",
              "verify with neighbour and route output"],
        detail=[
            "The process ID does not have to match between routers.",
            "A network command both enables OSPF on matching interfaces and assigns them to an "
            "area.",
        ],
        deep=[
            _node(
                "OSPF Single-Area Configuration",
                "Two commands enable OSPF on a router: `router ospf 1` enters OSPF configuration "
                "mode, and one or more `network` commands select which interfaces join which area. "
                "The process ID distinguishes OSPF processes on this router only — it is not a "
                "domain-wide number and neighbours do not need to agree on it.",
                keys=["`router ospf <1-65535>`", "one or more `network` commands",
                      "process ID is locally significant"],
                detail=[
                    "`network 10.1.13.0 0.0.0.255 area 0` enables OSPF on any interface whose IP "
                    "falls inside that range and puts it in area 0.",
                    "The book's sample network gives R1 two subinterfaces (ROAS), so a single "
                    "network statement can cover several subinterfaces at once.",
                ]),
            _node(
                "Wildcard Matching with the network Command",
                "The second parameter of the network command is a wildcard mask, not a subnet "
                "mask. A 0 bit means 'must match', a 1 bit means 'ignore'. That is why "
                "0.0.0.255 matches a /24 and 0.0.0.0 matches exactly one address. Getting this "
                "backwards is the single most common OSPF configuration error.",
                keys=["wildcard: 0 = must match, 1 = ignore", "0.0.0.0 matches one address",
                      "0.0.0.255 matches a /24", "255.255.255.255 matches everything"],
                detail=[
                    "Table 20-2 compares the results of five different network commands on the "
                    "same router — reading it is the fastest way to internalise wildcard logic.",
                    "OSPF uses the same wildcard logic as IOS ACLs.",
                    "A per-interface alternative exists (`ip ospf 1 area 0` under the interface) "
                    "which avoids wildcard maths entirely — see 'OSPF Interface Configuration "
                    "Example'.",
                ]),
            _node(
                "Verifying OSPF Operation",
                "Verification follows the order in which OSPF itself works: configuration exists, "
                "interfaces are enabled, neighbours form, LSAs flood, SPF runs, routes appear. "
                "Start with `show ip ospf neighbor` — if the neighbour list is wrong, nothing "
                "further down the chain can be right.",
                keys=["`show ip ospf neighbor` first", "`show ip ospf interface brief`",
                      "`show ip route ospf`", "`show ip protocols`"],
                detail=[
                    "Neighbour states decoded: FULL/ - means no DR/BDR (point-to-point), FULL/DR "
                    "means the neighbour is the DR, FULL/BDR means it is the backup, FULL/DROTHER "
                    "means neither, and 2WAY/DROTHER is the normal DROther-to-DROther state.",
                    "`show ip ospf interface brief` is the quickest way to see which interfaces "
                    "actually got OSPF and in which area.",
                ]),
            _node(
                "Verifying OSPF Configuration",
                "When adjacencies look wrong, prove what was actually configured. With enable "
                "access use `show running-config`; without it use `show ip protocols`, which "
                "rebuilds the OSPF settings — including the networks being advertised — from the "
                "running process.",
                keys=["`show running-config` with enable access",
                      "`show ip protocols` without enable access",
                      "`show ip ospf interface [brief]` shows per-interface area"],
                detail=[
                    "'Routing for Networks:' in `show ip protocols` closely mirrors the configured "
                    "network statements.",
                    "Exam simlets often restrict you to user mode, which is exactly why "
                    "`show ip protocols` matters.",
                ]),
            _node(
                "Configuring the OSPF Router ID",
                "Every OSPF router needs a unique 32-bit ID, written as a dotted quad. It is chosen "
                "once, when the process starts, by a fixed three-step rule — and uniqueness is one "
                "of the requirements for forming an adjacency, so duplicates break everything.",
                keys=["1. explicit `router-id` wins",
                      "2. else highest IP on an up loopback",
                      "3. else highest IP on any other up interface",
                      "first match wins — the search stops there"],
                detail=[
                    "The rule is applied at process start; a new router-id needs the OSPF process "
                    "restarted (or `clear ip ospf process`) to take effect.",
                    "`show ip ospf` prints the RID on its first line: `Routing Process \"ospf 1\" "
                    "with ID 1.1.1.1`.",
                ]),
        ]),
    _node(
        "Implementing Multiarea OSPF",
        "Multi-area OSPF needs exactly one extra idea beyond single-area: the area number at the "
        "end of each network statement. Put some interfaces in area 0 and others in a different "
        "area and that router becomes an area border router. The exam blueprint only mentions "
        "single-area, but the configuration difference is one number per command.",
        keys=["area number is the last parameter of the network command",
              "a router with interfaces in area 0 and another area is an ABR",
              "inter-area routes show as O IA"],
        detail=[
            "The book's example puts R1's G0/0.1 and G0/0.2 and the R2/R3 links in area 0, the "
            "R1-to-R2 and R1-to-R3 links in area 23, and the R4-facing links in area 4.",
            "An ABR must have at least one interface in area 0; that is a requirement, not a "
            "convention.",
        ],
        deep=[
            _node(
                "OSPF Interface Configuration Example",
                "The modern alternative to `network` commands is to enable OSPF on each interface "
                "directly with `ip ospf <process-id> area <area-id>`. This is unambiguous — the "
                "interface is either in the area you typed or it is not — and it removes all "
                "wildcard arithmetic. Migration usually removes the old network command first, "
                "which briefly drops the adjacencies, then adds the per-interface commands one at "
                "a time.",
                keys=["`ip ospf 1 area 0` under the interface", "no wildcard maths needed",
                      "removing the network command clears OSPF from all matched interfaces"],
                detail=[
                    "The book's migration log shows `%OSPF-5-ADJCHG ... from LOADING to FULL` as "
                    "each interface is re-enabled — proof the adjacency came back.",
                    "Both styles produce the same result; do not mix them by accident.",
                ]),
            _node(
                "Verifying OSPF Interface Configuration",
                "After a per-interface configuration the verification commands still work, but the "
                "output changes shape. `show ip protocols` no longer lists 'Routing for Networks:' "
                "entries (there are no network commands), and `show ip ospf interface` reports "
                "whether OSPF was attached via a network statement or an interface subcommand.",
                keys=["no 'Routing for Networks' block with interface config",
                      "`show ip ospf interface` shows how OSPF was attached",
                      "`show ip ospf interface brief` lists area per interface"],
                detail=[
                    "`show ip protocols` with interface config still shows the OSPF process, its "
                    "RID and its distance — just not the network list.",
                ]),
        ]),
    _node(
        "Additional OSPFv2 Features",
        "Three further features round out the chapter: passive interfaces (stop sending Hellos "
        "where nobody is listening, without removing the subnet from OSPF), default routes "
        "(inject a default into the domain from one edge router), and cost (the metric OSPF uses, "
        "and how to change it deliberately).",
        keys=["passive-interface", "default-information originate", "ip ospf cost",
              "auto-cost reference-bandwidth"],
        detail=[
            "These are the three knobs most OSPF troubleshooting questions revolve around.",
        ],
        deep=[
            _node(
                "OSPF Passive Interfaces",
                "Once OSPF is enabled on an interface the router keeps sending Hellos out of it "
                "looking for neighbours. On a link with no other routers — a loopback, or a LAN "
                "with only hosts — that is wasted effort and unnecessary overhead. A passive "
                "interface stops Hellos and adjacency attempts while keeping the interface's "
                "subnet in OSPF.",
                keys=["`passive-interface <intf>`",
                      "`passive-interface default` plus `no passive-interface <intf>`",
                      "subnet stays advertised", "Hellos stop"],
                detail=[
                    "Choosing the style is arithmetic: with 20 interfaces where 18 are passive, "
                    "`passive-interface default` plus two `no` statements is shorter.",
                    "Verification is awkward by design — `show ip ospf interface` is where you "
                    "confirm passive state.",
                ]),
            _node(
                "OSPF Default Routes",
                "Inside an enterprise, routers need specific routes for internal subnets and one "
                "default route for everything else. `default-information originate` on the edge "
                "router injects a default into OSPF, and every other router installs it as O*E2.",
                keys=["`default-information originate`",
                      "requires a local default route to exist",
                      "`always` injects even without one", "learners show the route as O*E2"],
                detail=[
                    "Design goal: specific routes inside, a single default out to the ISP.",
                    "`default-information originate always` advertises regardless of whether the "
                    "router's own default is working — useful, but it can black-hole traffic if "
                    "the ISP link is down.",
                ]),
            _node(
                "OSPF Metrics (Cost)",
                "OSPF compares paths by cost, and cost is computed per interface from its "
                "bandwidth: reference bandwidth divided by interface bandwidth, minimum 1. With "
                "the default 100 Mbps reference, every interface from Fast Ethernet upwards "
                "scores 1, so OSPF cannot tell a Fast Ethernet from a 100 Gigabit link. That is "
                "why engineers either set cost directly or raise the reference bandwidth.",
                keys=["cost = reference bandwidth / interface bandwidth",
                      "default reference 100 Mbps",
                      "anything at or above 100 Mbps defaults to cost 1",
                      "route cost = sum of outgoing interface costs"],
                detail=[
                    "Table 20-3: Serial 1544 kbps = 64, Ethernet 10 Mbps = 10, Fast Ethernet and "
                    "above = 1.",
                    "The interface `bandwidth` value is a label used by the metric — it does not "
                    "change actual link speed.",
                ],
                deep=[
                    _node(
                        "Setting the Cost Directly",
                        "`ip ospf cost <value>` on the interface overrides the computed value "
                        "entirely. This is the most explicit and predictable way to steer traffic: "
                        "set a high cost on a link you do not want used, and OSPF routes around it.",
                        keys=["`ip ospf cost <1-65535>` per interface",
                              "overrides the bandwidth calculation",
                              "higher cost = less preferred"],
                        detail=[
                            "Because the metric is the sum of outgoing interface costs, changing "
                            "one interface changes every route that leaves through it.",
                        ]),
                    _node(
                        "Setting the Cost Based on Interface and Reference Bandwidth",
                        "The alternative is to fix the formula rather than each interface: raise "
                        "`auto-cost reference-bandwidth` so that faster links finally score "
                        "differently. At the default 100 Mbps a Gigabit link and a 100 Gigabit link "
                        "both cost 1; at 10000 Mbps (10 Gbps) they separate properly.",
                        keys=["`auto-cost reference-bandwidth <mbps>` under `router ospf`",
                              "must match on every router or metrics disagree",
                              "raises the ceiling so fast links differ"],
                        detail=[
                            "A mismatch in reference bandwidth between routers produces "
                            "inconsistent metrics — a subtle fault to watch for.",
                            "Setting cost directly suits a few links; changing the reference "
                            "bandwidth suits a network that has outgrown 100 Mbps everywhere.",
                        ]),
                ]),
        ]),
    _node(
        "Chapter Review",
        "Chapter 20's review turns on configuration and verification: can you write the network "
        "commands from a diagram, read a neighbour table, explain how a RID is chosen, and "
        "predict which path OSPF will pick from a set of costs.",
        keys=["network commands and wildcards", "verification output",
              "RID selection order", "cost calculation"],
        detail=[
            "If you can do those four things on paper, the chapter's command references are just "
            "confirmation.",
        ]),
]


# ============================================================== CHAPTER 21
CH21_SUMMARY = [
    _node(
        "OSPF Network Types",
        "OSPF behaves differently on different kinds of link, and the switch that changes the "
        "behaviour is the per-interface OSPF network type. Two types matter for the CCNA: "
        "broadcast (the Ethernet default, which elects a DR and BDR) and point-to-point (serial "
        "and other two-device links, which elect nothing). Both discover neighbours dynamically; "
        "only broadcast uses a DR/BDR.",
        keys=["network type is per interface",
              "broadcast = Ethernet default, elects DR/BDR",
              "point-to-point = no DR/BDR", "both discover neighbours with Hellos"],
        detail=[
            "Table 21-2 is the whole comparison: broadcast discovers neighbours and uses DR/BDR; "
            "point-to-point discovers neighbours and does not.",
            "A mismatch of network types between two ends is a classic fault — see the last "
            "section of the chapter.",
        ],
        deep=[
            _node(
                "The OSPF Broadcast Network Type",
                "Broadcast is what OSPF assumes on every Ethernet interface. On a broadcast "
                "segment each router sends Hellos to 224.0.0.5, elects a DR and BDR for the "
                "segment, and forms a full adjacency with those two. Routers that end up as "
                "neither DR nor BDR are DROthers, and DROthers deliberately stop at 2-WAY with "
                "each other.",
                keys=["Ethernet default", "Hellos to 224.0.0.5",
                      "elect DR and BDR per segment", "DROther to DROther stays 2-WAY"],
                detail=[
                    "On an interface with no other OSPF routers (say a stub LAN) the local router "
                    "becomes DR simply because it is the only candidate.",
                    "`show ip ospf neighbor` lists `FULL/DR` or `FULL/BDR` for the two special "
                    "roles and `2WAY/DROTHER` between ordinary routers.",
                ],
                deep=[
                    _node(
                        "Verifying Operations with Network Type Broadcast",
                        "Verification centres on two commands. `show ip ospf interface` prints the "
                        "network type, the DR/BDR identity, the priority, the timers and — most "
                        "usefully — the neighbour count versus the adjacent neighbour count. "
                        "`show ip ospf neighbor` shows the per-neighbour state and role.",
                        keys=["`show ip ospf interface` shows type, DR/BDR, priority, timers",
                              "Neighbor Count versus Adjacent neighbor count",
                              "`show ip ospf neighbor` shows role per neighbour"],
                        detail=[
                            "On a DROther, 'Neighbor Count is 3, Adjacent neighbor count is 2' is "
                            "the signature of a healthy broadcast segment.",
                        ]),
                    _node(
                        "BDR",
                        "The backup designated router is fully adjacent with every router on the "
                        "segment and receives all the same updates as the DR, so it can take over "
                        "instantly if the DR fails. It exists so recovery does not require a new "
                        "election and a full re-flood.",
                        keys=["fully adjacent with every router on the segment",
                              "receives the same updates as the DR",
                              "takes over if the DR fails"],
                        detail=[
                            "Election order is highest priority, then highest router ID — the "
                            "same rule picks both DR and BDR.",
                        ]),
                    _node(
                        "DROther",
                        "A DROther is any router on the segment that is neither DR nor BDR. It "
                        "forms FULL adjacencies with the DR and the BDR but stays at 2-WAY with "
                        "other DROthers, because those pairs never need to exchange databases "
                        "directly.",
                        keys=["neither DR nor BDR", "FULL with DR and BDR only",
                              "2-WAY with other DROthers"],
                        detail=[
                            "Seeing 2WAY/DROTHER in `show ip ospf neighbor` on a multi-router "
                            "Ethernet segment is normal, not a fault. This is the most commonly "
                            "misdiagnosed OSPF output.",
                        ]),
                ]),
            _node(
                "Configuring to Influence the DR/BDR Election",
                "The DR is chosen by highest OSPF interface priority (0-255, default 1), with the "
                "highest router ID breaking ties. Priority 0 means 'never elect me'. The election "
                "is not preemptive: a router that comes up later with a higher priority does not "
                "take the DR role away from an existing DR — you have to force a new election.",
                keys=["highest `ip ospf priority` wins", "default priority 1",
                      "priority 0 = never DR or BDR", "tie broken by highest router ID",
                      "not preemptive"],
                detail=[
                    "`ip ospf priority 99` on an interface raises that router's chance of winning "
                    "on that segment.",
                    "Forcing a fresh election means clearing the OSPF process or bouncing the "
                    "segment, exactly as the book demonstrates by failing the LAN switch.",
                ]),
            _node(
                "The OSPF Point-to-Point Network Type",
                "Some links have exactly two devices and do not support data-link broadcasts — "
                "classic serial links running HDLC or PPP. On those, a DR/BDR adds a step for no "
                "benefit, so the point-to-point network type turns the election off entirely. "
                "`ip ospf network point-to-point` is the command; the neighbour then shows "
                "`FULL/ -` with no DR role.",
                keys=["`ip ospf network point-to-point`", "no DR/BDR elected",
                      "neighbour shows FULL/ -", "suits serial/HDLC/PPP links"],
                detail=[
                    "'FULL/ -' in `show ip ospf neighbor` means the link does not use DR/BDR — "
                    "the dash is not an error.",
                    "Only two devices exist on such a link, so full-mesh flooding is impossible "
                    "and there is nothing for a DR to optimise.",
                ]),
        ]),
    _node(
        "OSPF Neighbor Relationships",
        "Everything OSPF does depends on two routers becoming neighbours, and there is a fixed "
        "list of requirements both must satisfy. The chapter splits failures into two very "
        "different groups: problems that PREVENT the adjacency (the neighbour never appears), and "
        "problems that ALLOW the adjacency but prevent routes (the neighbour shows FULL, yet the "
        "routing table stays empty). Knowing which group a symptom belongs to is the diagnostic "
        "skill.",
        keys=["a fixed list of neighbour requirements",
              "prevent adjacency: area, RID, timers, shutdown",
              "allow adjacency but prevent routes: MTU, network type"],
        detail=[
            "Table 21-3 lists every requirement and whether a mistake prevents the adjacency or "
            "just the routes.",
            "Table 21-4 pairs each requirement with the show command that diagnoses it.",
        ],
        deep=[
            _node(
                "OSPF Neighbor Requirements",
                "Eight conditions must hold before two routers become adjacent: interfaces up/up, "
                "no ACL filtering OSPF, same subnet, matching authentication, matching hello/dead "
                "timers, unique router IDs, same area, and the OSPF process not shut down. Two "
                "more affect routes: matching MTU and matching network type.",
                keys=["interfaces up/up", "same subnet", "same area", "unique router IDs",
                      "matching hello/dead timers", "process not shut down",
                      "no ACL filtering", "matching authentication", "matching MTU",
                      "matching network type"],
                detail=[
                    "Diagnostic pairings from Table 21-4: timers -> `show ip ospf interface`; "
                    "area -> `show ip ospf interface brief`; router IDs -> `show ip ospf`; "
                    "shutdown -> `show ip ospf` and `show ip ospf interface`; authentication -> "
                    "`show ip ospf interface`.",
                    "MTU and network-type mismatches do NOT stop the neighbour appearing — they "
                    "stop routes appearing. That asymmetry is the whole point of the last section.",
                ]),
            _node(
                "Issues That Prevent Neighbor Adjacencies",
                "These faults keep the neighbour from ever reaching FULL. The three the book walks "
                "through — area mismatch, duplicate router ID and timer mismatch — plus shutting "
                "down the process share a signature: the neighbour does not appear (or sits in a "
                "pre-FULL state) and no routes are learned.",
                keys=["symptom: neighbour missing or not FULL",
                      "check area, RID, timers, process state in that order"],
                detail=[
                    "Area mismatch: `show ip ospf interface brief` lists area per interface — a "
                    "wrong number stands out immediately.",
                    "Duplicate RID: `show ip ospf` shows the RID on its first line; the log "
                    "carries `%OSPF-4-DUP_RTRID_NBR`.",
                    "Timer mismatch: `show ip ospf interface` prints Hello and Dead intervals per "
                    "interface.",
                ],
                deep=[
                    _node(
                        "Finding Area Mismatches",
                        "An area mismatch happens when one interface is configured into the wrong "
                        "area. The command is syntactically valid, so the router accepts it "
                        "happily — it is a design error, not a syntax error. The two sides then "
                        "send Hellos that disagree on the area and the adjacency never forms.",
                        keys=["valid syntax, wrong number", "neighbour never forms",
                              "`show ip ospf interface brief` shows the area per interface"],
                        detail=[
                            "In the book's example R2 has both interfaces in area 1 when they "
                            "should be area 0.",
                            "Fix by re-entering the network statement (or `ip ospf area`) with the "
                            "correct area.",
                        ]),
                    _node(
                        "Finding Duplicate OSPF Router IDs",
                        "Router IDs must be unique within the OSPF domain. Two routers claiming the "
                        "same RID cannot both be believed, so neither accepts the other's LSAs and "
                        "no adjacency forms. The log is explicit about it.",
                        keys=["RIDs must be unique", "`show ip ospf` first line shows the RID",
                              "log: %OSPF-4-DUP_RTRID_NBR",
                              "fix with `router-id` plus a process restart"],
                        detail=[
                            "Changing a router-id does not take effect until the OSPF process is "
                            "restarted (`clear ip ospf process`).",
                            "Duplicates are most common when a router template is cloned to a new "
                            "device and the loopback addressing is not updated.",
                        ]),
                    _node(
                        "Finding OSPF Hello and Dead Timer Mismatches",
                        "Hellos carry the hello and dead intervals, and both must match before an "
                        "adjacency forms. If one side says hello every 10 seconds and the other "
                        "every 5, they are not speaking the same language and the neighbour never "
                        "comes up.",
                        keys=["hello and dead must match", "dead = 4 x hello by default",
                              "10/40 broadcast and point-to-point, 30/120 NBMA and point-to-multipoint",
                              "check with `show ip ospf interface`"],
                        detail=[
                            "Change the hello interval and IOS adjusts the dead interval to four "
                            "times it unless you set the dead interval explicitly.",
                            "Timer mismatch is one of the few faults invisible in "
                            "`show ip ospf neighbor` because no neighbour ever appears.",
                        ]),
                    _node(
                        "Shutting Down the OSPF Process",
                        "`shutdown` under `router ospf` disables the whole process on that router. "
                        "Every adjacency drops, the routing table loses all OSPF routes, and both "
                        "`show ip ospf` and `show ip ospf database` come back nearly empty — which "
                        "is the giveaway.",
                        keys=["`shutdown` under `router ospf`", "all adjacencies drop",
                              "`show ip ospf` reports the process is shutdown",
                              "`show ip ospf database` shows headings and no LSAs"],
                        detail=[
                            "Sequence: `router ospf 1` -> `shutdown`, then confirm with "
                            "`show ip ospf neighbor` (empty) and `show ip ospf` (shutdown state).",
                            "Because the process is off, no LSAs are generated or received at "
                            "all — a much more complete failure than a per-interface fault.",
                        ]),
                ]),
            _node(
                "Issues That Allow Adjacencies but Prevent IP Routes",
                "The nastiest OSPF faults are the ones where everything looks fine. A mismatched "
                "MTU or a mismatched network type can leave the neighbour list showing FULL while "
                "the routing table stays empty. If `show ip ospf neighbor` is happy but "
                "`show ip route ospf` is not, look at these two.",
                keys=["symptom: FULL neighbour, no routes",
                      "suspects: MTU mismatch, network type mismatch"],
                detail=[
                    "MTU mismatch shows as a neighbour stuck in EXSTART/EXCHANGE and never FULL "
                    "unless `ip ospf mtu-ignore` is set; a network-type mismatch leaves FULL but "
                    "prevents routes.",
                    "Both are configuration mismatches between the two ends of one link.",
                ],
                deep=[
                    _node(
                        "Mismatched MTU Settings",
                        "The MTU is a per-interface setting for the largest packet that interface "
                        "will send. OSPF's database exchange assumes both sides agree on it; if "
                        "they do not, the exchange stalls around EXSTART/EXCHANGE and the "
                        "adjacency never reaches FULL.",
                        keys=["MTU is per interface", "mismatch stalls database exchange",
                              "`ip ospf mtu-ignore` works around it",
                              "check with `show ip ospf interface`"],
                        detail=[
                            "`show ip ospf interface` prints the MTU next to the other interface "
                            "parameters, which is where you compare the two ends.",
                            "Fixing the MTU to match the design is better than ignoring the check.",
                        ]),
                    _node(
                        "Mismatched OSPF Network Types",
                        "If one end of a link is broadcast and the other is point-to-point, the two "
                        "routers disagree about whether a DR exists. The neighbour can still list "
                        "as FULL, but the LSAs they generate do not fit together, so no routes are "
                        "installed. The log warns about it and the priority reads 0 on one side.",
                        keys=["one end broadcast, other point-to-point",
                              "neighbour shows FULL but no routes appear",
                              "log: %OSPF-4-NET_TYPE_MISMATCH",
                              "priority shows 0 on the point-to-point side"],
                        detail=[
                            "Fix by making both ends the same type — usually by removing the "
                            "`ip ospf network point-to-point` override on the link that should be "
                            "broadcast.",
                            "This is the fault the chapter-21 lab in this simulator reproduces.",
                        ]),
                ]),
        ]),
    _node(
        "Chapter Review",
        "Chapter 21's review is a diagnostic checklist: Table 21-3 (which requirement breaks the "
        "adjacency and which breaks only the routes), Table 21-4 (the command that finds each "
        "problem), and the symptom list for a network-type mismatch.",
        keys=["Table 21-3 requirements", "Table 21-4 diagnostic commands",
              "network-type mismatch symptoms", "DR/BDR election rules"],
        detail=[
            "If you can say which command proves each requirement, you can troubleshoot any "
            "neighbour problem the exam presents.",
        ]),
]


CHAPTERS = [
    {
        "id": "ch19", "number": 19, "title": "Understanding OSPF Concepts",
        "part": "Part VI — OSPF", "tab": "OSPF",
        "source": "CCNA 200-301 OCG Vol 1, Chapter 19",
        "exam_topics": [
            "3.2 Determine how a router makes a forwarding decision by default (AD, metric)",
            "3.4 Configure and verify single area OSPFv2 (adjacencies, point-to-point, DR/BDR, RID)",
        ],
        "summary": CH19_SUMMARY,
        "lab_ids": ["ospf-single-area"],
    },
    {
        "id": "ch20", "number": 20, "title": "Implementing OSPF",
        "part": "Part VI — OSPF", "tab": "OSPF",
        "source": "CCNA 200-301 OCG Vol 1, Chapter 20",
        "exam_topics": [
            "3.4 Configure and verify single area OSPFv2 "
            "(network command, RID, passive, default route)",
        ],
        "summary": CH20_SUMMARY,
        "lab_ids": ["lab-ospf-mtu", "lab-ospf-multiarea", "lab-ospf-default",
                    "lab-eigrp-ospf", "lab-bgp-ebgp"],
    },
    {
        "id": "ch21", "number": 21, "title": "OSPF Network Types and Neighbors",
        "part": "Part VI — OSPF", "tab": "OSPF",
        "source": "CCNA 200-301 OCG Vol 1, Chapter 21",
        "exam_topics": [
            "3.4.b OSPF network types (broadcast, point-to-point)",
            "3.4.c OSPF neighbor adjacency and DR/BDR election",
        ],
        "summary": CH21_SUMMARY,
        "lab_ids": ["lab-ospf-mtu"],
    },
]


# ------------------------------------------- chapters you wrote yourself
# Everything below comes from the small SQLite library (engine/library.py).
# It is merged in on demand rather than at import time, so a database problem
# can never stop the app from booting with its shipped chapters.
def library_chapters() -> list[dict]:
    from . import library

    try:
        return [library.payload_of(r) for r in library.list_chapters()]
    except Exception:                                    # noqa: BLE001
        return []


def all_chapters() -> list[dict]:
    """Shipped chapters first, then your own, grouped by topic."""
    return CHAPTERS + library_chapters()


# ----------------------------------------------------------------- helpers
def by_id(cid: str):
    found = next((c for c in CHAPTERS if c["id"] == cid), None)
    if found is not None:
        return found
    from . import library

    try:
        row = library.get_chapter(cid)
    except Exception:                                    # noqa: BLE001
        return None
    return library.payload_of(row) if row else None


def is_library_chapter(cid: str) -> bool:
    from . import library

    try:
        return library.get_chapter(cid) is not None
    except Exception:                                    # noqa: BLE001
        return False


def tabs() -> list[str]:
    seen = []
    for c in all_chapters():
        if c["tab"] not in seen:
            seen.append(c["tab"])
    return seen


def walk(node, depth=1):
    """Yield (depth, heading) for a section node and every nested child."""
    yield depth, node["heading"]
    for child in node.get("deep") or []:
        yield from walk(child, depth + 1)


def all_headings(chapter) -> list[tuple[int, str]]:
    """Every heading in a chapter, in book order, with its depth."""
    out = []
    for sec in chapter["summary"]:
        out.extend(walk(sec))
    return out
