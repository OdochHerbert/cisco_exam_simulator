# Lab: Conditional OSPF default route injection on the edge

Difficulty: Core skill
Minutes: 15

## Brief

Inject a conditional default route into OSPF from R1 toward the ISP next-hop so internal routers learn 0.0.0.0/0 as O\*E2 without hardcoding static defaults on every router.

## Topology

R1: router @ 120,90
Loopback0: 10.10.10.10/32
GigabitEthernet0/0: 10.12.0.1/24
GigabitEthernet0/1: 203.0.113.2/30
R2: router @ 340,90
Loopback0: 10.22.22.22/32
GigabitEthernet0/0: 10.12.0.2/24
R3: router @ 560,90
Loopback0: 10.33.33.33/32
GigabitEthernet0/0: 10.23.0.2/24

## Preconfig

### R1

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0
network 10.23.0.0 0.0.0.255 area 0

### R3

router ospf 1
network 10.23.0.0 0.0.0.255 area 0

## Tasks

* Configure a static default route on R1 pointing to 203.0.113.1.

* Originate the default route into OSPF area 0 conditionally.

* Verify R3 installs 0.0.0.0/0 as O\*E2.

## Hint

Ensure a local 0.0.0.0/0 exists in R1's RIB before expecting a Type-5 external LSA.

## Solution

! R1
conf t
ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
default-information originate
end
show ip route 0.0.0.0

## Checks

* R1 has local default route :: route R1 0.0.0.0/0 static

* R3 learns OSPF external default :: route R3 0.0.0.0/0 ospf

* R3 has FULL neighbor on R2 :: ospf-neighbors R3 >= 1

# Lab: Missing local default route prevents origination

Difficulty: Troubleshooting
Minutes: 15

## Brief

R3 has no default route even though R1 is configured with default-information originate. Diagnose why OSPF is not advertising 0.0.0.0/0 and restore reachability.

## Topology

R1: router @ 120,90
Loopback0: 10.10.10.10/32
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
Loopback0: 10.22.22.22/32
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Inspect R1's RIB for 0.0.0.0/0.

* Add the missing default route to 198.51.100.1 on R1.

* Confirm R2 receives 0.0.0.0/0 via OSPF.

## Hint

Run show ip route 0.0.0.0 on R1 first.

## Solution

! R1
conf t
ip route 0.0.0.0 0.0.0.0 198.51.100.1
end
show ip route 0.0.0.0

## Checks

* R1 has static default :: route R1 0.0.0.0/0 static

* R2 has OSPF default :: route R2 0.0.0.0/0 ospf

# Lab: Unconditional origination in an isolated lab topology

Difficulty: Core skill
Minutes: 10

## Brief

Configure R1 to advertise 0.0.0.0/0 into OSPF unconditionally using always so downstream routers receive a default route during early lab bring-up.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Configure default-information originate always on R1.

* Verify the Type-5 LSA for 0.0.0.0/0 in R2's database.

## Hint

No static ip route 0.0.0.0 0.0.0.0 is needed for this lab.

## Solution

! R1
conf t
router ospf 1
default-information originate always
end
show ip ospf database external 0.0.0.0

## Checks

* R2 installs default route :: route R2 0.0.0.0/0 ospf

* R1 has a FULL neighbor :: ospf-neighbors R1 >= 1

# Lab: Black-hole risk when ISP link drops with always

Difficulty: Troubleshooting
Minutes: 20

## Brief

R1's ISP interface is shut down, yet R2 still keeps a default route pointing at R1 and black-holes internet traffic. Replace the unsafe behavior with conditional origination.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
GigabitEthernet0/1: 203.0.113.2/30
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Observe R2's default route while R1's WAN link is down.

* Change R1 from always to conditional default-information originate.

* Confirm R2 withdraws the OSPF default route while the WAN link remains down.

## Hint

Use no default-information originate always before applying default-information originate.

## Solution

! R1
conf t
router ospf 1
default-information originate
end
show ip route 0.0.0.0

## Checks

* R1 does not use always :: no-config R1 => default-information originate always

* R1 has a FULL neighbor :: ospf-neighbors R1 >= 1

* R2 can reach R1 :: reach R2 10.12.0.1

# Lab: Automatic withdrawal on next-hop failure

Difficulty: Core skill
Minutes: 15

## Brief

Verify that conditional default origination withdraws 0.0.0.0/0 from OSPF when the edge router loses its local default route, then restore it.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 198.51.100.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Remove the static default route on R1 and verify R2 loses 0.0.0.0/0.

* Re-add ip route 0.0.0.0 0.0.0.0 198.51.100.1 on R1.

* Verify R2 relearns 0.0.0.0/0 via OSPF.

## Hint

Check show ip route ospf | include 0.0.0.0 on R2 during both states.

## Solution

! R1
conf t
no ip route 0.0.0.0 0.0.0.0 198.51.100.1
do show ip route 0.0.0.0
ip route 0.0.0.0 0.0.0.0 198.51.100.1
end

## Checks

* R1 has static default :: route R1 0.0.0.0/0 static

* R2 has OSPF default :: route R2 0.0.0.0/0 ospf

# Lab: Inspecting Type-5 external LSA for default route

Difficulty: Core skill
Minutes: 15

## Brief

Confirm that R1's injected default route appears as a Type-5 External LSA in R3's LSDB and inspect its advertising router.

## Topology

R1: router @ 120,90
Loopback0: 1.1.1.1/32
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
Loopback0: 2.2.2.2/32
GigabitEthernet0/0: 10.12.0.2/24
GigabitEthernet0/1: 10.23.0.2/24
R3: router @ 560,90
Loopback0: 3.3.3.3/32
GigabitEthernet0/1: 10.23.0.3/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
router-id 1.1.1.1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
router-id 2.2.2.2
network 10.12.0.0 0.0.0.255 area 0
network 10.23.0.0 0.0.0.255 area 0

### R3

router ospf 1
router-id 3.3.3.3
network 10.23.0.0 0.0.0.255 area 0

## Tasks

* Run show ip ospf database external 0.0.0.0 on R3.

* Verify R3 installs 0.0.0.0/0 with OSPF external type 2.

## Hint

Look for Advertising Router 1.1.1.1 in the external LSA output.

## Solution

! R3
show ip ospf database external 0.0.0.0
show ip route ospf | include 0.0.0.0

## Checks

* R3 has OSPF default :: route R3 0.0.0.0/0 ospf

* R3 has two OSPF neighbors or transit :: ospf-neighbors R2 == 2

# Lab: Dual-edge ASBR failover with metric-type 2

Difficulty: Intermediate
Minutes: 20

## Brief

Both R1 and R2 can originate a default route into area 0. Configure R1 as the primary ASBR with metric 1 and R2 as the backup ASBR with metric 100.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24
GigabitEthernet0/1: 10.23.0.2/24
R3: router @ 560,90
GigabitEthernet0/1: 10.23.0.3/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0

### R2

ip route 0.0.0.0 0.0.0.0 198.51.100.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
network 10.23.0.0 0.0.0.255 area 0

### R3

router ospf 1
network 10.23.0.0 0.0.0.255 area 0

## Tasks

* Originate 0.0.0.0/0 on R1 with metric 1 metric-type 2.

* Originate 0.0.0.0/0 on R2 with metric 100 metric-type 2.

* Confirm R3 prefers R1 as the next hop for 0.0.0.0/0.

## Hint

Type-2 external metrics ignore internal OSPF path cost when comparing equal metric-types.

## Solution

! R1
conf t
router ospf 1
default-information originate metric 1 metric-type 2
end
! R2
conf t
router ospf 1
default-information originate metric 100 metric-type 2
end

## Checks

* R3 learns OSPF default :: route R3 0.0.0.0/0 ospf

* R2 has two FULL neighbors :: ospf-neighbors R2 == 2

# Lab: Removing redundant static defaults from internal routers

Difficulty: Core skill
Minutes: 15

## Brief

R3 has a legacy static default route pointing toward R2 that overrides the centralized OSPF default route. Remove the static default so R3 follows OSPF.

## Topology

R2: router @ 120,90
GigabitEthernet0/1: 10.23.0.2/24
R3: router @ 340,90
GigabitEthernet0/1: 10.23.0.3/24

## Preconfig

### R2

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.23.0.0 0.0.0.255 area 0
default-information originate

### R3

ip route 0.0.0.0 0.0.0.0 10.23.0.2
router ospf 1
network 10.23.0.0 0.0.0.255 area 0

## Tasks

* Remove the static default route on R3.

* Verify R3's default route is now learned from OSPF.

## Hint

Administrative distance 1 (static) beats AD 110 (OSPF).

## Solution

! R3
conf t
no ip route 0.0.0.0 0.0.0.0 10.23.0.2
end
show ip route 0.0.0.0

## Checks

* R3 has no static default :: no-config R3 => ip route 0.0.0.0 0.0.0.0 10.23.0.2

* R3 has OSPF default :: route R3 0.0.0.0/0 ospf

# Lab: Filtering default route verification with include

Difficulty: Core skill
Minutes: 10

## Brief

Practice isolating only the OSPF-learned default route in R2's routing table and checking the edge router's local default route.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Verify R1's local 0.0.0.0/0 entry.

* Verify R2's OSPF default entry using show ip route ospf | include 0.0.0.0.

## Hint

Both R1 and R2 should show a valid default route in their RIBs.

## Solution

! R1
show ip route 0.0.0.0
! R2
show ip route ospf | include 0.0.0.0

## Checks

* R1 local default exists :: route R1 0.0.0.0/0 static

* R2 OSPF default exists :: route R2 0.0.0.0/0 ospf

# Lab: MikroTik RouterOS conditional default origination

Difficulty: Core skill
Minutes: 15

## Brief

Configure R1 to originate a default route only when installed in the routing table (equivalent to RouterOS originate-default=if-installed).

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
router-id 1.1.1.1
network 10.12.0.0 0.0.0.255 area 0

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Enable conditional default origination on R1 (Cisco: default-information originate; RouterOS: originate-default=if-installed).

* Verify R2 installs 0.0.0.0/0 via OSPF.

## Hint

On RouterOS, use /routing/ospf/instance/set [find name=default-v2] originate-default=if-installed.

## Solution

! R1 (Cisco IOS equivalent)
conf t
router ospf 1
default-information originate
end
show ip route 0.0.0.0

## Checks

* R2 learns default route :: route R2 0.0.0.0/0 ospf

* R2 has a FULL neighbor :: ospf-neighbors R2 >= 1

# Lab: MikroTik RouterOS unconditional default origination

Difficulty: Core skill
Minutes: 15

## Brief

Configure R1 to unconditionally originate a default route (equivalent to RouterOS originate-default=always) and verify downstream learning.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
router-id 1.1.1.1
network 10.12.0.0 0.0.0.255 area 0

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Enable default origination on R1 (Cisco: default-information originate; RouterOS: originate-default=always).

* Confirm R2 receives 0.0.0.0/0 via OSPF.

## Hint

On RouterOS, use /routing/ospf/instance/set [find name=default-v2] originate-default=always.

## Solution

! R1 (Cisco IOS equivalent)
conf t
router ospf 1
default-information originate
end
show ip route 0.0.0.0

## Checks

* R2 learns default route :: route R2 0.0.0.0/0 ospf

* R2 has a FULL neighbor :: ospf-neighbors R2 >= 1

# Lab: Multi-hop internal reachability with injected default

Difficulty: Core skill
Minutes: 15

## Brief

Verify that a 3-router OSPF domain carries R1's injected default route across R2 to R3 while preserving specific internal routes.

## Topology

R1: router @ 120,90
Loopback0: 10.10.10.10/32
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
Loopback0: 10.22.22.22/32
GigabitEthernet0/0: 10.12.0.2/24
GigabitEthernet0/1: 10.23.0.2/24
R3: router @ 560,90
Loopback0: 10.33.33.33/32
GigabitEthernet0/1: 10.23.0.3/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
network 10.10.10.10 0.0.0.0 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0
network 10.22.22.22 0.0.0.0 area 0
network 10.23.0.0 0.0.0.255 area 0

### R3

router ospf 1
network 10.23.0.0 0.0.0.255 area 0
network 10.33.33.33 0.0.0.0 area 0

## Tasks

* Confirm R3 has 0.0.0.0/0 via OSPF.

* Confirm R1 can reach R3's loopback 10.33.33.33.

## Hint

Check show ip route 0.0.0.0 on R3.

## Solution

! R3
show ip route 0.0.0.0
! R1
ping 10.33.33.33

## Checks

* R3 learns default :: route R3 0.0.0.0/0 ospf

* R1 reaches R3 loopback :: reach R1 10.33.33.33

# Lab: Fixing area mismatch before default propagation

Difficulty: Troubleshooting
Minutes: 20

## Brief

R3 is not receiving R1's injected default route because R2's link to R3 is in area 1 instead of area 0. Fix the area mismatch without breaking R1-R2.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24
GigabitEthernet0/1: 10.23.0.2/24
R3: router @ 560,90
GigabitEthernet0/1: 10.23.0.3/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0
network 10.23.0.0 0.0.0.255 area 1

### R3

router ospf 1
network 10.23.0.0 0.0.0.255 area 0

## Tasks

* Move R2's 10.23.0.0/24 network statement from area 1 to area 0.

* Verify R2 has two FULL neighbors and R3 learns 0.0.0.0/0.

## Hint

Check show ip ospf neighbor on R2.

## Solution

! R2
conf t
router ospf 1
no network 10.23.0.0 0.0.0.255 area 1
network 10.23.0.0 0.0.0.255 area 0
end

## Checks

* R2 has two FULL neighbors :: ospf-neighbors R2 == 2

* R3 learns default :: route R3 0.0.0.0/0 ospf

* R2 no longer uses area 1 :: no-config R2 => area 1

# Lab: Comparing conditional vs always in LSDB

Difficulty: Intermediate
Minutes: 15

## Brief

Switch R1 from conditional default-information originate to always while keeping its static default route, and verify the Type-5 external LSA remains present.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Update R1 to default-information originate always.

* Inspect show ip ospf database external 0.0.0.0 on R2.

## Hint

Type-5 LSAs flood across standard OSPF areas.

## Solution

! R1
conf t
router ospf 1
no default-information originate
default-information originate always
end
! R2
show ip ospf database external 0.0.0.0

## Checks

* R2 has OSPF default :: route R2 0.0.0.0/0 ospf

* R1 has a FULL neighbor :: ospf-neighbors R1 >= 1

# Lab: Restoring missing OSPF process default origination

Difficulty: Troubleshooting
Minutes: 15

## Brief

R1 has a valid local default route to 203.0.113.1, but R2 has no default route. Enable conditional default origination under OSPF 1 on R1.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Confirm R1's local default route exists.

* Configure default-information originate under router ospf 1 on R1.

* Verify R2 installs 0.0.0.0/0 via OSPF.

## Hint

Check R1's running configuration under router ospf 1.

## Solution

! R1
conf t
router ospf 1
default-information originate
end
show ip route 0.0.0.0

## Checks

* R1 has static default :: route R1 0.0.0.0/0 static

* R2 learns default :: route R2 0.0.0.0/0 ospf

# Lab: Metric-type 1 vs metric-type 2 awareness

Difficulty: Intermediate
Minutes: 20

## Brief

Originate 0.0.0.0/0 from R1 using metric 5 metric-type 1 and verify R2 learns the external default route across the OSPF domain.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Configure default-information originate metric 5 metric-type 1 on R1.

* Inspect show ip route 0.0.0.0 on R2.

## Hint

Default origination without options uses metric 1 and metric-type 2 (O\*E2).

## Solution

! R1
conf t
router ospf 1
default-information originate metric 5 metric-type 1
end
! R2
show ip route 0.0.0.0

## Checks

* R1 has static default :: route R1 0.0.0.0/0 static

* R2 learns default :: route R2 0.0.0.0/0 ospf

# Lab: Validating RIB presence on edge before audit

Difficulty: Core skill
Minutes: 10

## Brief

Perform a pre-change audit on R1 and R2 to verify that conditional default origination is active and backed by a local 0.0.0.0/0 route.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Verify R1's local default route with show ip route 0.0.0.0.

* Verify R2's OSPF external LSA with show ip ospf database external 0.0.0.0.

## Hint

If R1's local default disappears, default-information originate stops advertising.

## Solution

! R1
show ip route 0.0.0.0
! R2
show ip ospf database external 0.0.0.0

## Checks

* R1 local default exists :: route R1 0.0.0.0/0 static

* R2 OSPF default exists :: route R2 0.0.0.0/0 ospf

# Lab: Eliminating black-hole in a 3-router campus

Difficulty: Troubleshooting
Minutes: 20

## Brief

R1 is advertising default-information originate always without a local default route, causing R2 and R3 to black-hole traffic. Add a valid local default route and switch to conditional origination.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24
GigabitEthernet0/1: 10.23.0.2/24
R3: router @ 560,90
GigabitEthernet0/1: 10.23.0.3/24

## Preconfig

### R1

router ospf 1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0
network 10.23.0.0 0.0.0.255 area 0

### R3

router ospf 1
network 10.23.0.0 0.0.0.255 area 0

## Tasks

* Add ip route 0.0.0.0 0.0.0.0 203.0.113.1 on R1.

* Replace always with conditional default-information originate.

* Confirm R3 still has 0.0.0.0/0 via OSPF.

## Hint

Order matters less than verifying both the RIB entry and the OSPF config on R1.

## Solution

! R1
conf t
ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
default-information originate
end

## Checks

* R1 local default exists :: route R1 0.0.0.0/0 static

* R1 no longer uses always :: no-config R1 => default-information originate always

* R3 learns default :: route R3 0.0.0.0/0 ospf

# Lab: Switching from unconditional to conditional on RouterOS

Difficulty: Intermediate
Minutes: 15

## Brief

R1 is currently configured for unconditional default origination (equivalent to RouterOS originate-default=always). Switch to conditional origination (if-installed) so it only advertises when a local default route exists.

## Topology

R1: router @ 120,90
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
GigabitEthernet0/0: 10.12.0.2/24

## Preconfig

### R1

ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
router-id 1.1.1.1
network 10.12.0.0 0.0.0.255 area 0
default-information originate

### R2

router ospf 1
network 10.12.0.0 0.0.0.255 area 0

## Tasks

* Update R1 to conditional default origination (Cisco: default-information originate; RouterOS: originate-default=if-installed).

* Verify R2 learns 0.0.0.0/0 via OSPF.

## Hint

On RouterOS, use /routing/ospf/instance/set [find name=default-v2] originate-default=if-installed.

## Solution

! R1 (Cisco IOS equivalent)
conf t
router ospf 1
default-information originate
end
show ip route 0.0.0.0

## Checks

* R1 no longer uses always :: no-config R1 => originate-default=always

* R2 has OSPF default :: route R2 0.0.0.0/0 ospf

# Lab: Full ASBR default injection & verification capstone

Difficulty: Intermediate
Minutes: 25

## Brief

Bring up a 3-router enterprise OSPF domain where R1 injects a conditional default route to 203.0.113.1, verify R2 and R3 learn 0.0.0.0/0 as O\*E2, and confirm Type-5 LSA presence.

## Topology

R1: router @ 120,90
Loopback0: 1.1.1.1/32
GigabitEthernet0/0: 10.12.0.1/24
R2: router @ 340,90
Loopback0: 2.2.2.2/32
GigabitEthernet0/0: 10.12.0.2/24
GigabitEthernet0/1: 10.23.0.2/24
R3: router @ 560,90
Loopback0: 3.3.3.3/32
GigabitEthernet0/1: 10.23.0.3/24

## Preconfig

### R1

router ospf 1
router-id 1.1.1.1
network 10.12.0.0 0.0.0.255 area 0
network 1.1.1.1 0.0.0.0 area 0

### R2

router ospf 1
router-id 2.2.2.2
network 10.12.0.0 0.0.0.255 area 0
network 10.23.0.0 0.0.0.255 area 0

### R3

router ospf 1
router-id 3.3.3.3
network 10.23.0.0 0.0.0.255 area 0
network 3.3.3.3 0.0.0.0 area 0

## Tasks

* Configure ip route 0.0.0.0 0.0.0.0 203.0.113.1 on R1.

* Originate the default route conditionally in OSPF 1 on R1.

* Verify 0.0.0.0/0 on R2 and R3 and inspect the Type-5 LSA on R3.

## Hint

Verify both show ip route ospf | include 0.0.0.0 and show ip ospf database external 0.0.0.0.

## Solution

! R1
conf t
ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
default-information originate
end
! R3
show ip ospf database external 0.0.0.0
show ip route ospf | include 0.0.0.0

## Checks

* R1 local default exists :: route R1 0.0.0.0/0 static

* R2 learns default :: route R2 0.0.0.0/0 ospf

* R3 learns default :: route R3 0.0.0.0/0 ospf