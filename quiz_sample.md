# Question bank — Chapter 2. Scaling iBGP: Confederations and Route Reflectors (CCNP ENCOR / ENARSI)

Scoped strictly to Chapter 2: iBGP split-horizon rule, full-mesh session scaling
formula n\*(n-1)/2, BGP Confederations (RFC 5065, sub-autonomous systems,
private member ASNs, confederation eBGP vs. intra-sub-AS iBGP, attribute
preservation, bgp confederation identifier / peers), and BGP Route Reflectors
(RFC 4456, Clients vs. Non-Clients, Clusters, the 3 reflection forwarding rules,
ORIGINATOR_ID, and CLUSTER_LIST loop prevention).

## Q: Why does BGP enforce the iBGP Split-Horizon Rule inside an autonomous system?

* \[ \] Because iBGP uses UDP port 179 instead of TCP

* \[x\] Because iBGP does not modify the AS_PATH attribute, so AS_PATH cannot detect intra-AS routing loops

* \[ \] Because iBGP peers always use an Administrative Distance of 20

* \[ \] Because iBGP updates are flooded via multicast address 224.0.0.5

> Because iBGP leaves AS_PATH unchanged inside an AS, routers cannot rely on AS_PATH to spot internal loops and instead enforce the iBGP split-horizon rule.

Topic: iBGP Split-Horizon Rule
Ref: RFC 4271 / CCNP ENCOR

## Q: What does the iBGP Split-Horizon Rule prohibit a BGP router from doing?

* \[ \] Advertising routes learned via eBGP to an iBGP neighbor

* \[x\] Advertising routes learned from one iBGP neighbor to another iBGP neighbor

* \[ \] Installing iBGP routes into the local BGP table

* \[ \] Peering between loopback interfaces over an IGP

> Under standard iBGP split-horizon rules, a BGP speaker will never forward a prefix learned from one iBGP peer to another iBGP peer.

Topic: iBGP Split-Horizon Rule
Ref: RFC 4271 / CCNP ENARSI

## Q: What is the mathematical formula for calculating the number of iBGP peering sessions required in a full mesh of n routers?

* \[ \] n \* (n + 1)

* \[ \] 2 \* n - 1

* \[x\] n \* (n - 1) / 2

* \[ \] n^2

> A full mesh among n routers requires n \* (n - 1) / 2 peer-to-peer sessions because each of the n routers peers with the remaining (n - 1) routers.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR / ENARSI

## Q: How many iBGP peering sessions are required in a full mesh of 5 routers?

* \[ \] 5

* \[x\] 10

* \[ \] 15

* \[ \] 20

> Using n \* (n - 1) / 2 with n = 5 gives 5 \* 4 / 2 = 10 iBGP peering sessions.

Topic: Full-Mesh Scaling Formula
Ref: Chapter 2 / CCNP ENCOR

## Q: How many iBGP peering sessions are required in a full mesh of 10 routers?

* \[ \] 20

* \[x\] 45

* \[ \] 90

* \[ \] 100

> Using n \* (n - 1) / 2 with n = 10 gives 10 \* 9 / 2 = 45 iBGP peering sessions.

Topic: Full-Mesh Scaling Formula
Ref: Chapter 2 / CCNP ENCOR

## Q: How many iBGP peering sessions are required in a full mesh of 100 routers?

* \[ \] 495

* \[ \] 990

* \[x\] 4,950

* \[ \] 10,000

> Using n \* (n - 1) / 2 with n = 100 gives 100 \* 99 / 2 = 4,950 iBGP peering sessions, illustrating quadratic scaling overhead.

Topic: Full-Mesh Scaling Formula
Ref: Chapter 2 / CCNP ENARSI

## Q: Which two standard BGP mechanisms eliminate the requirement for a single flat iBGP full mesh across an entire autonomous system?

* \[x\] BGP Confederations

* \[x\] BGP Route Reflectors

* \[ \] OSPF Totally Stubby Areas

* \[ \] EIGRP Stub Routing

> Cisco IOS provides two standard mechanisms to overcome the iBGP full-mesh requirement: Confederations and Route Reflectors.

Topic: iBGP Scaling Mechanisms
Ref: RFC 5065 / RFC 4456 / CCNP ENCOR

## Q: How does a BGP Confederation partition a large autonomous system?

* \[ \] By splitting the AS into OSPF area 0 and non-backbone areas

* \[x\] By dividing the large AS into multiple smaller sub-autonomous systems (member ASNs)

* \[ \] By converting all iBGP sessions into RIPv2 broadcasts

* \[ \] By assigning every router a unique public IPv6 prefix

> A BGP confederation subdivides one large autonomous system into multiple smaller member sub-autonomous systems while presenting a single unified AS externally.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which ASN range is typically used to number member sub-autonomous systems inside a BGP confederation?

* \[ \] 1 to 1024

* \[ \] 1025 to 4096

* \[x\] 64512 to 65534 (private ASNs)

* \[ \] 65535 only

> Sub-autonomous systems inside a confederation are typically numbered using 16-bit private ASNs (64512–65534).

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: How does an external eBGP neighbor outside a BGP confederation view the confederation?

* \[ \] As separate independent public autonomous systems for each sub-AS

* \[x\] As a single unified autonomous system identified by the public confederation ASN

* \[ \] As an iBGP route reflector client

* \[ \] As an OSPF ASBR

> To external eBGP peers outside the confederation, internal sub-AS boundaries are hidden and the entire confederation appears as one unified public ASN.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Within a single member sub-AS of a BGP confederation, what peering topology is still required among BGP speakers?

* \[x\] A full iBGP mesh (or a Route Reflector within that sub-AS)

* \[ \] No BGP peering at all

* \[ \] External eBGP between every router in the same sub-AS

* \[ \] Multicast hello discovery on 224.0.0.5

> Within each individual member sub-AS, normal iBGP split-horizon rules still apply, requiring a full iBGP mesh or a Route Reflector inside that sub-AS.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: How do BGP peering sessions between different sub-ASNs inside the same confederation (Confederation eBGP) behave?

* \[x\] They lift the iBGP split-horizon restriction like eBGP while preserving iBGP attributes such as LOCAL_PREF, MED, and NEXT_HOP

* \[ \] They strip LOCAL_PREF and rewrite NEXT_HOP automatically just like external eBGP

* \[ \] They enforce strict iBGP split-horizon and block all routes between sub-ASNs

* \[ \] They assign an Administrative Distance of 200 to external ISP routes

> Confederation eBGP sessions act like eBGP for prefix propagation across sub-AS boundaries (lifting split horizon) while preserving internal attributes like LOCAL_PREF, MED, and NEXT_HOP.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Which three BGP attributes are preserved across Confederation eBGP peerings between member sub-ASNs?

* \[x\] LOCAL_PREF

* \[x\] MED

* \[x\] NEXT_HOP

* \[ \] OSPF Router ID

> Unlike standard external eBGP, confederation eBGP preserves LOCAL_PREF, MED, and NEXT_HOP across sub-AS boundaries.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Which two Cisco IOS commands are configured under the sub-AS BGP process to enable a BGP confederation?

* \[x\] `bgp confederation identifier <public-asn>`

* \[x\] `bgp confederation peers <peer-sub-asn>`

* \[ \] `bgp cluster-id <id>`

* \[ \] `neighbor <ip> route-reflector-client`

> Confederations use `bgp confederation identifier` to specify the external public ASN and `bgp confederation peers` to list adjacent member sub-ASNs.

Topic: BGP Confederation Configuration
Ref: CCNP ENARSI

## Q: On a router in Sub-AS 65001 belonging to public AS 65000 and peering with Sub-AS 65002, what is the purpose of `bgp confederation identifier 65000`?

* \[x\] It tells the router to present AS 65000 as its autonomous system number to external eBGP peers

* \[ \] It sets the router's BGP Router ID to 0.0.253.232

* \[ \] It forces all internal routes to use Administrative Distance 20

* \[ \] It configures R1 as a Route Reflector Client

> `bgp confederation identifier 65000` defines the single unified external ASN presented to peers outside the confederation.

Topic: BGP Confederation Configuration
Ref: CCNP ENARSI

## Q: On a router in Sub-AS 65001 peering with a neighbor in Sub-AS 65002 within the same confederation, why must `bgp confederation peers 65002` be configured?

* \[x\] So the router treats the session to Sub-AS 65002 as an internal confederation eBGP peering rather than an external eBGP peering

* \[ \] So the router drops all routes from Sub-AS 65002

* \[ \] So the router converts TCP port 179 to UDP port 179

* \[ \] So the router disables AS_PATH loop detection

> Listing 65002 under `bgp confederation peers` identifies AS 65002 as a member sub-AS of the same confederation so internal attributes are preserved.

Topic: BGP Confederation Configuration
Ref: RFC 5065 / CCNP ENARSI

## Q: How does a BGP Route Reflector solve the iBGP full-mesh problem without subdividing the AS into sub-ASNs?

* \[x\] By allowing designated Route Reflector routers to selectively relax the iBGP split-horizon rule and reflect routes to/from Clients

* \[ \] By changing all internal routers to use different public ASNs

* \[ \] By redistributing all BGP routes into OSPF Area 0

* \[ \] By disabling TCP port 179 on non-client routers

> A Route Reflector eliminates the need for a full mesh among all iBGP routers by selectively reflecting routes between Clients and Non-Clients within the same AS.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: In a Route Reflector topology, what are the two categories of iBGP peers connected to a Route Reflector?

* \[x\] Route Reflector Clients

* \[x\] Non-Client iBGP peers

* \[ \] Confederation sub-AS peers

* \[ \] OSPF Area Border peers

> An RR categorizes its iBGP neighbors into Route Reflector Clients (explicitly configured) and Non-Client peers (standard iBGP neighbors).

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: What constitutes a "Cluster" in a BGP Route Reflector design?

* \[x\] A Route Reflector together with its configured Route Reflector Clients

* \[ \] Only external eBGP peers in different ASNs

* \[ \] A group of Layer 2 switches running VTP

* \[ \] Two routers connected by a point-to-point serial link without BGP

> A Route Reflector and its associated Clients together form a Route Reflector Cluster.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: In a topology with 1 Route Reflector and 4 Route Reflector Clients (5 routers total), how many iBGP peering sessions are required?

* \[ \] 10

* \[x\] 4

* \[ \] 5

* \[ \] 8

> Instead of 5 \* 4 / 2 = 10 full-mesh sessions, each of the 4 Clients peers only with the Route Reflector, requiring just 4 iBGP sessions.

Topic: BGP Route Reflectors
Ref: Chapter 2 / CCNP ENCOR

## Q: On which router is the `neighbor <ip> route-reflector-client` command configured?

* \[x\] Only on the Route Reflector, pointing toward each Client's neighbor IP

* \[ \] Only on the Client routers, pointing toward the Route Reflector

* \[ \] On external eBGP ISP routers

* \[ \] On both the Route Reflector and every Client

> Route Reflector Clients do not need special configuration; `neighbor <ip> route-reflector-client` is configured solely on the Route Reflector.

Topic: Route Reflector Configuration
Ref: CCNP ENCOR / ENARSI

## Q: Rule 1 of Route Reflection: When a Route Reflector receives a route from a Non-Client iBGP peer, to whom does it reflect that route?

* \[x\] To all Route Reflector Clients only (not to other Non-Clients)

* \[ \] To all Non-Clients only (not to Clients)

* \[ \] To both Clients and all other Non-Clients

* \[ \] To nobody; routes from Non-Clients are never reflected

> Routes learned from a Non-Client iBGP peer are reflected only to Clients; standard split-horizon still prevents forwarding between two Non-Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Rule 2 of Route Reflection: When a Route Reflector receives a route from a Route Reflector Client, to whom does it reflect that route?

* \[x\] To all other Clients and all Non-Client iBGP peers (and external eBGP peers)

* \[ \] To other Clients only, never to Non-Clients

* \[ \] To Non-Clients only, never to other Clients

* \[ \] Only back to the originating Client

> Routes learned from a Client are reflected to all other Clients, all Non-Client iBGP peers, and advertised to eBGP peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Rule 3 of Route Reflection: When a Route Reflector receives a route from an eBGP peer, to whom does it advertise that route?

* \[x\] To all Clients, all Non-Client iBGP peers, and other eBGP peers

* \[ \] To Clients only

* \[ \] To Non-Clients only

* \[ \] Only to routers in a different confederation sub-AS

> Routes learned from an eBGP peer are advertised to all Clients, all Non-Clients, and other eBGP peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Why do Non-Client iBGP peers in an AS still require a full mesh among themselves (and the Route Reflector)?

* \[x\] Because a Route Reflector does not reflect routes learned from one Non-Client to another Non-Client

* \[ \] Because Non-Clients use eBGP with TTL 1

* \[ \] Because Non-Clients cannot receive routes learned from Clients

* \[ \] Because Non-Clients have an Administrative Distance of 20

> Since an RR will not reflect routes between Non-Clients, Non-Clients must remain fully meshed with each other to maintain complete reachability.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two optional non-transitive BGP attributes are introduced to prevent routing loops in Route Reflector designs?

* \[x\] ORIGINATOR_ID

* \[x\] CLUSTER_LIST

* \[ \] AS_CONFED_SEQUENCE

* \[ \] WEIGHT

> BGP uses ORIGINATOR_ID and CLUSTER_LIST to detect and prevent routing loops when Route Reflectors reflect routes.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What value is recorded in the `ORIGINATOR_ID` attribute by a Route Reflector?

* \[x\] The BGP Router ID of the local router that originally injected/advertised the route into the AS

* \[ \] The ASN of the external ISP that originated the prefix

* \[ \] The IP address of the directly connected serial interface

* \[ \] The Administrative Distance of the IGP

> ORIGINATOR_ID is a 4-byte attribute set by the first RR to the BGP Router ID of the route's originator within the local AS.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens if a BGP router receives a reflected route whose `ORIGINATOR_ID` matches its own BGP Router ID?

* \[x\] The router discards/ignores the update to prevent a routing loop

* \[ \] The router installs the route with an Administrative Distance of 1

* \[ \] The router prepends its Router ID to AS_PATH

* \[ \] The router clears the CLUSTER_LIST attribute

> If a router receives a route with its own Router ID in ORIGINATOR_ID, it recognizes the route looped back and discards it.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What does the `CLUSTER_LIST` attribute contain?

* \[x\] The sequence of Cluster IDs that a reflected route has traversed

* \[ \] A list of all VLANs configured on the Route Reflector

* \[ \] The OSPF area IDs traversed by the packet

* \[ \] The TCP sequence numbers of the BGP session

> Each Route Reflector prepends its Cluster ID to CLUSTER_LIST when reflecting a route, creating a path history of clusters traversed.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What action does a Route Reflector take if it receives an update whose `CLUSTER_LIST` already contains its own Cluster ID?

* \[x\] It discards the update to prevent a routing loop between redundant Route Reflectors

* \[ \] It appends its Cluster ID a second time and forwards it to all Clients

* \[ \] It strips the ORIGINATOR_ID attribute

* \[ \] It converts the route into an eBGP route

> Seeing its own Cluster ID in CLUSTER_LIST indicates a loop across Route Reflectors, so the RR immediately discards the route.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What is the default Cluster ID used by a Route Reflector if `bgp cluster-id` is not explicitly configured?

* \[x\] The Route Reflector's own BGP Router ID

* \[ \] 0.0.0.0

* \[ \] 255.255.255.255

* \[ \] The local Autonomous System Number

> By default, an RR uses its own BGP Router ID as its Cluster ID unless overridden with `bgp cluster-id`.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements accurately compare BGP Confederations and BGP Route Reflectors?

* \[x\] Confederations subdivide an AS into multiple sub-ASNs; Route Reflectors keep a single flat AS

* \[x\] Both mechanisms eliminate the need for a single flat iBGP full mesh across all routers in a large AS

* \[ \] Confederations require no BGP configuration on internal border routers

* \[ \] Route Reflectors require every client to use a different ASN

> Both scale iBGP beyond a flat full mesh: Confederations partition the AS into member sub-ASNs, while Route Reflectors operate within a single AS using Clients and Non-Clients.

Topic: Confederations vs. Route Reflectors
Ref: RFC 5065 / RFC 4456 / CCNP ENARSI

## Q: Which attribute type category do `ORIGINATOR_ID` and `CLUSTER_LIST` belong to?

* \[x\] Optional non-transitive

* \[ \] Well-known mandatory

* \[ \] Well-known discretionary

* \[ \] Optional transitive

> ORIGINATOR_ID and CLUSTER_LIST are optional non-transitive attributes used strictly inside the local autonomous system and never passed to external eBGP peers.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Why are `ORIGINATOR_ID` and `CLUSTER_LIST` stripped before a route is advertised to an external eBGP neighbor?

* \[x\] Because they are optional non-transitive intra-AS loop-prevention attributes relevant only within the local AS

* \[ \] Because external eBGP neighbors do not support TCP port 179

* \[ \] Because eBGP uses an Administrative Distance of 20

* \[ \] Because external peers use OSPF instead of BGP

> Optional non-transitive attributes are scoped to the local AS and are not propagated across eBGP boundaries to external autonomous systems.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: How many iBGP peering sessions are needed in a full mesh of 6 routers?

* \[ \] 6

* \[ \] 12

* \[x\] 15

* \[ \] 30

> Using n \* (n - 1) / 2 with n = 6 yields 6 \* 5 / 2 = 15 iBGP sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP peering sessions are needed in a full mesh of 8 routers?

* \[ \] 16

* \[x\] 28

* \[ \] 56

* \[ \] 64

> Using n \* (n - 1) / 2 with n = 8 yields 8 \* 7 / 2 = 28 iBGP sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: In a Confederation topology with Sub-AS 65001 (3 routers: R1, R2, R3) and Sub-AS 65002 (2 routers: R4, R5) connected by one Confederation eBGP link between R3 and R4, how many total BGP peering sessions exist inside the confederation?

* \[ \] 10

* \[x\] 5

* \[ \] 3

* \[ \] 8

> Sub-AS 65001 has 3 \* 2 / 2 = 3 iBGP sessions, Sub-AS 65002 has 2 \* 1 / 2 = 1 iBGP session, plus 1 Confederation eBGP session between R3 and R4 = 5 total sessions (compared to 10 in a 5-router full mesh).

Topic: BGP Confederations
Ref: Chapter 2 / CCNP ENARSI

## Q: What happens when a Route Reflector receives a route from Client A and has two other Clients (Client B and Client C) plus one Non-Client (Router D)?

* \[x\] The Route Reflector reflects the route to Client B, Client C, and Non-Client Router D

* \[ \] The Route Reflector reflects the route only to Non-Client Router D

* \[ \] The Route Reflector reflects the route only to Client B and Client C

* \[ \] The Route Reflector drops the route due to iBGP split horizon

> Routes learned from a Client are reflected to all other Clients (B and C) and all Non-Client peers (D).

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens when a Route Reflector receives a route from Non-Client A and has two Clients (Client B and Client C) plus another Non-Client (Non-Client D)?

* \[x\] The Route Reflector reflects the route to Client B and Client C, but does NOT reflect it to Non-Client D

* \[ \] The Route Reflector reflects the route to Non-Client D only

* \[ \] The Route Reflector reflects the route to Client B, Client C, and Non-Client D

* \[ \] The Route Reflector drops the route completely

> A Route Reflector reflects routes from a Non-Client only to its Clients, never to other Non-Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: When does a Route Reflector attach `ORIGINATOR_ID` and `CLUSTER_LIST` to a route?

* \[x\] When the Route Reflector reflects an iBGP-learned route to another iBGP peer

* \[ \] When an external ISP advertises a route over eBGP

* \[ \] When a router originates a route via the `network` command before any reflection occurs

* \[ \] When OSPF redistributes a static route

> ORIGINATOR_ID and CLUSTER_LIST are added when a Route Reflector reflects a route within the AS.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Why do redundant Route Reflectors within the same cluster typically get configured with the same `bgp cluster-id`?

* \[x\] So if one RR reflects a route to the other RR in the same cluster, the second RR sees its own Cluster ID in CLUSTER_LIST and drops the duplicate update

* \[ \] So both RRs share the exact same IPv4 loopback address

* \[ \] So external eBGP peers use Administrative Distance 10

* \[ \] So Clients do not need TCP port 179

> Sharing the same Cluster ID on redundant RRs in one cluster causes an RR to drop updates already reflected by its cluster partner, saving memory and preventing loops.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which command configures a custom Cluster ID on a Cisco IOS Route Reflector?

* \[x\] `bgp cluster-id <cluster-id>`

* \[ \] `bgp confederation identifier <cluster-id>`

* \[ \] `neighbor <ip> cluster-client`

* \[ \] `ip bgp cluster <cluster-id>`

> Under `router bgp <asn>`, `bgp cluster-id` explicitly sets the Route Reflector's Cluster ID.

Topic: Route Reflector Configuration
Ref: CCNP ENARSI

## Q: Which statement about Confederation eBGP NEXT_HOP behavior is true?

* \[x\] Confederation eBGP preserves the NEXT_HOP attribute across sub-AS boundaries by default, just like iBGP

* \[ \] Confederation eBGP automatically rewrites NEXT_HOP to 0.0.0.0

* \[ \] Confederation eBGP always rewrites NEXT_HOP to the peering interface IP like external eBGP

* \[ \] Confederation eBGP removes NEXT_HOP completely

> Because member sub-ASNs share a single underlying IGP within the confederation, Confederation eBGP preserves NEXT_HOP across sub-AS peerings by default.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Which statement about Confederation eBGP `LOCAL_PREF` behavior is true?

* \[x\] LOCAL_PREF is preserved and carried across Confederation eBGP peerings between sub-ASNs

* \[ \] LOCAL_PREF is stripped on all Confederation eBGP updates

* \[ \] LOCAL_PREF is reset to 0 on every sub-AS boundary

* \[ \] LOCAL_PREF is replaced by OSPF cost

> Confederation eBGP preserves LOCAL_PREF across sub-AS boundaries so unified outbound exit policies work across the entire confederation.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Which statement about Confederation eBGP `MED` behavior is true?

* \[x\] MED is preserved across Confederation eBGP peerings between member sub-ASNs

* \[ \] MED is always removed between member sub-ASNs

* \[ \] MED is converted into Administrative Distance

* \[ \] MED causes Confederation eBGP sessions to reset

> MED is preserved across Confederation eBGP sessions within the confederation.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: What happens to the iBGP split-horizon restriction on a Confederation eBGP session between Sub-AS 65001 and Sub-AS 65002?

* \[x\] It is lifted, allowing routes learned via iBGP in Sub-AS 65001 to be advertised across to Sub-AS 65002

* \[ \] It remains strictly enforced, blocking all iBGP routes from crossing to Sub-AS 65002

* \[ \] It applies only to IPv6 prefixes

* \[ \] It forces all routers in Sub-AS 65001 to peer directly with all routers in Sub-AS 65002

> Confederation eBGP sessions behave like eBGP with respect to route propagation, lifting the iBGP split-horizon restriction between member sub-ASNs.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Can a Route Reflector be used *inside* a member sub-AS of a BGP Confederation?

* \[x\] Yes; a member sub-AS can use either a full iBGP mesh or a Route Reflector to scale internally

* \[ \] No; RFC 5065 strictly forbids Route Reflectors inside a confederation

* \[ \] Yes, but only if eBGP is disabled on all border routers

* \[ \] No; Route Reflectors only work with RIPv2

> Within each sub-AS of a confederation, routers must either form a full iBGP mesh or deploy a Route Reflector.

Topic: Confederations & Route Reflectors
Ref: RFC 5065 / CCNP ENARSI

## Q: Why is a full iBGP mesh problematic as the number of routers n grows large?

* \[x\] The number of sessions grows quadratically according to n \* (n - 1) / 2, consuming CPU, memory, and configuration overhead

* \[ \] TCP port 179 only allows 4 concurrent connections per router

* \[ \] iBGP stops working if more than 5 routers exist in an AS

* \[ \] Administrative Distance increases by 1 for every peer

> Because sessions scale as n \* (n - 1) / 2, large networks face excessive TCP sessions, duplicate update replication, and complex configuration management.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR / ENARSI

## Q: In a Route Reflector cluster, does a Route Reflector modify standard BGP path attributes such as `NEXT_HOP`, `LOCAL_PREF`, `AS_PATH`, or `MED` when reflecting a route?

* \[x\] No; a Route Reflector preserves those attributes and only adds ORIGINATOR_ID and CLUSTER_LIST

* \[ \] Yes; a Route Reflector prepends its ASN to AS_PATH on every reflected route

* \[ \] Yes; a Route Reflector resets LOCAL_PREF to 0

* \[ \] Yes; a Route Reflector always rewrites NEXT_HOP to 127.0.0.1

> A Route Reflector should not alter standard attributes like NEXT_HOP, LOCAL_PREF, AS_PATH, or MED during reflection; it simply reflects the best path with ORIGINATOR_ID and CLUSTER_LIST.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Does a Route Reflector reflect *all* paths in its BGP table for a prefix, or only its *best* path?

* \[x\] Only the best path selected by the Route Reflector's BGP best-path algorithm

* \[ \] Every single valid and invalid path in the BGP Loc-RIB

* \[ \] Only paths with an Administrative Distance of 20

* \[ \] Only paths learned from Non-Clients

> By standard BGP rules (RFC 4456), a Route Reflector reflects only the single best path for each prefix.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: If a Route Reflector is placed in the physical forwarding path versus out-of-band (control plane only), how does it handle data-plane packets?

* \[x\] Route reflection only affects BGP control-plane route distribution; data-plane forwarding still follows the BGP NEXT_HOP resolved via the IGP

* \[ \] All data traffic is forced through the Route Reflector even if NEXT_HOP points elsewhere

* \[ \] Data-plane packets are encapsulated in TCP port 179

* \[ \] Route Reflectors drop all non-BGP transit traffic

> Route reflection operates purely in the control plane; actual packet forwarding follows the NEXT_HOP IP address (which remains the original edge router unless changed).

Topic: BGP Route Reflectors
Ref: CCNP ENARSI

## Q: Which two statements accurately describe Route Reflector Clients?

* \[x\] They are iBGP neighbors explicitly configured with `neighbor <ip> route-reflector-client` on the Route Reflector

* \[x\] Routes learned from a Client can be reflected by the RR to other Clients and to Non-Clients

* \[ \] They must be configured with `bgp reflector-server` on every client router

* \[ \] They belong to a different public ASN than the Route Reflector

> Clients are iBGP peers in the same AS designated on the RR via `neighbor <ip> route-reflector-client`, and routes from a Client are reflected to both other Clients and Non-Clients.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements accurately describe Non-Client iBGP peers in a Route Reflector design?

* \[x\] They are standard iBGP peers of the Route Reflector that are NOT configured as route-reflector-client

* \[x\] Routes learned from a Non-Client are reflected by the RR only to Clients, not to other Non-Clients

* \[ \] They automatically receive routes from all other Non-Clients through the RR

* \[ \] They use eBGP with TTL 1 to reach the RR

> Non-Clients are standard iBGP peers; the RR reflects routes from a Non-Client only to Clients, so Non-Clients must remain meshed with one another.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Which RFC specifies BGP Route Reflection?

* \[ \] RFC 2328

* \[x\] RFC 4456

* \[ \] RFC 5065

* \[ \] RFC 6996

> RFC 4456 defines BGP Route Reflection as an alternative to full-mesh iBGP.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Which RFC specifies Autonomous System Confederations for BGP?

* \[ \] RFC 4271

* \[ \] RFC 4456

* \[x\] RFC 5065

* \[ \] RFC 791

> RFC 5065 defines Autonomous System Confederations for BGP.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: How many iBGP sessions are required in a full mesh of 4 routers?

* \[ \] 4

* \[x\] 6

* \[ \] 8

* \[ \] 12

> Using n \* (n - 1) / 2 with n = 4 gives 4 \* 3 / 2 = 6 iBGP sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are required in a full mesh of 7 routers?

* \[ \] 14

* \[x\] 21

* \[ \] 42

* \[ \] 49

> Using n \* (n - 1) / 2 with n = 7 gives 7 \* 6 / 2 = 21 iBGP sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are required in a full mesh of 12 routers?

* \[ \] 24

* \[x\] 66

* \[ \] 132

* \[ \] 144

> Using n \* (n - 1) / 2 with n = 12 gives 12 \* 11 / 2 = 66 iBGP sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: In a Confederation design, which ASN is configured in the `router bgp <asn>` global command on a member router?

* \[x\] The router's local member sub-ASN (e.g., 65001)

* \[ \] The external public confederation ASN (e.g., 65000)

* \[ \] The ISP's external ASN (e.g., 65100)

* \[ \] Always AS 1

> The BGP process is initialized with the router's local member sub-ASN, while `bgp confederation identifier` specifies the external public ASN.

Topic: BGP Confederation Configuration
Ref: RFC 5065 / CCNP ENARSI

## Q: In a Confederation design, what happens if you forget to configure `bgp confederation peers <sub-asn>` on two routers in different sub-ASNs?

* \[x\] They treat each other as standard external eBGP peers rather than internal confederation peers, altering external attributes and presenting the sub-ASN externally

* \[ \] They automatically form an OSPF adjacency instead

* \[ \] They form a Route Reflector cluster automatically

* \[ \] They assign Administrative Distance 200 to all eBGP routes

> Without `bgp confederation peers`, routers in different sub-ASNs treat the session as standard external eBGP rather than intra-confederation eBGP.

Topic: BGP Confederation Configuration
Ref: RFC 5065 / CCNP ENARSI

## Q: Why is a single underlying IGP (such as OSPF or IS-IS) typically run across all member sub-ASNs inside a BGP confederation?

* \[x\] Because Confederation eBGP preserves NEXT_HOP by default, so all routers across sub-ASNs need IGP reachability to the edge next-hop addresses

* \[ \] Because Confederations disable TCP port 179

* \[ \] Because OSPF is required to assign private ASNs

* \[ \] Because iBGP cannot carry IPv4 prefixes without OSPF

> Since Confederation eBGP preserves NEXT_HOP across sub-AS boundaries, running a common IGP ensures next-hop IP addresses remain reachable throughout the confederation.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Which two statements about `ORIGINATOR_ID` are true?

* \[x\] It carries the BGP Router ID of the local router that originated the route into the AS

* \[x\] If a router receives a route with its own Router ID in ORIGINATOR_ID, it discards the route

* \[ \] It lists every ASN traversed on the public Internet

* \[ \] It is modified at every router hop along the path

> ORIGINATOR_ID stores the Router ID of the route's originator in the local AS and causes that router to discard the update if it loops back.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about `CLUSTER_LIST` are true?

* \[x\] Each Route Reflector prepends its Cluster ID to CLUSTER_LIST when reflecting a route

* \[x\] If a Route Reflector sees its own Cluster ID already in CLUSTER_LIST, it discards the update

* \[ \] External eBGP peers use CLUSTER_LIST to calculate MED

* \[ \] CLUSTER_LIST is mandatory in every eBGP Open message

> CLUSTER_LIST records the sequence of Cluster IDs traversed during reflection and prevents loops between Route Reflectors.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What is hierarchical route reflection?

* \[x\] A design where a Route Reflector itself acts as a Route Reflector Client of another higher-level Route Reflector

* \[ \] A design where every router peers with every external ISP

* \[ \] A design that replaces BGP with RIPv2

* \[ \] A design where all routers share the same IP address

> Route Reflectors can be stacked hierarchically by configuring one RR as a Client of an upper-tier Route Reflector.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Which statement accurately explains why iBGP Split-Horizon exists?

* \[x\] To prevent routing loops inside an AS because iBGP does not add the local ASN to AS_PATH

* \[ \] To prevent eBGP neighbors from peering over serial links

* \[ \] To lower iBGP Administrative Distance from 200 to 20

* \[ \] To force routers to use UDP port 179

> Because iBGP leaves AS_PATH unmodified inside the AS, split horizon prevents iBGP-to-iBGP re-advertisement loops.

Topic: iBGP Split-Horizon Rule
Ref: RFC 4271 / CCNP ENCOR

## Q: If Router R1 is a Route Reflector with Clients R2 and R3, and Non-Client R4, which peerings are required for full reachability?

* \[x\] R1 peers with R2, R3, and R4 (3 sessions total; R2 and R3 do not need to peer with each other or with R4)

* \[ \] All 4 routers must still form a 6-session full mesh

* \[ \] R2 and R3 must peer with R4, but R1 does not peer with R4

* \[ \] Only R2 and R3 peer with each other

> R1 reflects routes between Clients (R2, R3) and Non-Client (R4), so only 3 sessions (R1–R2, R1–R3, R1–R4) are needed instead of 6.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: Suppose Router R1 is a Route Reflector with Client R2, and two Non-Clients R3 and R4. Which peerings are required for full reachability?

* \[x\] R1 peers with R2, R3, and R4, PLUS R3 and R4 must peer directly with each other (4 sessions total)

* \[ \] Only R1 peers with R2, R3, and R4 (3 sessions total; R3 and R4 do not need to peer)

* \[ \] R2 must peer with R3 and R4 directly

* \[ \] No sessions are needed because OSPF carries all BGP attributes

> Because R1 will not reflect routes from Non-Client R3 to Non-Client R4, Non-Clients R3 and R4 must peer directly with each other while Client R2 only peers with R1.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: In a Confederation, what happens when Sub-AS 65001 advertises an iBGP-learned route across a Confederation eBGP link to Sub-AS 65002?

* \[x\] The route is permitted across the sub-AS boundary because Confederation eBGP lifts iBGP split-horizon restrictions

* \[ \] The route is blocked by iBGP split horizon

* \[ \] The route's LOCAL_PREF is stripped

* \[ \] The route's Administrative Distance becomes 20 on Sub-AS 65002

> Confederation eBGP sessions lift the iBGP split-horizon restriction between member sub-ASNs while preserving internal attributes.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Which two statements about private ASNs in Confederations are true?

* \[x\] Private ASNs (64512–65534) are typically assigned to member sub-ASNs

* \[x\] External peers outside the confederation do not see the private member sub-ASNs

* \[ \] Private ASNs must be advertised to all public Internet root servers

* \[ \] Private ASNs have an Administrative Distance of 1

> Member sub-ASNs typically use private ASNs (64512–65534) and are hidden behind the single public confederation identifier externally.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: What is the session count for a full iBGP mesh of 20 routers?

* \[ \] 40

* \[x\] 190

* \[ \] 380

* \[ \] 400

> Using n \* (n - 1) / 2 with n = 20 gives 20 \* 19 / 2 = 190 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: What is the session count for a full iBGP mesh of 50 routers?

* \[ \] 100

* \[ \] 250

* \[x\] 1,225

* \[ \] 2,450

> Using n \* (n - 1) / 2 with n = 50 gives 50 \* 49 / 2 = 1,225 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which command on a Route Reflector designates neighbor `10.1.1.2` as a Route Reflector Client?

* \[x\] `neighbor 10.1.1.2 route-reflector-client`

* \[ \] `neighbor 10.1.1.2 confederation-client`

* \[ \] `bgp client 10.1.1.2`

* \[ \] `route-reflector neighbor 10.1.1.2`

> Inside `router bgp <asn>`, `neighbor <ip> route-reflector-client` configures that iBGP peer as a Client of the Route Reflector.

Topic: Route Reflector Configuration
Ref: CCNP ENCOR / ENARSI

## Q: What does a Route Reflector do when it receives a prefix from an eBGP neighbor?

* \[x\] Advertises it to all Clients, all Non-Client iBGP peers, and other eBGP peers

* \[ \] Advertises it only to Clients

* \[ \] Advertises it only to Non-Clients

* \[ \] Drops it unless `bgp cluster-id` is set

> eBGP-learned routes are advertised to all Clients, all Non-Clients, and other eBGP peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Why is `ORIGINATOR_ID` needed in addition to `CLUSTER_LIST` for Route Reflector loop prevention?

* \[x\] Because a route might loop back to the originating non-RR router within the same cluster before crossing a second cluster

* \[ \] Because CLUSTER_LIST is only used in OSPF

* \[ \] Because ORIGINATOR_ID sets the TCP window size

* \[ \] Because CLUSTER_LIST is stripped by Clients

> ORIGINATOR_ID protects the originating router itself from accepting a reflected copy of its own route, while CLUSTER_LIST prevents loops across multiple Route Reflector clusters.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements accurately describe how Confederations scale iBGP?

* \[x\] A large AS is split into smaller sub-autonomous systems (member ASNs)

* \[x\] Peerings between sub-ASNs act like eBGP for route propagation while preserving internal attributes like LOCAL_PREF, MED, and NEXT_HOP

* \[ \] Every router in the confederation uses a different public IPv4 address for its ASN

* \[ \] Confederations eliminate TCP port 179

> Confederations partition a large AS into sub-ASNs where inter-sub-AS sessions propagate routes across boundaries while retaining iBGP policy attributes.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which statement is true if a Route Reflector receives a route from Client 1, and Client 2 is also connected to the same Route Reflector?

* \[x\] The Route Reflector reflects the route from Client 1 to Client 2

* \[ \] The Route Reflector blocks the route because both are Clients

* \[ \] Client 1 must also configure `route-reflector-client` pointing to Client 2

* \[ \] The Route Reflector prepends its ASN to AS_PATH

> Routes received from one Client are reflected to all other Clients (as well as Non-Clients).

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens when a Route Reflector receives a route from Non-Client 1, and Non-Client 2 is also connected to the same Route Reflector?

* \[x\] The Route Reflector does NOT reflect the route from Non-Client 1 to Non-Client 2

* \[ \] The Route Reflector reflects the route to Non-Client 2

* \[ \] The Route Reflector converts Non-Client 2 into a Client automatically

* \[ \] The Route Reflector prepends its Cluster ID to AS_PATH

> Routes received from a Non-Client are reflected only to Clients, never to other Non-Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: In a BGP Confederation, how are sub-ASNs represented in `AS_PATH` inside the confederation?

* \[x\] Inside an AS_CONFED_SEQUENCE segment (shown in parentheses in `show ip bgp`) so member sub-ASNs can detect intra-confederation loops

* \[ \] They are never recorded anywhere inside the confederation

* \[ \] They are converted into OSPF cost metrics

* \[ \] They are appended to the IPv4 subnet mask

> Member sub-ASNs are recorded in `AS_CONFED_SEQUENCE` (displayed in parentheses) for loop detection inside the confederation and stripped when leaving the confederation.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: What happens to `AS_CONFED_SEQUENCE` when a confederation border router advertises a prefix to an external eBGP peer?

* \[x\] The confederation sequence is stripped and only the public confederation identifier ASN is prepended

* \[ \] All private member sub-ASNs are advertised publicly to the Internet

* \[ \] The external eBGP peer drops the route

* \[ \] The route's Administrative Distance becomes 200

> Before advertising to external eBGP peers, the border router strips `AS_CONFED_SEQUENCE` and prepends only the public confederation identifier ASN.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which two statements about Route Reflector Clusters are true?

* \[x\] A Cluster consists of a Route Reflector and its Clients

* \[x\] By default, a Route Reflector's Cluster ID equals its BGP Router ID unless configured with `bgp cluster-id`

* \[ \] A Cluster must contain at least three different public ASNs

* \[ \] Non-Client peers are members of the RR's Cluster

> A Cluster comprises an RR and its Clients, and defaults to using the RR's BGP Router ID as its Cluster ID.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Why is a Route Reflector often simpler to migrate to than a BGP Confederation in an existing single-AS network?

* \[x\] Because Route Reflectors do not require renumbering routers into new sub-ASNs or reconfiguring neighbor `remote-as` statements on Clients

* \[ \] Because Route Reflectors do not use TCP port 179

* \[ \] Because Confederations do not support IPv4

* \[ \] Because Route Reflectors require no configuration on any router

> Deploying a Route Reflector keeps all routers in the existing ASN and only requires adding `route-reflector-client` on the RR, whereas Confederations require configuring sub-ASNs and `bgp confederation` commands.

Topic: Confederations vs. Route Reflectors
Ref: CCNP ENARSI

## Q: How many iBGP sessions are required in a full mesh of 3 routers?

* \[ \] 2

* \[x\] 3

* \[ \] 6

* \[ \] 9

> Using n \* (n - 1) / 2 with n = 3 gives 3 \* 2 / 2 = 3 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are required in a full mesh of 9 routers?

* \[ \] 18

* \[x\] 36

* \[ \] 72

* \[ \] 81

> Using n \* (n - 1) / 2 with n = 9 gives 9 \* 8 / 2 = 36 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: What happens if a Route Reflector receives an update containing its own Cluster ID in `CLUSTER_LIST`?

* \[x\] It rejects/discards the update to prevent a routing loop

* \[ \] It sets LOCAL_PREF to 200 and forwards it

* \[ \] It removes its Cluster ID and forwards it to eBGP peers

* \[ \] It resets its BGP Router ID

> Detecting its own Cluster ID in `CLUSTER_LIST` signals a loop, causing the RR to discard the update.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens if a router receives an update containing its own BGP Router ID in `ORIGINATOR_ID`?

* \[x\] It rejects/discards the update to prevent a routing loop

* \[ \] It installs it with Administrative Distance 0

* \[ \] It forwards it to all Non-Clients

* \[ \] It clears AS_PATH

> Seeing its own Router ID in `ORIGINATOR_ID` means its own originated route looped back, so the router discards it.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which three forwarding rules govern a BGP Route Reflector?

* \[x\] Learned from Non-Client: reflect to Clients only

* \[x\] Learned from Client: reflect to all other Clients and all Non-Clients

* \[x\] Learned from eBGP: advertise to all Clients, all Non-Clients, and other eBGP peers

* \[ \] Learned from Non-Client: reflect to all other Non-Clients only

> The three RR rules are: Non-Client -> Clients only; Client -> all other Clients + all Non-Clients; eBGP -> all Clients + all Non-Clients + eBGP.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about BGP Confederations are true?

* \[x\] Inside each sub-AS, routers must form a full iBGP mesh or use a Route Reflector

* \[x\] Between different sub-ASNs, Confederation eBGP lifts iBGP split-horizon restrictions while preserving LOCAL_PREF, MED, and NEXT_HOP

* \[ \] Confederation eBGP strips LOCAL_PREF between sub-ASNs

* \[ \] External eBGP peers see all internal sub-ASNs

> Sub-ASNs require internal full-mesh or RR scaling, while Confederation eBGP propagates routes across sub-AS boundaries with LOCAL_PREF, MED, and NEXT_HOP intact.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which command specifies adjacent member sub-ASNs in a BGP confederation configuration?

* \[x\] `bgp confederation peers <asn-list>`

* \[ \] `bgp confederation identifier <public-asn>`

* \[ \] `neighbor <ip> route-reflector-client`

* \[ \] `bgp cluster-id <id>`

> `bgp confederation peers` lists the peer sub-autonomous systems belonging to the same confederation.

Topic: BGP Confederation Configuration
Ref: CCNP ENARSI

## Q: Which command specifies the external public ASN in a BGP confederation configuration?

* \[x\] `bgp confederation identifier <public-asn>`

* \[ \] `bgp confederation peers <asn-list>`

* \[ \] `bgp router-id <id>`

* \[ \] `network <prefix> mask <mask>`

> `bgp confederation identifier` sets the external ASN presented to external eBGP peers outside the confederation.

Topic: BGP Confederation Configuration
Ref: CCNP ENARSI

## Q: In a Route Reflector design, why is `neighbor <ip> next-hop-self` NOT typically configured on the Route Reflector for routes reflected between iBGP Clients?

* \[x\] Because the original internal advertising router's NEXT_HOP is already reachable via the internal IGP, and changing it on an out-of-band RR could force suboptimal traffic paths through the RR

* \[ \] Because `next-hop-self` is illegal in Cisco IOS when Route Reflectors exist

* \[ \] Because Clients automatically set NEXT_HOP to 0.0.0.0

* \[ \] Because Route Reflectors strip NEXT_HOP

> Preserving NEXT_HOP during reflection keeps data-plane traffic on the optimal IGP shortest path directly to the originating edge router rather than detouring through the RR.

Topic: BGP Route Reflectors
Ref: CCNP ENARSI

## Q: Which statement about iBGP full-mesh scaling is true?

* \[x\] Without Confederations or Route Reflectors, every iBGP router in an AS must peer with every other iBGP router due to the iBGP split-horizon rule

* \[ \] Without Confederations or Route Reflectors, iBGP routers automatically reflect routes after 60 seconds

* \[ \] Full-mesh iBGP requires only n - 1 total sessions across the entire AS

* \[ \] iBGP split horizon only applies when Administrative Distance is 20

> Because iBGP split horizon prevents re-advertising iBGP routes to other iBGP peers, a full mesh of n \* (n - 1) / 2 sessions is required unless Confederations or Route Reflectors are deployed.

Topic: iBGP Split-Horizon Rule
Ref: RFC 4271 / CCNP ENCOR

## Q: How many iBGP sessions are required in a full mesh of 15 routers?

* \[ \] 30

* \[x\] 105

* \[ \] 210

* \[ \] 225

> Using n \* (n - 1) / 2 with n = 15 yields 15 \* 14 / 2 = 105 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are required in a full mesh of 30 routers?

* \[ \] 60

* \[x\] 435

* \[ \] 870

* \[ \] 900

> Using n \* (n - 1) / 2 with n = 30 yields 30 \* 29 / 2 = 435 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: In a Route Reflector cluster, what happens when Client 1 advertises a route to the Route Reflector?

* \[x\] The RR reflects the route to all other Clients and all Non-Client iBGP peers (and advertises it to eBGP peers)

* \[ \] The RR drops the route unless Client 1 is in a different ASN

* \[ \] The RR reflects the route only to Non-Clients

* \[ \] The RR prepends its Cluster ID to AS_PATH

> Routes received from a Client are reflected to all other Clients, all Non-Client peers, and advertised to eBGP peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: In a Route Reflector cluster, what happens when Non-Client 1 advertises a route to the Route Reflector?

* \[x\] The RR reflects the route only to its Clients, not to other Non-Clients

* \[ \] The RR reflects the route to all other Non-Clients only

* \[ \] The RR reflects the route to both Clients and Non-Clients

* \[ \] The RR drops the route completely

> Routes learned from a Non-Client are reflected only to Clients; Non-Clients must remain meshed with one another.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two attributes prevent loops in BGP Route Reflector deployments?

* \[x\] ORIGINATOR_ID

* \[x\] CLUSTER_LIST

* \[ \] MED

* \[ \] WEIGHT

> ORIGINATOR_ID and CLUSTER_LIST are optional non-transitive attributes used to prevent loops in Route Reflector topologies.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which statement about `ORIGINATOR_ID` is true?

* \[x\] It is set to the BGP Router ID of the local router that injected the route into the AS, and that router drops the route if it sees its own Router ID in ORIGINATOR_ID

* \[ \] It is set to the public ASN of the external ISP

* \[ \] It is overwritten at every hop in the AS

* \[ \] It is carried across eBGP sessions to external ISPs

> ORIGINATOR_ID identifies the originating router's Router ID inside the AS and prevents the route from looping back to its originator.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which statement about `CLUSTER_LIST` is true?

* \[x\] Each Route Reflector prepends its Cluster ID to CLUSTER_LIST when reflecting a route, and discards any update already containing its own Cluster ID

* \[ \] CLUSTER_LIST contains the IP addresses of all hosts in the subnet

* \[ \] CLUSTER_LIST is required on every eBGP session to an ISP

* \[ \] CLUSTER_LIST replaces AS_PATH

> CLUSTER_LIST tracks the sequence of Cluster IDs a reflected route has traversed and prevents loops across Route Reflectors.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about BGP Confederations are accurate?

* \[x\] Member sub-ASNs are typically chosen from the private ASN range (64512–65534)

* \[x\] External eBGP neighbors see only the single public confederation identifier ASN

* \[ \] Confederation eBGP sessions strip LOCAL_PREF and MED

* \[ \] Confederations prevent internal routers from running an IGP

> Confederations use private member sub-ASNs internally, preserve LOCAL_PREF/MED/NEXT_HOP across sub-AS boundaries, and present a single public ASN externally.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Why do Confederation eBGP sessions preserve `LOCAL_PREF`, `MED`, and `NEXT_HOP`?

* \[x\] Because all member sub-ASNs belong to the same administrative organization and share a common intra-AS routing policy and IGP

* \[ \] Because Confederations do not support path attributes

* \[ \] Because external ISPs require private ASNs in AS_PATH

* \[ \] Because TCP port 179 locks those three fields

> Even though sub-ASNs use different member AS numbers, they are part of one unified AS administration, so internal policy attributes (LOCAL_PREF, MED, NEXT_HOP) are preserved across sub-AS peerings.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: What happens if a router in Sub-AS 65001 receives a confederation update whose `AS_CONFED_SEQUENCE` already contains `65001`?

* \[x\] It discards the update to prevent an intra-confederation routing loop

* \[ \] It strips 65001 and installs the route with AD 20

* \[ \] It forwards the update to all external eBGP peers

* \[ \] It converts the route into a static route

> Detecting its own member sub-ASN in `AS_CONFED_SEQUENCE` indicates a loop within the confederation, causing the router to discard the update.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which statement about Route Reflector Cluster IDs is true?

* \[x\] By default, a Route Reflector uses its BGP Router ID as its Cluster ID, or an administrator can configure `bgp cluster-id` explicitly

* \[ \] Every Client must configure a unique `bgp cluster-id`

* \[ \] Cluster IDs must be registered with IANA

* \[ \] Cluster IDs are always equal to the ASN

> An RR defaults to using its BGP Router ID as its Cluster ID unless explicitly set with `bgp cluster-id`.

Topic: Route Reflector Configuration
Ref: RFC 4456 / CCNP ENARSI

## Q: In a network with 2 Route Reflectors in the same cluster (RR1 and RR2) and 10 Clients peering with both RR1 and RR2 for redundancy, what configuration best practice applies to RR1 and RR2?

* \[x\] Configure the exact same `bgp cluster-id` on both RR1 and RR2 so they discard routes reflected by each other within the same cluster

* \[ \] Configure different ASNs on RR1 and RR2 without a confederation

* \[ \] Disable `ORIGINATOR_ID` on both RR1 and RR2

* \[ \] Configure `route-reflector-client` on every Client pointing to RR1 and RR2

> Assigning the same Cluster ID to redundant RRs in the same cluster ensures each RR drops reflected updates received from its cluster partner via CLUSTER_LIST checking.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What is the session count for a full mesh of 11 routers?

* \[ \] 22

* \[x\] 55

* \[ \] 110

* \[ \] 121

> Using n \* (n - 1) / 2 with n = 11 yields 11 \* 10 / 2 = 55 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: What is the session count for a full mesh of 25 routers?

* \[ \] 50

* \[x\] 300

* \[ \] 600

* \[ \] 625

> Using n \* (n - 1) / 2 with n = 25 yields 25 \* 24 / 2 = 300 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which statement about iBGP Split Horizon is accurate?

* \[x\] A BGP router will not advertise an iBGP-learned route to another iBGP peer unless configured as a Route Reflector

* \[ \] A BGP router never advertises eBGP-learned routes to iBGP peers

* \[ \] iBGP Split Horizon is disabled by default on all Cisco IOS routers

* \[ \] iBGP Split Horizon only applies to IPv6 routes

> Standard iBGP split horizon prohibits forwarding iBGP-learned routes to other iBGP neighbors; Route Reflectors selectively relax this rule.

Topic: iBGP Split-Horizon Rule
Ref: RFC 4271 / RFC 4456 / CCNP ENARSI

## Q: Which two statements about Route Reflection forwarding rules are true?

* \[x\] Routes from a Client are reflected to all other Clients and all Non-Clients

* \[x\] Routes from a Non-Client are reflected only to Clients

* \[ \] Routes from a Non-Client are reflected to all other Non-Clients

* \[ \] Routes from an eBGP peer are never sent to Clients

> Client-learned routes go to all other Clients and Non-Clients, whereas Non-Client-learned routes go only to Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about BGP Confederations are true?

* \[x\] `bgp confederation identifier` defines the external public ASN

* \[x\] `bgp confederation peers` defines adjacent member sub-ASNs in the same confederation

* \[ \] `bgp confederation identifier` defines the Route Reflector Cluster ID

* \[ \] `bgp confederation peers` lists external ISP ASNs

> `bgp confederation identifier` specifies the external public ASN and `bgp confederation peers` lists member sub-ASNs.

Topic: BGP Confederation Configuration
Ref: RFC 5065 / CCNP ENARSI

## Q: Why does a Route Reflector NOT reflect routes learned from one Non-Client to another Non-Client?

* \[x\] Because Non-Clients are expected to maintain a full iBGP mesh among themselves, preserving standard iBGP split-horizon behavior between Non-Clients

* \[ \] Because Non-Clients do not support TCP port 179

* \[ \] Because Non-Clients have an Administrative Distance of 20

* \[ \] Because Non-Clients belong to a different public ASN

> RFC 4456 preserves standard split-horizon rules among Non-Clients, so Non-Clients must remain meshed with one another while Clients peer only with the RR.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Which attribute is set to the Router ID of the local route originator when a Route Reflector reflects a route?

* \[x\] ORIGINATOR_ID

* \[ \] CLUSTER_LIST

* \[ \] LOCAL_PREF

* \[ \] MED

> ORIGINATOR_ID carries the Router ID of the local router that originated the route into the AS.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which attribute accumulates the Cluster IDs of Route Reflectors a reflected route passes through?

* \[x\] CLUSTER_LIST

* \[ \] ORIGINATOR_ID

* \[ \] AS_PATH

* \[ \] WEIGHT

> CLUSTER_LIST records the sequence of Cluster IDs traversed by a reflected route.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: In a Confederation, what happens when a router in Sub-AS 65001 advertises a route to an external eBGP neighbor in AS 65100?

* \[x\] Sub-AS 65001 strips any `AS_CONFED_SEQUENCE` segments and prepends only the public confederation identifier ASN

* \[ \] Sub-AS 65001 prepends 65001 and leaves `AS_CONFED_SEQUENCE` visible to AS 65100

* \[ \] Sub-AS 65001 sends the route with an empty AS_PATH

* \[ \] Sub-AS 65001 sets the route's AD to 200 on AS 65100

> Before advertising outside the confederation, border routers strip `AS_CONFED_SEQUENCE` and prepend only the public confederation ASN.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which two statements about scaling iBGP are true?

* \[x\] Full-mesh iBGP requires n \* (n - 1) / 2 sessions for n routers

* \[x\] Confederations and Route Reflectors are the two primary mechanisms to eliminate a single flat full mesh

* \[ \] Increasing eBGP TTL to 255 eliminates the iBGP split-horizon rule

* \[ \] Changing iBGP AD from 200 to 110 eliminates the iBGP split-horizon rule

> Full-mesh iBGP scales as n \* (n - 1) / 2, and Confederations or Route Reflectors are used to overcome that scaling limit.

Topic: iBGP Scaling Mechanisms
Ref: RFC 5065 / RFC 4456 / CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 16 routers?

* \[ \] 32

* \[x\] 120

* \[ \] 240

* \[ \] 256

> Using n \* (n - 1) / 2 with n = 16 yields 16 \* 15 / 2 = 120 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 40 routers?

* \[ \] 80

* \[x\] 780

* \[ \] 1,560

* \[ \] 1,600

> Using n \* (n - 1) / 2 with n = 40 yields 40 \* 39 / 2 = 780 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which statement about Route Reflector Client configuration is accurate?

* \[x\] `neighbor <ip> route-reflector-client` is configured only on the Route Reflector, and Clients require no special RR keywords

* \[ \] Every Client must be configured with `bgp route-reflector-server`

* \[ \] Clients must use a different ASN than the Route Reflector

* \[ \] Clients cannot peer with external eBGP neighbors

> Only the Route Reflector needs `neighbor <ip> route-reflector-client`; Clients operate as standard iBGP speakers.

Topic: Route Reflector Configuration
Ref: RFC 4456 / CCNP ENARSI

## Q: What is a Route Reflector Cluster composed of?

* \[x\] A Route Reflector and its configured Route Reflector Clients

* \[ \] All Non-Client iBGP peers in the AS

* \[ \] All external eBGP peers connected to the AS

* \[ \] Only routers running OSPF Area 0

> A Cluster consists of a Route Reflector together with its Clients.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: Which two statements about Confederation eBGP peerings are true?

* \[x\] They connect routers in different member sub-ASNs within the same confederation

* \[x\] They lift iBGP split horizon while preserving LOCAL_PREF, MED, and NEXT_HOP

* \[ \] They strip LOCAL_PREF and reset MED to 0

* \[ \] They are configured using `neighbor <ip> route-reflector-client`

> Confederation eBGP links connect member sub-ASNs, lifting split-horizon restrictions while keeping LOCAL_PREF, MED, and NEXT_HOP intact.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Why does iBGP enforce split horizon while eBGP does not?

* \[x\] eBGP prepends the local ASN to AS_PATH at every AS boundary for loop detection, whereas iBGP does not modify AS_PATH inside the AS

* \[ \] eBGP uses UDP while iBGP uses TCP

* \[ \] eBGP has AD 20 while iBGP has AD 200

* \[ \] eBGP only works on point-to-point links

> eBGP relies on AS_PATH prepending across AS boundaries to prevent loops; because iBGP does not prepend the local ASN internally, split horizon is enforced inside the AS.

Topic: iBGP Split-Horizon Rule
Ref: RFC 4271 / CCNP ENCOR

## Q: If a Route Reflector receives a route from an eBGP peer, which internal peers receive that route?

* \[x\] Both all Route Reflector Clients and all Non-Client iBGP peers

* \[ \] Only Route Reflector Clients

* \[ \] Only Non-Client iBGP peers

* \[ \] Neither Clients nor Non-Clients

> Routes learned from an eBGP neighbor are advertised to all Clients and all Non-Client iBGP peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: If a Route Reflector receives a route from a Client, which internal peers receive that route?

* \[x\] All other Route Reflector Clients and all Non-Client iBGP peers

* \[ \] Only other Route Reflector Clients

* \[ \] Only Non-Client iBGP peers

* \[ \] Only the Client that sent it

> Routes learned from a Client are reflected to all other Clients and all Non-Client peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: If a Route Reflector receives a route from a Non-Client, which internal peers receive that route?

* \[x\] Only Route Reflector Clients (never other Non-Clients)

* \[ \] Only other Non-Clients

* \[ \] Both Clients and all other Non-Clients

* \[ \] No internal peers

> Routes learned from a Non-Client are reflected only to Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two BGP attributes are optional non-transitive and used specifically for Route Reflector loop prevention?

* \[x\] ORIGINATOR_ID

* \[x\] CLUSTER_LIST

* \[ \] AS_PATH

* \[ \] NEXT_HOP

> ORIGINATOR_ID and CLUSTER_LIST are optional non-transitive attributes added during route reflection to prevent intra-AS routing loops.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens when a router receives a BGP update whose `ORIGINATOR_ID` equals its own BGP Router ID?

* \[x\] It drops/ignores the route to prevent a routing loop

* \[ \] It installs the route with AD 1

* \[ \] It clears CLUSTER_LIST and reflects it again

* \[ \] It prepends its Router ID to AS_PATH

> Seeing its own Router ID in ORIGINATOR_ID indicates a loop, so the router discards the update.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens when a Route Reflector receives a BGP update whose `CLUSTER_LIST` already includes its own Cluster ID?

* \[x\] It drops/ignores the route to prevent a routing loop

* \[ \] It adds its Cluster ID a second time and forwards it

* \[ \] It converts the route into an eBGP route

* \[ \] It resets its BGP sessions

> Seeing its own Cluster ID in CLUSTER_LIST indicates a loop across Route Reflectors, so the RR discards the update.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: How many iBGP sessions are needed in a full mesh of 14 routers?

* \[ \] 28

* \[x\] 91

* \[ \] 182

* \[ \] 196

> Using n \* (n - 1) / 2 with n = 14 gives 14 \* 13 / 2 = 91 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 60 routers?

* \[ \] 120

* \[x\] 1,770

* \[ \] 3,540

* \[ \] 3,600

> Using n \* (n - 1) / 2 with n = 60 gives 60 \* 59 / 2 = 1,770 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which two statements about BGP Confederations are true?

* \[x\] A Confederation divides a large AS into smaller member sub-ASNs (commonly private ASNs 64512–65534)

* \[x\] External peers outside the confederation see only the single public confederation identifier ASN

* \[ \] Member sub-ASNs are advertised to the public Internet in AS_PATH

* \[ \] Confederation eBGP enforces iBGP split horizon between sub-ASNs

> Confederations use private member sub-ASNs internally, lift split horizon between sub-ASNs via Confederation eBGP, and present a single public ASN externally.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which command configures the external ASN presented by a BGP Confederation?

* \[x\] `bgp confederation identifier <asn>`

* \[ \] `bgp confederation peers <asn>`

* \[ \] `bgp cluster-id <id>`

* \[ \] `neighbor <ip> route-reflector-client`

> `bgp confederation identifier` sets the public ASN seen by external eBGP peers.

Topic: BGP Confederation Configuration
Ref: CCNP ENARSI

## Q: Which command lists the peer member sub-ASNs inside a BGP Confederation?

* \[x\] `bgp confederation peers <asn>`

* \[ \] `bgp confederation identifier <asn>`

* \[ \] `neighbor <ip> next-hop-self`

* \[ \] `bgp router-id <id>`

> `bgp confederation peers` specifies the other member sub-ASNs belonging to the same confederation.

Topic: BGP Confederation Configuration
Ref: CCNP ENARSI

## Q: Why do iBGP routers inside a member sub-AS still require either a full mesh or a Route Reflector?

* \[x\] Because within each individual sub-AS, standard iBGP split-horizon rules still apply

* \[ \] Because member sub-ASNs cannot run an IGP

* \[ \] Because TCP port 179 only works between different sub-ASNs

* \[ \] Because iBGP has an AD of 20

> Each member sub-AS operates as an autonomous iBGP domain internally, so normal iBGP split-horizon rules require a full mesh or RR inside that sub-AS.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which statement about Route Reflector Cluster ID configuration is true?

* \[x\] If `bgp cluster-id` is not configured, the RR uses its BGP Router ID as its Cluster ID

* \[ \] `bgp cluster-id` must be configured on every Client router

* \[ \] Cluster IDs are stripped by Non-Client peers

* \[ \] Cluster IDs replace NEXT_HOP

> By default, an RR's Cluster ID is its BGP Router ID unless explicitly configured with `bgp cluster-id`.

Topic: Route Reflector Configuration
Ref: RFC 4456 / CCNP ENARSI

## Q: In a Route Reflector design, what happens if a Client peers with two redundant Route Reflectors in the same cluster?

* \[x\] Both Route Reflectors should share the same `bgp cluster-id` so neither reflects duplicate cluster routes back through the other

* \[ \] Both Route Reflectors must use different public ASNs

* \[ \] The Client must configure `bgp cluster-id`

* \[ \] One Route Reflector must use UDP port 179

> Redundant RRs in the same cluster use the same Cluster ID so `CLUSTER_LIST` check drops updates already reflected within that cluster.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about `ORIGINATOR_ID` and `CLUSTER_LIST` are true?

* \[x\] Both are optional non-transitive attributes added by Route Reflectors

* \[x\] Neither is sent to external eBGP peers outside the AS

* \[ \] Both are well-known mandatory attributes sent across the global Internet

* \[ \] Both replace AS_PATH inside an AS

> ORIGINATOR_ID and CLUSTER_LIST are optional non-transitive attributes scoped to the local AS for Route Reflector loop prevention.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: How many iBGP sessions are needed in a full mesh of 18 routers?

* \[ \] 36

* \[x\] 153

* \[ \] 306

* \[ \] 324

> Using n \* (n - 1) / 2 with n = 18 gives 18 \* 17 / 2 = 153 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 22 routers?

* \[ \] 44

* \[x\] 231

* \[ \] 462

* \[ \] 484

> Using n \* (n - 1) / 2 with n = 22 gives 22 \* 21 / 2 = 231 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which statement best describes a Non-Client in a Route Reflector architecture?

* \[x\] An iBGP neighbor of the Route Reflector that is not configured with `route-reflector-client`

* \[ \] An external eBGP neighbor in another ASN

* \[ \] A router running only OSPF without BGP

* \[ \] A router in another confederation sub-AS

> A Non-Client is any standard iBGP peer of the RR not configured as a Route Reflector Client.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: Which statement best describes a Route Reflector Client?

* \[x\] An iBGP neighbor configured on the Route Reflector with `neighbor <ip> route-reflector-client`

* \[ \] An external ISP router

* \[ \] A router that never receives routes from Non-Clients

* \[ \] A router that modifies AS_PATH on every internal update

> A Client is an iBGP peer configured with `neighbor <ip> route-reflector-client` on the RR so the RR reflects routes to and from it.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: In Confederation eBGP, what happens to `NEXT_HOP`, `LOCAL_PREF`, and `MED` when a route crosses from one member sub-AS to another?

* \[x\] All three attributes (NEXT_HOP, LOCAL_PREF, and MED) are preserved across the sub-AS peering

* \[ \] All three attributes are stripped and reset to defaults

* \[ \] Only AS_PATH is kept while NEXT_HOP is deleted

* \[ \] LOCAL_PREF is converted to Weight 32768

> Confederation eBGP preserves NEXT_HOP, LOCAL_PREF, and MED across sub-AS boundaries.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: What happens to `AS_CONFED_SEQUENCE` when a route leaves a BGP Confederation toward an external eBGP neighbor?

* \[x\] It is stripped so external peers see only the single public confederation identifier ASN

* \[ \] It is converted into `CLUSTER_LIST`

* \[ \] It is prepended twice to the external peer's ASN

* \[ \] It causes the external peer to reject the prefix

> Border routers strip `AS_CONFED_SEQUENCE` before sending updates to external eBGP peers and prepend only the public confederation identifier.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Why do Route Reflectors only reflect the *best* path for a given prefix?

* \[x\] Standard BGP reflection (RFC 4456) advertises only the RR's selected best path to Clients and Non-Clients

* \[ \] Because BGP tables can only store one path per prefix ever

* \[ \] Because Clients reject any route with an ORIGINATOR_ID

* \[ \] Because TCP port 179 limits updates to one route per minute

> Under RFC 4456, a Route Reflector reflects only its single best path for each destination prefix.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about scaling iBGP with Route Reflectors are true?

* \[x\] A Route Reflector and its Clients form a Cluster

* \[x\] ORIGINATOR_ID and CLUSTER_LIST prevent loops when routes are reflected

* \[ \] Route Reflectors require splitting the AS into private sub-ASNs

* \[ \] Route Reflectors reflect routes from one Non-Client to another Non-Client

> An RR and its Clients form a Cluster, and ORIGINATOR_ID + CLUSTER_LIST prevent reflection loops within a single AS.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about scaling iBGP with Confederations are true?

* \[x\] A large AS is subdivided into member sub-ASNs, typically numbered from 64512–65534

* \[x\] `bgp confederation identifier` and `bgp confederation peers` are used to configure the confederation

* \[ \] Confederations use `ORIGINATOR_ID` and `CLUSTER_LIST` instead of `AS_CONFED_SEQUENCE`

* \[ \] External peers see every internal member sub-ASN

> Confederations partition an AS into private member sub-ASNs using `bgp confederation identifier` and `bgp confederation peers`, while appearing as one AS externally.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: What is the session count for a full mesh of 13 routers?

* \[ \] 26

* \[x\] 78

* \[ \] 156

* \[ \] 169

> Using n \* (n - 1) / 2 with n = 13 gives 13 \* 12 / 2 = 78 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: What is the session count for a full mesh of 35 routers?

* \[ \] 70

* \[x\] 595

* \[ \] 1,190

* \[ \] 1,225

> Using n \* (n - 1) / 2 with n = 35 gives 35 \* 34 / 2 = 595 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: If Route Reflector R1 receives a route from Client C1, to which of the following does R1 advertise/reflect the route?

* \[x\] Other Clients (C2, C3), all Non-Client iBGP peers (NC1), and external eBGP peers

* \[ \] Only back to Client C1

* \[ \] Only to Non-Client NC1

* \[ \] Only to external eBGP peers

> Routes received from a Client are reflected to all other Clients and all Non-Clients, as well as advertised to eBGP peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: If Route Reflector R1 receives a route from Non-Client NC1, to which of the following does R1 advertise/reflect the route?

* \[x\] Route Reflector Clients (C1, C2) and external eBGP peers, but NOT Non-Client NC2

* \[ \] Non-Client NC2 only

* \[ \] Both Clients and Non-Client NC2

* \[ \] Nobody

> Routes received from a Non-Client are reflected to Clients (and advertised to eBGP peers), never to other Non-Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: If Route Reflector R1 receives a route from an external eBGP peer, to which of the following does R1 advertise/reflect the route?

* \[x\] All Clients, all Non-Client iBGP peers, and other eBGP peers

* \[ \] Only Clients

* \[ \] Only Non-Clients

* \[ \] Only routers in a different confederation sub-AS

> Routes learned from eBGP are advertised to all Clients, all Non-Clients, and other eBGP peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Why is `ORIGINATOR_ID` preserved unchanged even if a route traverses multiple Route Reflector clusters?

* \[x\] So the original advertising router within the AS can always recognize its own Router ID if the route ever loops back

* \[ \] Because ORIGINATOR_ID is the external ISP's ASN

* \[ \] Because routers cannot read CLUSTER_LIST

* \[ \] Because ORIGINATOR_ID sets the Administrative Distance to 20

> ORIGINATOR_ID stays set to the originating local router's Router ID across clusters so that router can always drop a looped copy of its own advertisement.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Why does each Route Reflector prepend its Cluster ID to `CLUSTER_LIST` as a route crosses multiple clusters?

* \[x\] To track every cluster the reflected route has visited so no Route Reflector accepts a route that already passed through its cluster

* \[ \] To increment the hop count for RIP

* \[ \] To rewrite the NEXT_HOP IP address

* \[ \] To strip LOCAL_PREF

> Prepending each RR's Cluster ID to CLUSTER_LIST provides a cluster-level path history that prevents inter-cluster reflection loops.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: In a BGP Confederation, why does a router inside Sub-AS 65001 still need a full iBGP mesh (or local RR) with other BGP routers in Sub-AS 65001?

* \[x\] Because iBGP split horizon still applies inside each individual sub-AS

* \[ \] Because Sub-AS 65001 has an Administrative Distance of 200

* \[ \] Because Confederation eBGP blocks all routes from Sub-AS 65002

* \[ \] Because TCP port 179 is disabled inside sub-ASNs

> Within a single sub-AS, routers are standard iBGP peers and remain subject to the iBGP split-horizon rule.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which two statements about Confederation eBGP are true?

* \[x\] It lifts the iBGP split-horizon restriction between different member sub-ASNs

* \[x\] It preserves NEXT_HOP, LOCAL_PREF, and MED across sub-AS peerings

* \[ \] It strips `AS_CONFED_SEQUENCE` between internal sub-ASNs

* \[ \] It presents a different public ASN to external peers for every sub-AS

> Confederation eBGP lifts split horizon across sub-AS boundaries while preserving NEXT_HOP, LOCAL_PREF, and MED, and recording member sub-ASNs in `AS_CONFED_SEQUENCE`.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: How many iBGP sessions are required in a full mesh of 17 routers?

* \[ \] 34

* \[x\] 136

* \[ \] 272

* \[ \] 289

> Using n \* (n - 1) / 2 with n = 17 gives 17 \* 16 / 2 = 136 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 45 routers?

* \[ \] 90

* \[x\] 990

* \[ \] 1,980

* \[ \] 2,025

> Using n \* (n - 1) / 2 with n = 45 gives 45 \* 44 / 2 = 990 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which statement accurately summarizes how Route Reflectors and Confederations both solve the iBGP scaling challenge?

* \[x\] Both eliminate the requirement for all n routers in an AS to maintain n \* (n - 1) / 2 full-mesh iBGP sessions—Route Reflectors by selectively reflecting routes within a single AS, and Confederations by subdividing the AS into smaller sub-ASNs

* \[ \] Both replace BGP with OSPF inside the autonomous system

* \[ \] Both require every router to peer via eBGP with external ISPs

* \[ \] Both disable loop prevention inside the AS

> Route Reflectors (within one AS) and Confederations (using member sub-ASNs) are the two standard BGP solutions to avoid a massive flat n \* (n - 1) / 2 iBGP full mesh.

Topic: Chapter 2 Synthesis
Ref: RFC 4456 / RFC 5065 / CCNP ENCOR / ENARSI

## Q: Which command on a Route Reflector configures `192.168.10.5` as a Client?

* \[x\] `neighbor 192.168.10.5 route-reflector-client`

* \[ \] `neighbor 192.168.10.5 confederation peers`

* \[ \] `bgp cluster-id 192.168.10.5`

* \[ \] `neighbor 192.168.10.5 ebgp-multihop 2`

> `neighbor <ip> route-reflector-client` designates an iBGP peer as a Client on the Route Reflector.

Topic: Route Reflector Configuration
Ref: CCNP ENCOR / ENARSI

## Q: Which two commands are required on a Confederation router peering with another member sub-AS?

* \[x\] `bgp confederation identifier <public-asn>`

* \[x\] `bgp confederation peers <member-sub-asn>`

* \[ \] `bgp cluster-id <id>`

* \[ \] `neighbor <ip> route-reflector-client`

> `bgp confederation identifier` sets the external public ASN and `bgp confederation peers` identifies peer member sub-ASNs.

Topic: BGP Confederation Configuration
Ref: RFC 5065 / CCNP ENARSI

## Q: What happens when a Route Reflector receives an update from a Non-Client peer?

* \[x\] It reflects the update to Clients only, keeping standard split-horizon rules intact between Non-Clients

* \[ \] It reflects the update to all other Non-Clients

* \[ \] It drops the update completely

* \[ \] It strips ORIGINATOR_ID

> Routes from a Non-Client are reflected only to Clients, never to other Non-Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens when a Route Reflector receives an update from a Client peer?

* \[x\] It reflects the update to all other Clients and all Non-Client peers

* \[ \] It reflects the update only to Non-Clients

* \[ \] It reflects the update only to other Clients

* \[ \] It drops the update due to split horizon

> Routes from a Client are reflected to all other Clients and all Non-Client peers.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens if a Route Reflector receives an update with its own Cluster ID in `CLUSTER_LIST`?

* \[x\] It discards the update to prevent a loop

* \[ \] It forwards the update with AD 20

* \[ \] It strips CLUSTER_LIST and reflects it

* \[ \] It sets ORIGINATOR_ID to 0.0.0.0

> Seeing its own Cluster ID in `CLUSTER_LIST` triggers loop prevention and discards the update.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens if a router receives a reflected update with its own Router ID in `ORIGINATOR_ID`?

* \[x\] It discards the update to prevent a loop

* \[ \] It installs the route with AD 1

* \[ \] It prepends its Router ID to AS_PATH

* \[ \] It forwards the route to external eBGP peers

> Seeing its own Router ID in `ORIGINATOR_ID` triggers loop prevention and discards the update.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: In a Confederation, how do external eBGP peers view the internal member sub-ASNs?

* \[x\] They do not see them; `AS_CONFED_SEQUENCE` is stripped and only the public confederation identifier ASN is presented

* \[ \] They see every member sub-ASN in AS_PATH

* \[ \] They peer with each sub-ASN using iBGP

* \[ \] They assign AD 200 to all routes from the confederation

> External peers see only the single public confederation identifier ASN because `AS_CONFED_SEQUENCE` is stripped at the confederation edge.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: How many iBGP sessions are required in a full mesh of 19 routers?

* \[ \] 38

* \[x\] 171

* \[ \] 342

* \[ \] 361

> Using n \* (n - 1) / 2 with n = 19 gives 19 \* 18 / 2 = 171 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are required in a full mesh of 24 routers?

* \[ \] 48

* \[x\] 276

* \[ \] 552

* \[ \] 576

> Using n \* (n - 1) / 2 with n = 24 gives 24 \* 23 / 2 = 276 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which two statements about `ORIGINATOR_ID` and `CLUSTER_LIST` are true?

* \[x\] ORIGINATOR_ID stores the Router ID of the local route originator

* \[x\] CLUSTER_LIST stores the sequence of Cluster IDs traversed by a reflected route

* \[ \] Both are stripped before reaching Route Reflector Clients

* \[ \] Both are used by OSPF to elect a Designated Router

> ORIGINATOR_ID records the originating router's Router ID and CLUSTER_LIST records traversed Cluster IDs to prevent reflection loops.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which statement about Confederation eBGP is true?

* \[x\] It lifts iBGP split horizon across member sub-ASNs while preserving NEXT_HOP, LOCAL_PREF, and MED

* \[ \] It enforces iBGP split horizon across member sub-ASNs

* \[ \] It sets AD to 200 for external eBGP peers

* \[ \] It disables TCP port 179

> Confederation eBGP propagates routes across sub-AS boundaries without split-horizon blocking while keeping NEXT_HOP, LOCAL_PREF, and MED intact.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: Why do Non-Clients in a Route Reflector network still need a full mesh among themselves?

* \[x\] Because a Route Reflector never reflects routes received from one Non-Client to another Non-Client

* \[ \] Because Non-Clients use UDP instead of TCP

* \[ \] Because Non-Clients have AD 20

* \[ \] Because Non-Clients are in different autonomous systems

> Since an RR reflects Non-Client routes only to Clients, Non-Clients must remain meshed with one another.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: What is the default Cluster ID of a Route Reflector if `bgp cluster-id` is not configured?

* \[x\] Its own BGP Router ID

* \[ \] 0.0.0.0

* \[ \] 255.255.255.255

* \[ \] Its local ASN

> By default, a Route Reflector's Cluster ID equals its BGP Router ID.

Topic: Route Reflector Configuration
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two mechanisms are covered in Chapter 2 for scaling iBGP beyond a full mesh?

* \[x\] BGP Confederations

* \[x\] BGP Route Reflectors

* \[ \] EIGRP Stub Routing

* \[ \] OSPF NSSA Areas

> Chapter 2 covers BGP Confederations and BGP Route Reflectors as the two primary methods for scaling iBGP.

Topic: iBGP Scaling Mechanisms
Ref: Chapter 2 / CCNP ENCOR / ENARSI

## Q: How many iBGP sessions are needed in a full mesh of 28 routers?

* \[ \] 56

* \[x\] 378

* \[ \] 756

* \[ \] 784

> Using n \* (n - 1) / 2 with n = 28 gives 28 \* 27 / 2 = 378 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 32 routers?

* \[ \] 64

* \[x\] 496

* \[ \] 992

* \[ \] 1,024

> Using n \* (n - 1) / 2 with n = 32 gives 32 \* 31 / 2 = 496 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which statement best describes why Confederations use private ASNs (64512–65534) for sub-ASNs?

* \[x\] Because sub-ASNs are internal constructs hidden behind the public confederation identifier, using private ASNs avoids conflicting with globally assigned public ASNs

* \[ \] Because public ASNs cannot run TCP port 179

* \[ \] Because private ASNs give routes an Administrative Distance of 0

* \[ \] Because Route Reflectors require private ASNs

> Sub-ASNs exist only inside the confederation, so numbering them from the private ASN range (64512–65534) prevents collisions with public ASNs.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: When a Route Reflector receives a route from an eBGP neighbor, does it add `ORIGINATOR_ID` and `CLUSTER_LIST` when advertising that route to its Clients?

* \[x\] Yes; when reflecting/advertising internally across the RR cluster, ORIGINATOR_ID and CLUSTER_LIST protect against intra-AS reflection loops

* \[ \] No; ORIGINATOR_ID is never used for eBGP-learned routes

* \[ \] No; eBGP routes are never sent to Clients

* \[ \] Yes, and it also keeps them attached when sending to other external eBGP peers

> When an RR advertises routes internally within the AS, ORIGINATOR_ID and CLUSTER_LIST prevent intra-AS loops, and both are stripped before sending to external eBGP peers.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which command on a Route Reflector explicitly sets its Cluster ID?

* \[x\] `bgp cluster-id <id>`

* \[ \] `bgp confederation identifier <id>`

* \[ \] `neighbor <ip> route-reflector-client`

* \[ \] `bgp router-id <id>`

> `bgp cluster-id` sets the Cluster ID on a Route Reflector.

Topic: Route Reflector Configuration
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two statements about iBGP Split-Horizon are true?

* \[x\] It prevents a BGP router from forwarding iBGP-learned routes to another iBGP peer

* \[x\] It necessitates either a full iBGP mesh, Route Reflectors, or Confederations for full intra-AS reachability

* \[ \] It is disabled by default on all routers without configuration

* \[ \] It only applies to eBGP sessions

> Standard iBGP split horizon blocks iBGP-to-iBGP route forwarding, requiring a full mesh, Route Reflectors, or Confederations.

Topic: iBGP Split-Horizon Rule
Ref: RFC 4271 / CCNP ENCOR

## Q: Which statement about Confederation eBGP vs. external eBGP is true?

* \[x\] Confederation eBGP preserves NEXT_HOP, LOCAL_PREF, and MED between sub-ASNs, whereas external eBGP modifies NEXT_HOP and strips LOCAL_PREF

* \[ \] Both Confederation eBGP and external eBGP strip LOCAL_PREF

* \[ \] Both Confederation eBGP and external eBGP enforce iBGP split horizon

* \[ \] Neither Confederation eBGP nor external eBGP uses AS_PATH

> Confederation eBGP preserves internal attributes (NEXT_HOP, LOCAL_PREF, MED) across member sub-ASNs, whereas external eBGP resets NEXT_HOP and strips LOCAL_PREF.

Topic: Confederation eBGP Rules
Ref: RFC 5065 / CCNP ENARSI

## Q: How many iBGP sessions are needed in a full mesh of 21 routers?

* \[ \] 42

* \[x\] 210

* \[ \] 420

* \[ \] 441

> Using n \* (n - 1) / 2 with n = 21 gives 21 \* 20 / 2 = 210 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 26 routers?

* \[ \] 52

* \[x\] 325

* \[ \] 650

* \[ \] 676

> Using n \* (n - 1) / 2 with n = 26 gives 26 \* 25 / 2 = 325 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: In a Route Reflector cluster, what happens when Client 1 sends a route to the Route Reflector?

* \[x\] The RR reflects the route to all other Clients and all Non-Clients

* \[ \] The RR sends the route only to Non-Clients

* \[ \] The RR sends the route only to other Clients

* \[ \] The RR drops the route

> Routes received from a Client are reflected to all other Clients and all Non-Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: In a Route Reflector cluster, what happens when Non-Client 1 sends a route to the Route Reflector?

* \[x\] The RR reflects the route only to Clients (not to other Non-Clients)

* \[ \] The RR reflects the route to all other Non-Clients

* \[ \] The RR reflects the route to both Clients and Non-Clients

* \[ \] The RR drops the route

> Routes received from a Non-Client are reflected only to Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two attributes prevent loops in Route Reflector topologies?

* \[x\] ORIGINATOR_ID

* \[x\] CLUSTER_LIST

* \[ \] AS_CONFED_SEQUENCE

* \[ \] WEIGHT

> ORIGINATOR_ID and CLUSTER_LIST are optional non-transitive attributes that prevent loops in Route Reflector designs.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: Which two commands configure a router to participate in a BGP Confederation?

* \[x\] `bgp confederation identifier <public-asn>`

* \[x\] `bgp confederation peers <peer-sub-asn>`

* \[ \] `bgp cluster-id <id>`

* \[ \] `neighbor <ip> route-reflector-client`

> `bgp confederation identifier` sets the external public ASN and `bgp confederation peers` specifies adjacent member sub-ASNs.

Topic: BGP Confederation Configuration
Ref: RFC 5065 / CCNP ENARSI

## Q: What happens when a router receives a reflected BGP route with its own Router ID in `ORIGINATOR_ID`?

* \[x\] The router discards the route to prevent a routing loop

* \[ \] The router installs the route with AD 0

* \[ \] The router clears CLUSTER_LIST

* \[ \] The router forwards it to external peers

> Seeing its own Router ID in ORIGINATOR_ID signals a loop, so the router discards the update.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: What happens when a Route Reflector receives a reflected BGP route with its own Cluster ID in `CLUSTER_LIST`?

* \[x\] The Route Reflector discards the route to prevent a routing loop

* \[ \] The Route Reflector appends its Cluster ID again and forwards it

* \[ \] The Route Reflector strips ORIGINATOR_ID

* \[ \] The Route Reflector converts the route to eBGP

> Seeing its own Cluster ID in CLUSTER_LIST signals a loop, so the RR discards the update.

Topic: Route Reflector Loop Prevention
Ref: RFC 4456 / CCNP ENARSI

## Q: How many iBGP sessions are needed in a full mesh of 27 routers?

* \[ \] 54

* \[x\] 351

* \[ \] 702

* \[ \] 729

> Using n \* (n - 1) / 2 with n = 27 gives 27 \* 26 / 2 = 351 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: How many iBGP sessions are needed in a full mesh of 29 routers?

* \[ \] 58

* \[x\] 406

* \[ \] 812

* \[ \] 841

> Using n \* (n - 1) / 2 with n = 29 gives 29 \* 28 / 2 = 406 sessions.

Topic: Full-Mesh Scaling Formula
Ref: CCNP ENCOR

## Q: Which statement accurately describes a Route Reflector Cluster?

* \[x\] A Route Reflector together with its configured Route Reflector Clients

* \[ \] All Non-Client peers in the network

* \[ \] All external ISPs connected to the AS

* \[ \] A group of routers in different public ASNs

> A Cluster consists of a Route Reflector and its Clients.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENCOR

## Q: Which statement about Confederation sub-ASNs is true?

* \[x\] Member sub-ASNs are hidden behind the public confederation identifier ASN when updates leave the confederation

* \[ \] Member sub-ASNs are visible in the public Internet AS_PATH

* \[ \] Member sub-ASNs cannot use private ASNs

* \[ \] Member sub-ASNs disable TCP port 179

> `AS_CONFED_SEQUENCE` segments containing member sub-ASNs are stripped before advertising to external peers, leaving only the public confederation identifier ASN.

Topic: BGP Confederations
Ref: RFC 5065 / CCNP ENARSI

## Q: Which two statements about Route Reflector forwarding rules are true?

* \[x\] Routes learned from an eBGP peer are advertised to all Clients, all Non-Clients, and other eBGP peers

* \[x\] Routes learned from a Client are reflected to all other Clients and all Non-Clients

* \[ \] Routes learned from a Non-Client are reflected to all other Non-Clients

* \[ \] Routes learned from a Client are never sent to Non-Clients

> eBGP routes go to Clients, Non-Clients, and eBGP peers; Client routes go to all other Clients and Non-Clients; Non-Client routes go only to Clients.

Topic: Route Reflection Forwarding Rules
Ref: RFC 4456 / CCNP ENARSI

## Q: Why does a Route Reflector preserve `NEXT_HOP`, `LOCAL_PREF`, `AS_PATH`, and `MED` when reflecting a route?

* \[x\] Because a Route Reflector acts as a control-plane reflection point without altering routing policy or data-plane forwarding paths

* \[ \] Because Route Reflectors cannot read path attributes

* \[ \] Because TCP port 179 encrypts those fields

* \[ \] Because Clients automatically overwrite all attributes

> Route reflection distributes best paths in the control plane without changing NEXT_HOP, LOCAL_PREF, AS_PATH, or MED.

Topic: BGP Route Reflectors
Ref: RFC 4456 / CCNP ENARSI

## Q: Which statement best summarizes the purpose of Chapter 2 (Scaling iBGP: Confederations and Route Reflectors)?

* \[x\] To overcome the iBGP split-horizon rule and quadratic n \* (n - 1) / 2 full-mesh scaling limit using either sub-AS Confederations (RFC 5065) or Route Reflectors (RFC 4456) with built-in loop prevention

* \[ \] To replace TCP port 179 with multicast hello discovery

* \[ \] To lower iBGP Administrative Distance from 200 to 20

* \[ \] To eliminate eBGP peering with external autonomous systems

> Chapter 2 explains why iBGP split horizon creates an n \* (n - 1) / 2 full-mesh challenge and how Confederations and Route Reflectors scale iBGP safely with loop prevention.

Topic: Chapter 2 Synthesis
Ref: RFC 4456 / RFC 5065 / CCNP ENCOR / ENARSI