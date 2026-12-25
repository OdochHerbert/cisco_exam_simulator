# Lab: OSPF area mismatch on the WAN link
Difficulty: Core skill
Minutes: 20
Blueprint: ENARSI 3.2 - Troubleshoot OSPF neighbor adjacencies

## Brief
R1 and R2 are in area 0, but R2 and R3 will not become neighbors. Find out why
and fix it without breaking the R1-R2 adjacency.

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
```
router ospf 1
 network 10.12.0.0 0.0.0.255 area 0
 network 10.10.10.10 0.0.0.0 area 0
```
### R2
```
router ospf 1
 network 10.12.0.0 0.0.0.255 area 0
 network 10.22.22.22 0.0.0.0 area 0
 network 10.23.0.0 0.0.0.255 area 1
```
### R3
```
router ospf 1
 network 10.23.0.0 0.0.0.255 area 0
 network 10.33.33.33 0.0.0.0 area 0
```

## Tasks
- Check the neighbor table on R2 with show ip ospf neighbor.
- Find which area each end of the R2-R3 link is in.
- Fix the mismatch on R2.
- Confirm R1 can reach 10.33.33.33.

## Hint
Compare show ip ospf interface brief on R2 and R3. The Area column should match.

## Solution
```
! R2
conf t
router ospf 1
 no network 10.23.0.0 0.0.0.255 area 1
 network 10.23.0.0 0.0.0.255 area 0
end
show ip ospf neighbor
```

## Checks
- R2 has two FULL neighbors :: ospf-neighbors R2 == 2
- R1 can reach R3's loopback :: reach R1 10.33.33.33
- R1 learns R3's loopback through OSPF :: route R1 10.33.33.33/32 ospf
- R2 no longer uses area 1 :: no-config R2 => area 1
