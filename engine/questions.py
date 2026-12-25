"""
Question bank for the chapter curriculum.

Two sources, mixed per the user's choice:

  AUTHORED   hand-written questions keyed to the book's own sections
             (Ch 19 "Understanding OSPF Concepts", Ch 20 "Implementing OSPF").
  GENERATED  templates with randomised values, so the pool is unbounded —
             wildcard matching, administrative distance, OSPF cost, RID
             selection, hello/dead timers, subnet arithmetic.

Every question is a dict:
    {id, q, options:[str], answer:int, why:str, chapter:str, topic:str, kind:str}

`serve()` draws a fresh random set each attempt, avoiding repeats within a quiz.
"""
from __future__ import annotations

import random

# ---------------------------------------------------------------- authored
# Chapter 19 — Understanding OSPF Concepts
CH19: list[dict] = [
    {
        "q": "Which of the following routing protocols uses link-state logic?",
        "options": ["RIPv1", "RIPv2", "EIGRP", "OSPF"],
        "answer": 3,
        "why": "OSPF builds a topological database and runs Dijkstra's SPF algorithm. "
               "RIPv1/v2 use distance vector; EIGRP is an advanced distance vector protocol.",
        "topic": "Routing protocol algorithms",
    },
    {
        "q": "Which two routing protocols use a metric that is, by default, at least partially "
             "affected by link bandwidth? (Choose two.)",
        "options": ["RIPv1", "RIPv2", "EIGRP", "OSPF"],
        "answer": None,  # multi-select
        "answers": [2, 3],
        "why": "EIGRP's composite metric includes bandwidth and delay; OSPF's cost is derived "
               "from bandwidth (reference bandwidth / interface bandwidth). RIP uses hop count only.",
        "topic": "IP IGP metrics",
    },
    {
        "q": "Which interior routing protocols support VLSM? (Choose three.)",
        "options": ["RIPv1", "RIPv2", "EIGRP", "OSPF"],
        "answers": [1, 2, 3],
        "why": "Classless protocols send the mask in their updates and therefore support VLSM. "
               "RIPv1 and IGRP are classful and do not.",
        "topic": "Classless vs classful",
    },
    {
        "q": "Which OSPF neighbor state is expected when the exchange of topology information "
             "is complete between two neighbors?",
        "options": ["2-way", "Full", "Up/up", "Final"],
        "answer": 1,
        "why": "Full means the neighbors' link-state databases are synchronised. 2-way means "
               "Hello parameters matched but database exchange has not completed.",
        "topic": "Neighbour states",
    },
    {
        "q": "A company has 15 routers and 40 subnets in one OSPF area. Which is an advantage of "
             "a single-area design over a multiarea design?",
        "options": [
            "It reduces the processing overhead on most routers.",
            "Status changes to one link may not require SPF to run on all other routers.",
            "It allows for simpler planning and operations.",
            "It allows for route summarization, reducing the size of IP routing tables.",
        ],
        "answer": 2,
        "why": "Areas exist to reduce SPF work, contain change, and enable summarisation — those "
               "are multiarea benefits. Single-area's benefit is that it is simply easier to plan "
               "and operate. In a small network the SPF cost is negligible.",
        "topic": "OSPF areas",
    },
    {
        "q": "What is the default administrative distance of OSPF?",
        "options": ["90", "100", "110", "120"],
        "answer": 2,
        "why": "OSPF is 110. EIGRP internal is 90, IGRP is 100, RIP is 120.",
        "topic": "Administrative distance",
    },
    {
        "q": "Which two route types have an administrative distance lower than OSPF's 110? "
             "(Choose two.)",
        "options": ["eBGP", "iBGP", "EIGRP external", "Static"],
        "answers": [0, 3],
        "why": "eBGP is 20 and static is 1, both better than OSPF. iBGP is 200 and EIGRP "
               "external is 170, both worse.",
        "topic": "Administrative distance",
    },
    {
        "q": "A router has a static route and an OSPF-learned route for the same prefix, both "
             "with the same mask. Which route is installed in the routing table?",
        "options": [
            "The OSPF route, because dynamic routes are preferred.",
            "The static route, because AD 1 beats AD 110.",
            "Both, and they load-balance.",
            "Neither until the timers expire.",
        ],
        "answer": 1,
        "why": "When prefix length is equal, the lowest administrative distance wins. Static (1) "
               "beats OSPF (110). Equal-cost load balancing only happens between routes from the "
               "same protocol with identical metrics.",
        "topic": "Administrative distance",
    },
    {
        "q": "Which routing protocol is Cisco-proprietary in origin?",
        "options": ["OSPF", "IS-IS", "EIGRP", "RIPv2"],
        "answer": 2,
        "why": "Cisco created EIGRP, though it published it as an informational RFC in 2013 so "
               "other vendors can implement it.",
        "topic": "IGP comparison",
    },
    {
        "q": "Which two statements about interior and exterior routing protocols are true? "
             "(Choose two.)",
        "options": [
            "IGPs exchange routes within a single autonomous system.",
            "EGPs are used between autonomous systems.",
            "OSPF is an exterior gateway protocol.",
            "BGP is an interior gateway protocol.",
        ],
        "answers": [0, 1],
        "why": "IGPs (OSPF, EIGRP, RIP) operate inside one AS. EGPs — in practice BGP — operate "
               "between autonomous systems.",
        "topic": "IGP vs EGP",
    },
    {
        "q": "What are the four basic functions of a routing protocol?",
        "options": [
            "Encrypt, authenticate, compress, forward",
            "Learn routes, advertise routes, choose the best route, react to topology changes",
            "Discover neighbours, elect a DR, run SPF, summarise",
            "Assign addresses, resolve ARP, fragment packets, retransmit",
        ],
        "answer": 1,
        "why": "The book lists: learn routing information, advertise routing information, pick "
               "the best route by metric, and converge when the topology changes.",
        "topic": "Routing protocol functions",
    },
    {
        "q": "Which LSA type describes a router and is flooded within a single area?",
        "options": ["Type 1 (Router)", "Type 2 (Network)", "Type 3 (Summary)", "Type 5 (External)"],
        "answer": 0,
        "why": "Type 1 Router LSAs describe a router's RID, interfaces, addresses, masks and "
               "interface states. Every router generates one per area it belongs to.",
        "topic": "LSA types",
    },
    {
        "q": "Which LSA type is generated by a DR to describe a multi-access network?",
        "options": ["Type 1", "Type 2", "Type 3", "Type 4"],
        "answer": 1,
        "why": "Type 2 Network LSAs describe networks that have a DR, and list the DR and BDR "
               "interface addresses, the subnet ID and mask.",
        "topic": "LSA types",
    },
    {
        "q": "What does a Type 3 Summary LSA contain?",
        "options": [
            "The full topology of the neighbouring area",
            "A subnet ID and mask, plus the RID of the ABR that advertised it",
            "The external route and its forwarding address",
            "The DR and BDR addresses of the segment",
        ],
        "answer": 1,
        "why": "ABRs generate one Type 3 LSA per subnet that lives in a different area — just the "
               "subnet ID, mask and the advertising ABR's RID. Detail stays inside the area.",
        "topic": "LSA types",
    },
    {
        "q": "Two routers reach 2-way state. Which statement is true?",
        "options": [
            "They have exchanged complete topology databases.",
            "They have matched Hello parameters but have not necessarily completed database exchange.",
            "They are adjacent neighbours.",
            "They have both become the DR.",
        ],
        "answer": 1,
        "why": "2-way means Hello parameters match and the relationship is stable, but the pair is "
               "not necessarily fully adjacent. Adjacency means reaching Full.",
        "topic": "Neighbour states",
    },
    {
        "q": "On a broadcast multi-access segment, which pair of routers becomes fully adjacent?",
        "options": [
            "Every router with every other router",
            "The DR and BDR with every other router",
            "Only the DR with the BDR",
            "Only the two highest RIDs",
        ],
        "answer": 1,
        "why": "Non-DR routers form Full adjacencies with the DR and BDR and stay in 2-way with "
               "each other. This is what keeps n(n-1)/2 adjacencies from exploding.",
        "topic": "DR/BDR election",
    },
    {
        "q": "How is the OSPF cost of a route calculated?",
        "options": [
            "The lowest interface cost along the path",
            "The sum of the outgoing interface costs along the path",
            "The sum of all interface costs, incoming and outgoing",
            "The highest interface cost along the path",
        ],
        "answer": 1,
        "why": "OSPF adds the cost of every outgoing interface in the route. Incoming interface "
               "cost is not counted.",
        "topic": "OSPF cost",
    },
    {
        "q": "By default, what is the OSPF cost of a 100 Mbps interface on a Cisco router?",
        "options": ["1", "10", "100", "1000"],
        "answer": 0,
        "why": "Cost = reference bandwidth (100 Mbps by default) / interface bandwidth. "
               "100/100 = 1. Gigabit also computes to 1, which is why the reference bandwidth is "
               "often raised.",
        "topic": "OSPF cost",
    },
    {
        "q": "Why does OSPF on a broadcast segment elect a DR and BDR?",
        "options": [
            "To encrypt Hellos",
            "To reduce the number of adjacencies and LSAs flooded on the segment",
            "To elect the router with the best metric",
            "To distribute routes between areas",
        ],
        "answer": 1,
        "why": "Without a DR every router would pair with every other (n(n-1)/2 adjacencies). "
               "Sending updates only to the DR/BDR keeps flooding manageable.",
        "topic": "DR/BDR election",
    },
    {
        "q": "Which rule must an OSPF area design obey?",
        "options": [
            "Each router belongs to exactly one area",
            "All interfaces on the same subnet must be in the same area",
            "Every area must have at least three routers",
            "Area 0 may be omitted if one area is large",
        ],
        "answer": 1,
        "why": "Two interfaces in the same subnet assigned to different areas will never form a "
               "FULL adjacency. That is one of the most common real-world OSPF faults.",
        "topic": "OSPF areas",
    },
    {
        "q": "What is an Area Border Router (ABR)?",
        "options": [
            "A router that connects OSPF to another routing protocol",
            "A router with interfaces in the backbone area and in at least one non-backbone area",
            "A router that only floods Type 1 LSAs",
            "A router that originates the default route",
        ],
        "answer": 1,
        "why": "An ABR sits on the edge of an area: at least one interface in area 0 and at least "
               "one in another area. It generates Type 3 LSAs between them. A router that "
               "redistributes between protocols is an ASBR instead.",
        "topic": "OSPF areas",
    },
    {
        "q": "Why does OSPF use multicast rather than broadcast for Hello packets?",
        "options": [
            "Multicast is routable; broadcast is not",
            "Devices on the segment that do not run OSPF are not interrupted by the traffic",
            "Multicast encrypts the payload",
            "Broadcast requires a DR",
        ],
        "answer": 1,
        "why": "Multicast makes the protocol more efficient and avoids disturbing hosts that are "
               "not part of the OSPF routing domain.",
        "topic": "IGP comparison",
    },
    {
        "q": "What does the second number inside the brackets of a `show ip route` entry represent?",
        "options": ["Administrative distance", "Metric", "Hop count", "Interface index"],
        "answer": 1,
        "why": "The format is [administrative distance/metric]. For OSPF a typical entry reads "
               "[110/2], meaning AD 110 and cost 2.",
        "topic": "Administrative distance",
    },
    {
        "q": "What is the default administrative distance of a connected route?",
        "options": ["0", "1", "20", "255"],
        "answer": 0,
        "why": "Connected is 0 — it can never be overridden. Static is 1 and 255 means the route "
               "is never used.",
        "topic": "Administrative distance",
    },
    {
        "q": "Which two of these routing protocols are classless? (Choose two.)",
        "options": ["RIPv1", "RIPv2", "OSPF", "IGRP"],
        "answers": [1, 2],
        "why": "RIPv2, EIGRP and OSPF are classless. RIPv1 and IGRP are classful: they do not "
               "send masks and do not support VLSM.",
        "topic": "Classless vs classful",
    },
    {
        "q": "A router's LSDB contains LSAs but the router still needs to compute routes. Why?",
        "options": [
            "LSAs are encrypted until SPF runs",
            "LSAs describe topology, not ready-made routes — SPF must build the shortest-path tree",
            "The LSDB only holds neighbours, not links",
            "Routes are copied directly from the LSDB",
        ],
        "answer": 1,
        "why": "Individual LSAs are piece-of-a-jigsaw information. Each router runs SPF to find "
               "the shortest path from itself to every subnet, then installs those routes.",
        "topic": "SPF",
    },
    {
        "q": "Which two link-state terms are accurate? (Choose two.)",
        "options": [
            "A neighbour is any router on the link that reaches 2-way.",
            "An adjacent neighbour is one that reaches Full.",
            "All neighbours are adjacent.",
            "Adjacency means 2-way.",
        ],
        "answers": [0, 1],
        "why": "All routers on the link reaching 2-way are neighbours. Only the subset that "
               "reaches Full are adjacent neighbours — the book's phrasing is that adjacency and "
               "Full are synonyms.",
        "topic": "Neighbour states",
    },
    {
        "q": "Which metric does RIP use by default?",
        "options": ["Bandwidth", "Delay", "Hop count", "Cost based on 100 Mbps"],
        "answer": 2,
        "why": "RIP counts hops, maximum 15. That is why it cannot tell a 10 Mbps link from a "
               "10 Gbps one.",
        "topic": "IP IGP metrics",
    },
]

# Chapter 20 — Implementing OSPF
CH20: list[dict] = [
    {
        "q": "What does the OSPF process ID in `router ospf 1` actually do?",
        "options": [
            "It must match the neighbour's process ID or no adjacency forms",
            "It is locally significant, distinguishing processes on the same router",
            "It sets the autonomous system number",
            "It must equal the area number",
        ],
        "answer": 1,
        "why": "The process ID is locally significant. Two neighbours can run process 1 and "
               "process 51 and still become fully adjacent.",
        "topic": "OSPF configuration",
    },
    {
        "q": "In the OSPF `network 10.1.13.0 0.0.0.255 area 0` command, what does the second "
             "address do?",
        "options": [
            "It is the subnet mask",
            "It is a wildcard mask telling IOS which octets to compare",
            "It is the next-hop address",
            "It is the area range",
        ],
        "answer": 1,
        "why": "OSPF uses a wildcard mask, not a subnet mask. A 0 octet means 'compare this "
               "octet', a 255 octet means 'ignore this octet'.",
        "topic": "network command",
    },
    {
        "q": "With `network 10.1.0.0 0.0.255.255 area 0`, which interfaces are matched?",
        "options": [
            "Only 10.1.0.0/16 exactly",
            "Every interface whose address begins with 10.1",
            "Every interface whose address begins with 10",
            "No interfaces — the wildcard is invalid",
        ],
        "answer": 1,
        "why": "0.0.255.255 compares the first two octets and ignores the last two, so any address "
               "starting 10.1 matches.",
        "topic": "network command",
    },
    {
        "q": "With `network 0.0.0.0 255.255.255.255 area 0`, what happens?",
        "options": [
            "The command is rejected",
            "It matches all interfaces on the router",
            "It matches only the first interface",
            "It creates a default route",
        ],
        "answer": 1,
        "why": "Wildcard 255.255.255.255 compares nothing, so every interface matches. It is the "
               "'enable OSPF everywhere' shortcut.",
        "topic": "network command",
    },
    {
        "q": "What does `network 10.1.13.1 0.0.0.0 area 0` match?",
        "options": [
            "The whole 10.1.13.0/24 subnet",
            "Every interface in 10.0.0.0/8",
            "Exactly the interface holding 10.1.13.1",
            "Nothing, because a 0.0.0.0 wildcard is illegal",
        ],
        "answer": 2,
        "why": "Wildcard 0.0.0.0 compares all four octets, so only that single address matches. "
               "It is a common way to enable OSPF on one interface without affecting others.",
        "topic": "network command",
    },
    {
        "q": "You type `network 1.2.3.4 0.0.255.255 area 0`. What appears in the running config?",
        "options": [
            "network 1.2.3.4 0.0.255.255 area 0",
            "network 1.2.0.0 0.0.255.255 area 0",
            "network 1.0.0.0 0.0.255.255 area 0",
            "The command is rejected",
        ],
        "answer": 1,
        "why": "By convention, any octet the wildcard ignores should be 0. IOS accepts the "
               "command but rewrites the ignored octet to 0 in the configuration.",
        "topic": "network command",
    },
    {
        "q": "Which command must be configured before the OSPF interface command "
             "`ip ospf 1 area 0` will work on Cisco IOS?",
        "options": [
            "router ospf 1",
            "ip routing",
            "no shutdown on the process",
            "None — interface-level configuration creates the process implicitly",
        ],
        "answer": 0,
        "why": "`ip ospf 1 area 0` under an interface requires a matching `router ospf 1` process "
               "to already exist. The interface command does not create it.",
        "topic": "OSPF configuration",
    },
    {
        "q": "Which command verifies that two neighbours reached a stable adjacency?",
        "options": [
            "show ip ospf database",
            "show ip ospf neighbour",
            "show ip route ospf",
            "show ip protocols",
        ],
        "answer": 1,
        "why": "`show ip ospf neighbor` shows each neighbour's ID, state (2WAY, FULL/DR, FULL/BDR) "
               "and dead timer. It is the first command to reach for in a troubleshooting workflow.",
        "topic": "OSPF verification",
    },
    {
        "q": "In `show ip ospf neighbor` output, you see state `FULL/DR`. What does this tell you?",
        "options": [
            "The neighbour is the DR and you are fully adjacent to it",
            "You are the DR",
            "The adjacency failed",
            "The neighbour is a backup designated router",
        ],
        "answer": 0,
        "why": "The format is state/role-of-that-neighbour. FULL/DR means the listed neighbour is "
               "the DR and the adjacency is complete. A hyphen in place of letters means no DR "
               "was elected, normal on point-to-point links.",
        "topic": "OSPF verification",
    },
    {
        "q": "Which order does a Cisco router use to choose its OSPF router ID?",
        "options": [
            "Highest loopback IP → configured router-id → highest interface IP",
            "Configured router-id → highest loopback IP → highest non-loopback interface IP",
            "Highest interface IP → configured router-id → lowest loopback",
            "MAC address → configured router-id → highest IP",
        ],
        "answer": 1,
        "why": "The router stops at the first of: the `router-id` subcommand, then the highest IP "
               "on an up loopback, then the highest IP on any other up interface.",
        "topic": "Router ID",
    },
    {
        "q": "A router has `router-id 1.1.1.1` configured and a Loopback0 of 9.9.9.9. "
             "Which becomes the RID?",
        "options": ["9.9.9.9", "1.1.1.1", "The highest physical interface IP", "The lower of the two"],
        "answer": 1,
        "why": "An explicitly configured router-id always wins over any interface address, "
               "loopback or otherwise.",
        "topic": "Router ID",
    },
    {
        "q": "You change the OSPF router ID on a live router. When does the change take effect?",
        "options": [
            "Immediately",
            "After the next Hello interval",
            "Only after the OSPF process is restarted",
            "Never without a reload",
        ],
        "answer": 2,
        "why": "The RID is chosen when OSPF initialises. Change it and you must clear the process "
               "(`clear ip ospf process`) or reload.",
        "topic": "Router ID",
    },
    {
        "q": "What does making an interface passive do for OSPF?",
        "options": [
            "Stops advertising the connected subnet",
            "Continues advertising the subnet but stops sending and processing Hellos",
            "Removes OSPF from the interface entirely",
            "Sets the interface cost to infinity",
        ],
        "answer": 1,
        "why": "Passive keeps the subnet in the LSDB — that is the point. It just stops Hello "
               "exchange, so no adjacency can form over that interface.",
        "topic": "Passive interfaces",
    },
    {
        "q": "Which command makes every interface passive except the two WAN links?",
        "options": [
            "passive-interface default, then no passive-interface on the WAN links",
            "passive-interface all, then passive-interface none",
            "ip ospf passive on each LAN",
            "no passive-interface default",
        ],
        "answer": 0,
        "why": "Flip the default with `passive-interface default`, then exempt the interfaces you "
               "actually want adjacencies on. Fewer commands when most interfaces are passive.",
        "topic": "Passive interfaces",
    },
    {
        "q": "Which command shows whether an interface is passive without needing enable mode?",
        "options": [
            "show ip ospf interface",
            "show running-config",
            "show ip route",
            "debug ip ospf adj",
        ],
        "answer": 0,
        "why": "`show ip ospf interface` states that an interface is passive, and "
               "`show ip ospf interface brief` lists every OSPF-enabled interface including "
               "passive ones. (show running-config also works but needs privilege 15.)",
        "topic": "Passive interfaces",
    },
    {
        "q": "Which two parameters must match for two OSPF routers to become neighbours? "
             "(Choose two.)",
        "options": [
            "Process ID",
            "Area ID",
            "Hello and dead intervals",
            "Router priority",
        ],
        "answers": [1, 2],
        "why": "Area ID, Hello/dead timers, authentication and MTU must agree. Process ID is "
               "locally significant and router priority only affects DR election.",
        "topic": "Adjacency requirements",
    },
    {
        "q": "R1 is in area 1 and R2 is in area 2 on a shared link. What is the adjacency state?",
        "options": ["FULL", "2WAY", "INIT", "DOWN — no adjacency forms"],
        "answer": 3,
        "why": "Area mismatch is fatal: the routers will not form an adjacency at all. This is "
               "the classic 'both sides configured but nothing comes up' fault.",
        "topic": "Adjacency requirements",
    },
    {
        "q": "What is the default OSPF Hello interval on a GigabitEthernet broadcast interface?",
        "options": ["5 seconds", "10 seconds", "30 seconds", "40 seconds"],
        "answer": 1,
        "why": "Broadcast and point-to-point links use a 10 second Hello and a 40 second dead "
               "interval. NBMA and point-to-multipoint use 30/120.",
        "topic": "Hello and dead timers",
    },
    {
        "q": "What is the default OSPF dead interval on a broadcast interface?",
        "options": ["10 seconds", "30 seconds", "40 seconds", "120 seconds"],
        "answer": 2,
        "why": "Dead is four times Hello by default: 10×4 = 40 seconds on broadcast links.",
        "topic": "Hello and dead timers",
    },
    {
        "q": "Two routers are cabled directly but sit at INIT. What is the most likely cause?",
        "options": [
            "One router is not receiving the other's Hello",
            "The area IDs differ in a way that prevents matching",
            "MTU mismatch",
            "Duplicate router IDs",
        ],
        "answer": 0,
        "why": "INIT means 'I heard you, but you have not heard me'. So the flow is one-way — a "
               "filter, a passive interface on one side, or a multicast problem.",
        "topic": "Adjacency requirements",
    },
    {
        "q": "Which command lists the LSAs a router has received, by type?",
        "options": [
            "show ip ospf neighbor",
            "show ip ospf database",
            "show ip route ospf",
            "show ip protocols",
        ],
        "answer": 1,
        "why": "`show ip ospf database` prints every LSA grouped by type — router, network, "
               "summary, external — which is how you confirm what is actually being flooded.",
        "topic": "OSPF verification",
    },
    {
        "q": "What does `show ip ospf interface brief` show that `show ip interfaces brief` does not?",
        "options": [
            "The interface MAC addresses",
            "Only interfaces where OSPF is enabled, with area and neighbour counts",
            "The routing table entries",
            "Interface error counters",
        ],
        "answer": 1,
        "why": "It is filtered to OSPF-enabled interfaces and adds Area, Cost, State and the "
               "Nbrs F/C counts, so you can see at a glance which links are actually running OSPF.",
        "topic": "OSPF verification",
    },
    {
        "q": "Which command originates a default route into OSPF from a router that already has "
             "a static default?",
        "options": [
            "default-information originate",
            "redistribute static",
            "ip route 0.0.0.0 0.0.0.0 ospf",
            "network 0.0.0.0 0.0.0.0 area 0",
        ],
        "answer": 0,
        "why": "Inside the OSPF process, `default-information originate` injects 0.0.0.0/0. Add "
               "the `always` keyword if you want it advertised even without a local default.",
        "topic": "OSPF default route",
    },
    {
        "q": "What does the `always` keyword add to `default-information originate`?",
        "options": [
            "It makes the default metric 0",
            "It advertises the default even if the router has no default route installed",
            "It forces the default into area 0 only",
            "It removes the default on reload",
        ],
        "answer": 1,
        "why": "Without `always`, OSPF only originates 0.0.0.0/0 if the router already has a "
               "default route. With it, the LSA is generated unconditionally — useful but "
               "dangerous if you have no real path out.",
        "topic": "OSPF default route",
    },
    {
        "q": "Which command displays the OSPF process ID, RID and reference bandwidth?",
        "options": [
            "show ip ospf",
            "show ip ospf neighbor",
            "show ip ospf interface",
            "show ip protocols",
        ],
        "answer": 0,
        "why": "`show ip ospf` prints 'Routing Process \"ospf 1\" with ID 1.1.1.1' plus the "
               "reference bandwidth, SPF timers and area information.",
        "topic": "OSPF verification",
    },
    {
        "q": "How many areas does a single-area OSPFv2 design use, and which one?",
        "options": [
            "Any one area, chosen by the engineer",
            "Area 0, the backbone",
            "Area 1, the default",
            "Areas 0 and 1",
        ],
        "answer": 0,
        "why": "A single-area design puts everything in one area. It does not have to be area 0 — "
               "though by convention and for future growth area 0 is normal.",
        "topic": "OSPF areas",
    },
    {
        "q": "Which two show commands confirm OSPF learned a specific prefix? (Choose two.)",
        "options": [
            "show ip route ospf",
            "show ip ospf neighbor",
            "show ip route <prefix>",
            "show ip interface brief",
        ],
        "answers": [0, 2],
        "why": "`show ip route ospf` filters the table to OSPF routes; `show ip route <prefix>` "
               "shows the longest match for that address including who advertised it.",
        "topic": "OSPF verification",
    },
    {
        "q": "A router shows `%OSPF-5-ADJCHG ... from LOADING to FULL`. What just happened?",
        "options": [
            "The adjacency failed",
            "The routers finished exchanging databases and are now fully adjacent",
            "The area was deleted",
            "The interface was made passive",
        ],
        "answer": 1,
        "why": "That syslog message is the good news: database exchange (Exchange/ Loading) "
               "completed and the neighbours reached Full.",
        "topic": "Neighbour states",
    },
]



# Chapter 21 — OSPF Network Types and Neighbors
CH21: list[dict] = [
    {
        "q": "Which two network types are on the CCNA OSPF blueprint? (Choose two.)",
        "options": ["broadcast", "point-to-point", "non-broadcast (NBMA)", "point-to-multipoint"],
        "answers": [0, 1],
        "why": "Only broadcast and point-to-point appear in the exam topics. NBMA and "
               "point-to-multipoint exist on IOS but are outside the CCNA scope.",
        "topic": "Network types",
    },
    {
        "q": "Which network type uses a DR/BDR election?",
        "options": ["point-to-point", "broadcast", "loopback", "point-to-multipoint"],
        "answer": 1,
        "why": "Broadcast is the multi-access type, so it elects a DR and BDR. Point-to-point has "
               "exactly two routers and needs no election, which is why its state shows FULL/ -.",
        "topic": "Network types",
    },
    {
        "q": "Both network types on the blueprint do which of the following?",
        "options": [
            "Elect a DR and BDR",
            "Dynamically discover neighbours via Hello packets",
            "Require a manually configured neighbour statement",
            "Use a 30-second Hello interval",
        ],
        "answer": 1,
        "why": "Broadcast and point-to-point both discover neighbours dynamically. Only NBMA "
               "requires static neighbour statements, and that is off-blueprint.",
        "topic": "Network types",
    },
    {
        "q": "On a broadcast segment with four routers all at default settings, which router "
             "becomes the DR?",
        "options": [
            "The one with the lowest RID",
            "The one with the highest RID",
            "The first one to boot",
            "The one with the highest interface IP address",
        ],
        "answer": 1,
        "why": "All priorities default to 1, so the tie is broken by the highest OSPF router ID. "
               "With RIDs 1.1.1.1-4.4.4.4, R4 wins the DR and R3 the BDR.",
        "topic": "DR/BDR election",
    },
    {
        "q": "What is the default OSPF interface priority?",
        "options": ["0", "1", "100", "255"],
        "answer": 1,
        "why": "Default priority is 1. Range is 0-255, and 0 means the router will never become "
               "DR or BDR.",
        "topic": "DR/BDR election",
    },
    {
        "q": "A router's interface is set to `ip ospf priority 0`. What is the effect?",
        "options": [
            "It becomes the DR immediately",
            "It can never become DR or BDR",
            "It is excluded from OSPF",
            "It gets the lowest metric",
        ],
        "answer": 1,
        "why": "Priority 0 means the router abstains from the election permanently. It still "
               "becomes fully adjacent with the DR and BDR, and still passes routes.",
        "topic": "DR/BDR election",
    },
    {
        "q": "Which two statements about the DR/BDR election are true? (Choose two.)",
        "options": [
            "Highest interface priority wins.",
            "If priorities tie, the highest RID wins.",
            "The election is preemptive, so a better router takes over immediately.",
            "Priority is configured globally, not per interface.",
        ],
        "answers": [0, 1],
        "why": "Priority first, then RID as tiebreak. The election is NOT preemptive — a new "
               "router with a higher priority waits until the DR role is next contested. Priority "
               "is per-interface (`ip ospf priority`).",
        "topic": "DR/BDR election",
    },
    {
        "q": "You set a higher OSPF priority on a working router. When does it become DR?",
        "options": [
            "Immediately",
            "After the next Hello interval",
            "Only when the DR role is next contested",
            "Never",
        ],
        "answer": 2,
        "why": "The election is not preemptive. Existing DR/BDR roles persist until they are "
               "lost — usually by clearing the OSPF process or flapping the link.",
        "topic": "DR/BDR election",
    },
    {
        "q": "In `show ip ospf neighbor` you see state `FULL/DR`. What does the DR refer to?",
        "options": [
            "This router is the DR",
            "The listed neighbour is the DR",
            "The neighbour is a DROther",
            "The adjacency is degraded",
        ],
        "answer": 1,
        "why": "The part after the slash describes the NEIGHBOUR's role. To see your own role, "
               "look at the State column of `show ip ospf interface brief`.",
        "topic": "Verification",
    },
    {
        "q": "In `show ip ospf interface brief`, a State of DROTH means what?",
        "options": [
            "This router is neither DR nor BDR",
            "The interface is down",
            "This router is the BDR",
            "The neighbour is a DROther",
        ],
        "answer": 0,
        "why": "interface brief shows YOUR role. DROTH (DROther) means this router is neither "
               "the DR nor the BDR on that segment.",
        "topic": "Verification",
    },
    {
        "q": "On a broadcast segment, what is the state between two DROther routers?",
        "options": ["FULL", "2-way", "INIT", "DOWN"],
        "answer": 1,
        "why": "DROthers stay at 2-way with each other and become FULL only with the DR and BDR. "
               "That is what keeps the adjacency count from exploding.",
        "topic": "DR/BDR election",
    },
    {
        "q": "Which command overrides an Ethernet interface to behave as point-to-point?",
        "options": [
            "ip ospf network point-to-point",
            "ip ospf point-to-point",
            "ip ospf mode p2p",
            "no ip ospf network broadcast",
        ],
        "answer": 0,
        "why": "`ip ospf network point-to-point` under the interface. It removes the DR/BDR "
               "election from that link.",
        "topic": "Network types",
    },
    {
        "q": "How does a point-to-point OSPF neighbour's role appear in `show ip ospf neighbor`?",
        "options": ["FULL/DR", "FULL/BDR", "FULL/DROTHER", "FULL/ -"],
        "answer": 3,
        "why": "A hyphen appears because no DR or BDR was elected on the link.",
        "topic": "Verification",
    },
    {
        "q": "Which two mismatches allow an adjacency to form but stop routes being installed? "
             "(Choose two.)",
        "options": ["MTU mismatch", "OSPF network type mismatch", "Area mismatch",
                    "Hello timer mismatch"],
        "answers": [0, 1],
        "why": "These two are the chapter's central lesson. Area and timer mismatches prevent the "
               "adjacency from forming at all; MTU and network-type mismatches let it form and "
               "still give you no routes.",
        "topic": "Neighbour requirements",
    },
    {
        "q": "Which two mismatches prevent an adjacency from forming at all? (Choose two.)",
        "options": ["Area mismatch", "Hello/dead timer mismatch", "MTU mismatch",
                    "Network type mismatch"],
        "answers": [0, 1],
        "why": "Area and timer mismatches stop the neighbour appearing entirely. MTU and network "
               "type are the 'sneaky' ones that let the adjacency form.",
        "topic": "Neighbour requirements",
    },
    {
        "q": "Two routers have different IPv4 MTUs on a shared link. What happens?",
        "options": [
            "No adjacency ever forms",
            "They reach 2-way but fail to exchange LSDBs, and the relationship eventually fails",
            "They become FULL and everything works",
            "They become FULL but install no routes",
        ],
        "answer": 1,
        "why": "An MTU mismatch lets them become neighbours and reach 2-way, but the database "
               "exchange fails, so the adjacency collapses. Note this is different from a network "
               "type mismatch, which stays FULL.",
        "topic": "Neighbour requirements",
    },
    {
        "q": "One router is broadcast and the other point-to-point on the same link. What happens?",
        "options": [
            "They stay FULL but no IP routes are installed",
            "No adjacency forms",
            "They form FULL and route normally",
            "They reload",
        ],
        "answer": 0,
        "why": "They become FULL and exchange LSDBs, but each expects different LSA detail — with "
               "a DR on one side and none on the other — so SPF cannot trust the LSAs and installs "
               "nothing.",
        "topic": "Neighbour requirements",
    },
    {
        "q": "Which command shows OSPF network type, hello/dead timers and the interface area?",
        "options": [
            "show ip ospf neighbor",
            "show ip ospf interface",
            "show ip protocols",
            "show ip route ospf",
        ],
        "answer": 1,
        "why": "`show ip ospf interface` prints the State (network type), 'Timer intervals "
               "configured, Hello 10, Dead 40', and the Area — three of the mismatch checks in one "
               "command.",
        "topic": "Verification",
    },
    {
        "q": "What does `shutdown` inside `router ospf 1` configuration mode do?",
        "options": [
            "Shuts down every interface on the router",
            "Stops OSPF on the router while the interfaces stay up",
            "Deletes the OSPF configuration",
            "Sets all costs to infinity",
        ],
        "answer": 1,
        "why": "It stops the OSPF process only — all adjacencies drop and OSPF routes vanish, but "
               "the interfaces remain up/up. `show ip ospf` reports 'Routing Process is shutdown'.",
        "topic": "Process shutdown",
    },
    {
        "q": "`show ip ospf interface brief` shows an interface state of DOWN while "
             "`show ip interfaces brief` shows it up/up. What is the likely cause?",
        "options": [
            "The OSPF process is shut down",
            "The cable is faulty",
            "The interface is passive",
            "The area is wrong",
        ],
        "answer": 0,
        "why": "Interface up but OSPF state DOWN is the signature of a shut-down OSPF process. A "
               "passive interface still shows its normal OSPF state.",
        "topic": "Process shutdown",
    },
    {
        "q": "Which command reveals duplicate OSPF router IDs?",
        "options": ["show ip ospf", "show ip ospf neighbor", "show ip route", "show ip protocols"],
        "answer": 0,
        "why": "`show ip ospf` prints the routing process and its ID. Run it on both routers: "
               "the same ID on two routers is the duplicate.",
        "topic": "Neighbour requirements",
    },
    {
        "q": "What does a DROther router do on a broadcast segment?",
        "options": [
            "Nothing — it is excluded from OSPF",
            "Becomes FULL with the DR and BDR, 2-way with other DROthers",
            "Becomes full neighbours with every router",
            "Always becomes the BDR",
        ],
        "answer": 1,
        "why": "DROther means 'not the DR'. These routers flood their LSAs to the DR/BDR, which "
               "redistributes them across the segment.",
        "topic": "DR/BDR election",
    },
    {
        "q": "Which two are requirements that must be correct for an OSPF neighbour to form? "
             "(Choose two.)",
        "options": ["Interfaces in the same subnet", "Unique router IDs",
                    "Matching interface MTU", "Matching network type"],
        "answers": [0, 1],
        "why": "Same subnet and unique RIDs are in the 'no neighbour at all' group. MTU and "
               "network type are required for correct operation but still let the adjacency form.",
        "topic": "Neighbour requirements",
    },
    {
        "q": "Which sequence shows how OSPF neighbours progress to full adjacency?",
        "options": [
            "Down → Init → 2-way → ExStart → Exchange → Loading → Full",
            "Down → 2-way → Init → Full",
            "Init → Down → Exchange → Full",
            "Down → Full",
        ],
        "answer": 0,
        "why": "The documented order. Loading is where LSAs are requested and received; the "
               "adjacency is complete at Full.",
        "topic": "Verification",
    },
]

# --------------------------------------------------------------- generators
def _q_wildcard(rng: random.Random) -> dict:
    """Which interface addresses match a given network + wildcard?"""
    base = rng.choice([10, 172, 192])
    if base == 10:
        a = 10
        b = rng.randint(0, 20)
    elif base == 172:
        a = 172
        b = rng.randint(16, 31)
    else:
        a = 192
        b = 168

    octets_to_match = rng.choice([2, 3])           # 0.0.255.255 (2) or 0.0.0.255 (3)
    if octets_to_match == 2:
        wild = "0.0.255.255"
        net = f"{a}.{b}.0.0"
    else:
        c = rng.randint(0, 30)
        wild = "0.0.0.255"
        net = f"{a}.{b}.{c}.0"

    good, bad = [], []
    if octets_to_match == 2:
        for _ in range(6):
            addr = f"{a}.{b}.{rng.randint(1,254)}.{rng.randint(1,254)}"
            good.append(addr)
        for _ in range(6):
            off = f"{a}.{b + rng.choice([-3,-2,-1,1,2,3])}.{rng.randint(0,20)}.1"
            bad.append(off)
    else:
        c = int(net.split(".")[2])
        for _ in range(6):
            good.append(f"{a}.{b}.{c}.{rng.randint(1,254)}")
        for _ in range(6):
            off_c = c + rng.choice([-3,-2,-1,1,2,3])
            if off_c < 0:
                off_c = c + 4
            bad.append(f"{a}.{b}.{off_c}.{rng.randint(1,254)}")

    pick_good = rng.choice(good)
    picks = rng.sample(bad, 3)
    options = picks + [pick_good]
    rng.shuffle(options)
    ans = options.index(pick_good)
    return {
        "q": f"Which interface address would be matched by `network {net} {wild} area 0`?",
        "options": options,
        "answer": ans,
        "why": f"A wildcard of {wild} means: compare the first {octets_to_match} octets, ignore "
               f"the rest. Only {pick_good} shares that prefix.",
        "topic": "network command",
        "kind": "generated",
    }


def _q_ad(rng: random.Random) -> dict:
    """Which protocol's route wins for the same prefix?"""
    table = {
        "connected": 0, "static": 1, "eBGP": 20, "EIGRP internal": 90,
        "IGRP": 100, "OSPF": 110, "IS-IS": 115, "RIP": 120,
        "EIGRP external": 170, "iBGP": 200, "DHCP default": 254,
    }
    picks = rng.sample(list(table), 4)
    picks.sort(key=lambda p: table[p])
    winner = picks[0]
    options = list(picks)
    rng.shuffle(options)
    pref = f"10.{rng.randint(1,250)}.{rng.randint(1,250)}.0/24"
    return {
        "q": f"A router learns a route to {pref} from four sources simultaneously. "
             f"Which route is installed in the routing table?",
        "options": options,
        "answer": options.index(winner),
        "why": "Same prefix length, so the lowest administrative distance wins: "
               + ", ".join(f"{p}={table[p]}" for p in picks) + f". {winner} wins.",
        "topic": "Administrative distance",
        "kind": "generated",
    }


def _q_cost(rng: random.Random) -> dict:
    """Pick the cheapest of several OSPF paths given per-link costs."""
    target = f"172.{rng.randint(16,31)}.{rng.randint(0,255)}.0/24"
    paths = []
    names = ["R1–R7–R8", "R1–R5–R6–R8", "R1–R2–R3–R4–R8", "R1–R9–R8"]
    rng.shuffle(names)
    for name in names[:3]:
        hops = name.count("–")
        costs = [rng.choice([1, 5, 10, 20, 30, 40, 60, 100, 180]) for _ in range(hops)]
        paths.append((name, costs, sum(costs)))
    best = min(paths, key=lambda p: p[2])
    options = [f"{n} (total {t})" for n, _c, t in paths]
    rng.shuffle(options)
    label = [f"{n} (total {t})" for n, _c, t in paths]
    return {
        "q": f"Three OSPF paths exist from R1 to {target}. Using the interface costs below, "
             f"which path does SPF install?",
        "options": options,
        "answer": options.index(f"{best[0]} (total {best[2]})"),
        "why": " — ".join(f"{n}: {'+'.join(map(str, c))} = {t}" for n, c, t in paths)
               + f". Lowest cumulative cost wins, so {best[0]}.",
        "topic": "OSPF cost",
        "kind": "generated",
    }


def _q_rid(rng: random.Random) -> dict:
    """Router ID selection with randomised inputs."""
    loops = [f"{rng.randint(1,200)}.{rng.randint(0,255)}.{rng.randint(0,255)}.{rng.randint(1,254)}"
             for _ in range(rng.randint(0, 2))]
    phys = [f"{rng.randint(1,200)}.{rng.randint(0,255)}.{rng.randint(0,255)}.{rng.randint(1,254)}"
            for _ in range(rng.randint(1, 3))]
    use_cfg = rng.random() < 0.4
    cfg = f"{rng.randint(1,223)}.{rng.randint(0,255)}.{rng.randint(0,255)}.{rng.randint(1,254)}"

    def ipkey(ip):
        return tuple(int(x) for x in ip.split("."))

    if use_cfg:
        expect = cfg
        why = "A configured `router-id` always wins over any interface address."
    elif loops:
        expect = max(loops, key=ipkey)
        why = "No router-id configured, so IOS takes the highest IP among loopback interfaces."
    else:
        expect = max(phys, key=ipkey)
        why = "No router-id and no loopbacks, so IOS takes the highest IP among other up interfaces."

    cands = set([expect] + loops[:1] + phys[:2])
    options = list(cands)
    while len(options) < 4:
        options.append(f"{rng.randint(1,223)}.{rng.randint(0,255)}.{rng.randint(0,255)}.{rng.randint(1,254)}")
    options = options[:4]
    rng.shuffle(options)
    if expect not in options:
        options[0] = expect
        rng.shuffle(options)
    detail = (f"router-id {'configured as ' + cfg if use_cfg else 'not configured'}; "
              f"loopbacks {loops or 'none'}; other interfaces {phys}.")
    return {
        "q": f"What OSPF router ID will this router use? ({detail})",
        "options": options,
        "answer": options.index(expect),
        "why": why + f" Therefore the RID is {expect}.",
        "topic": "Router ID",
        "kind": "generated",
    }


def _q_timers(rng: random.Random) -> dict:
    """Hello / dead interval by network type."""
    data = {
        "broadcast (GigabitEthernet)": (10, 40),
        "point-to-point (serial/PPP)": (10, 40),
        "non-broadcast (Frame Relay NBMA)": (30, 120),
        "point-to-multipoint": (30, 120),
    }
    kind = rng.choice(list(data))
    hello, dead = data[kind]
    ask_dead = rng.random() < 0.5
    if ask_dead:
        q = f"On an OSPF {kind} interface, what is the default dead interval?"
        expect = dead
        why = f"Dead is 4× Hello by default: {hello} × 4 = {dead} seconds."
    else:
        q = f"On an OSPF {kind} interface, what is the default Hello interval?"
        expect = hello
        why = f"The default Hello is {hello} s and the dead interval is {dead} s on this type."
    opts = {expect, dead, hello, expect // 2, expect * 2}
    opts.discard(0)
    options = list(opts)[:4]
    if expect not in options:
        options[0] = expect
    rng.shuffle(options)
    return {
        "q": q,
        "options": [f"{o} seconds" for o in options],
        "answer": options.index(expect),
        "why": why,
        "topic": "Hello and dead timers",
        "kind": "generated",
    }


def _q_mask(rng: random.Random) -> dict:
    """Given a prefix length, what wildcard mask matches that subnet?"""
    pref = rng.choice([22, 23, 24, 25, 26, 27, 28, 29, 30])
    bits = 32 - pref
    val = (1 << bits) - 1
    o = [(val >> s) & 0xFF for s in (24, 16, 8, 0)]
    wild = ".".join(map(str, o))
    mask = ".".join(str((0xFFFFFFFF << bits >> s) & 0xFF) for s in (24, 16, 8, 0))
    net = f"{rng.choice([10,172,192])}.{rng.randint(0,255)}.{rng.randint(0,255)}.0".replace(
        ".0", ".0", 1)
    wrong = []
    for delta in (1, -1, 2, -2):
        b2 = bits + delta
        if 0 <= b2 <= 32:
            v = (1 << b2) - 1
            w = ".".join(str((v >> s) & 0xFF) for s in (24, 16, 8, 0))
            if w != wild:
                wrong.append(w)
    options = list(dict.fromkeys([wild] + wrong[:3]))
    rng.shuffle(options)
    return {
        "q": f"Which wildcard mask matches a /{pref} subnet in an OSPF `network` command?",
        "options": options,
        "answer": options.index(wild),
        "why": f"A /{pref} has {bits} host bits, so the wildcard is {bits} ones: {wild}. "
               f"(The subnet mask itself would be {mask}; OSPF uses the wildcard.)",
        "topic": "network command",
        "kind": "generated",
    }


GENERATORS = [_q_wildcard, _q_ad, _q_cost, _q_rid, _q_timers, _q_mask]

# A chapter's pool has to be deep enough that repeat draws feel different, so the
# extra theme generators in engine/qgen.py join the list here. They are scoped by
# topic in exactly the same way.
from .qgen import EXTRA_GENERATORS          # noqa: E402

GENERATORS = GENERATORS + EXTRA_GENERATORS

AUTHORED = {"ch19": CH19, "ch20": CH20, "ch21": CH21}


# --------------------------------------------------------------------- API
def _normalise(raw: dict, chapter: str, n: int) -> dict:
    q = dict(raw)
    q.setdefault("kind", "authored")
    q["chapter"] = chapter
    # An imported question already carries a stable id; renumbering it would
    # break check(), which looks the question up by the id the client sent back.
    q.setdefault("id", f"{chapter}-q{n}")
    if "answers" in q and "answer" not in q:
        q["answer"] = q["answers"][0]           # keep a scalar for the client
    if q.get("answer") is None and "answers" in q:
        q["answer"] = q["answers"][0]
    # check() compares against `answers` (a list) so multi-select works, so a
    # question that only carries a scalar index must get the list form too.
    if "answers" not in q and q.get("answer") is not None:
        q["answers"] = [q["answer"]]
    return q


# Strict chapter scoping for generated questions.
#
# The rule is the book's own: a question belongs to the chapter that TEACHES its
# topic. Sharing a topic because a later chapter "assumes" it is how a Ch21 quiz
# ends up asking about wildcard masks (Ch20) or administrative distance (Ch19).
#
#   ch19 teaches concepts      -> cost, AD, IGPs, LSAs, areas, states, SPF
#   ch20 teaches configuration -> network cmd, router-id, timers, verification
#   ch21 teaches network types -> DR/BDR roles, neighbour requirements, faults
# Which generated topics belong to which chapter. This is what keeps a Ch21 quiz
# from asking about wildcard masks (Ch20), and it is also what decides how deep a
# chapter's pool can get: a chapter cut off from its generators falls back to its
# 25-odd authored questions and every draw looks the same.
CHAPTER_TOPICS: dict[str, list[str]] = {
    "ch19": ["OSPF cost", "Administrative distance", "IGP comparison",
             "Classless vs classful", "LSA types", "OSPF areas", "SPF",
             "IP routing", "Routing protocol algorithms"],
    "ch20": ["network command", "Router ID", "Hello and dead timers",
             "OSPF default route", "Passive interfaces", "OSPF areas",
             "OSPF verification", "Verification", "Neighbour states",
             "Network types", "IP routing"],
    "ch21": ["Hello and dead timers", "Network types", "Neighbour requirements",
             "Neighbour states", "DR/BDR election", "OSPF areas", "Process shutdown",
             "Verification", "OSPF verification", "Passive interfaces"],
}


# Imported chapters bring their own drafted questions. They are kept in a side
# table rather than in AUTHORED so a re-import can replace them cleanly and so
# the shipped chapters keep their hand-written banks.
INJECT: dict[str, dict] = {"chapters": {}, "topics": {}}


def _generators_for(chapter: str) -> list:
    """Only the generators whose topic belongs to this chapter.

    Returning an empty list is correct when a chapter has no generated topics —
    `serve()` then draws 100% authored questions. Falling back to *every*
    generator would quietly break the chapter scoping this exists to enforce.
    """
    allowed = set(CHAPTER_TOPICS.get(chapter, []))
    picked = []
    # probe each generator once to read the topic it produces
    for g in GENERATORS:
        q = g(random.Random(0))
        if q["topic"] in allowed:
            picked.append(g)
    return picked


TARGET_POOL = 100          # questions a chapter should be able to draw from


def pool(chapter: str, seed: int | None = None,
         generated: int | None = None) -> list[dict]:
    """The candidate pool for a chapter: its own authored questions plus
    generated variants.

    Generated questions are drawn **round-robin across the chapter's generators**
    rather than by picking a generator at random. Picking at random meant one
    generator could be chosen over and over, which is how a "large" pool turned
    out to contain the same eight questions repeated — ch21 held 32 distinct
    questions behind 324 entries.

    Variants are deduplicated by wording, so ``generated=200`` really does mean
    "up to 200 different questions", not 200 attempts at them.
    """
    rng = random.Random(seed)
    # Questions you wrote yourself are authored material for that chapter, and
    # always come first: if you went to the trouble of writing one, it should
    # turn up in the next draw rather than competing with 150 generated ones.
    mine = []
    try:
        from . import library
        mine = library.questions_for(chapter)
    except Exception:                                    # noqa: BLE001
        mine = []                                        # never break a quiz on this
    bank = mine + list(AUTHORED.get(chapter) or INJECT["chapters"].get(chapter, []))
    authored = [_normalise(q, chapter, i) for i, q in enumerate(bank)]
    if generated is None:
        generated = max(TARGET_POOL - len(authored), len(authored) // 3)
    # An *imported* chapter has no generators of its own — its bank is whatever
    # was extracted from its text. A shipped chapter keeps its generators even
    # after _refresh_chapter_scope() copies its bank into INJECT, otherwise
    # adding one question would shrink its pool from ~130 to its 32 authored
    # ones and make every draw identical.
    imported = chapter in INJECT["chapters"] and chapter not in AUTHORED
    gens = [] if imported else _generators_for(chapter)
    gen, seen = [], set()
    # Cap the attempts so a generator with few possible variants cannot spin
    # forever trying to produce a new wording it has already used.
    attempts, i, gi = 0, 0, 0
    limit = max(generated * 12, 200)
    while len(gen) < generated and gens and attempts < limit:
        attempts += 1
        g = gens[gi % len(gens)]
        gi += 1
        raw = g(rng)
        # A question whose options repeat gives itself away, so never let one
        # into the pool — the generator is re-rolled instead.
        if len(set(raw["options"])) != len(raw["options"]):
            continue
        q = _normalise(raw, chapter, 1000 + i)
        i += 1
        text = q["q"]
        if text in seen:
            continue
        seen.add(text)
        gen.append(q)
    return authored + gen


def serve(chapter: str, count: int = 10, seed: int | None = None) -> list[dict]:
    """Draw a quiz of up to ``count`` questions, fresh on every call.

    Two rules, and the old version broke both:

    * **A big draw is served.** An imported chapter has a handful of drafted
      questions, so pinning generation to a quarter of the quiz left it serving
      the same two or three every time. The bank is now topped up with generated
      variants until it can fill the request.
    * **No repeats within one draw.** Questions are picked by identity and
      shuffled, so a re-draw is a different paper rather than the same one in a
      new order.
    """
    rng = random.Random(seed)
    pool_ = pool(chapter, seed=rng.randrange(1 << 30),
                 generated=max(0, count))       # enough variants to fill the draw

    # Take your own questions out of the shuffle *before* it runs — a shuffled
    # list is no longer ordered by "yours first", and pool() already put them
    # there deliberately.
    mine = [q for q in pool_ if q.get("mine")]
    authored = [q for q in pool_ if q["kind"] == "authored"]
    mine_sel = mine[:min(len(mine), max(1, count // 3))]
    rng.shuffle(authored)
    gen = [q for q in pool_ if q["kind"] != "authored"]
    rng.shuffle(gen)

    # Mix so every draw has both flavours when both exist, but never pad a short
    # bank with repeats just to reach `count`. Half the paper is generated
    # variety and the rest is authored; your own questions get reserved slots,
    # capped at a third of the paper so writing twenty does not turn every quiz
    # into your twenty. Without the reservation they land beyond `count` and
    # never appear, which is exactly the disappointment the feature exists to
    # remove.
    mine_ids = {id(q) for q in mine_sel}
    rest_authored = [q for q in authored if id(q) not in mine_ids]
    # Generated questions stay a minority of any paper: at most 40%, and never
    # more than half of what is left after your own questions take their slots.
    budget = max(0, count - len(mine_sel))
    picks = (mine_sel + gen[:max(0, min(budget // 2, int(count * 0.4))) ]
             + rest_authored)
    # Dedupe on the question TEXT as well as the id. A generator that draws the
    # same variant twice produces two ids with identical wording, which used to
    # reach the student as the same question asked twice.
    seen, uniq = set(), []

    def take(q):
        text = (q.get("q") or "").strip().lower()
        key = (q.get("id") or text, text)
        if text and (key[0] in seen or text in seen):
            return False
        seen.add(key[0]); seen.add(text)
        uniq.append(q)
        return True

    # Build exactly one paper. `picks` is ordered, so stop at `count` rather
    # than collating 33 candidates and slicing 10 off the top of a shuffle —
    # that threw away the reserved slots (and their answers) at random.
    for q in picks:
        if len(uniq) >= count:
            break
        take(q)
    if len(uniq) < count:                       # a short chapter: top up
        for q in gen:
            if len(uniq) >= count:
                break
            take(q)
    if len(uniq) < count:
        for q in authored:
            if len(uniq) >= count:
                break
            take(q)
    rng.shuffle(uniq)
    return uniq[:count]


def check(submission: dict, chapter: str) -> dict:
    """Grade a submitted quiz. submission = {question_id: [selected indices]}."""
    bank = {q["id"]: q for q in pool(chapter, seed=0, generated=0)}
    # served questions carry their own copy; recompute from the client's payload
    results, correct = [], 0
    for qid, chosen in submission.items():
        q = bank.get(qid)
        if not q:
            continue
        want = q.get("answers") or [q["answer"]]
        ok = sorted(chosen) == sorted(want)
        correct += ok
        results.append({"id": qid, "correct": ok, "want": want, "why": q["why"]})
    return {"correct": correct, "total": len(results), "results": results}
