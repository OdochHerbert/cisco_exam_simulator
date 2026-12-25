"""IPv4 helpers — 32-bit math mirroring the original JS engine semantics."""
from __future__ import annotations

MASK32 = 0xFFFFFFFF


def ip_to_int(ip: str) -> int:
    p = [int(x) for x in str(ip).strip().split('.')]
    return ((p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]) & MASK32


def int_to_ip(n: int) -> str:
    n &= MASK32
    return f"{(n >> 24) & 255}.{(n >> 16) & 255}.{(n >> 8) & 255}.{n & 255}"


def to_int(x) -> int:
    return (x & MASK32) if isinstance(x, int) else ip_to_int(x)


def is_valid_ip(ip: str) -> bool:
    parts = str(ip).strip().split('.')
    return len(parts) == 4 and all(p.isdigit() and int(p) <= 255 for p in parts)


def mask_to_prefix(mask: str) -> int:
    """Return prefix length for a contiguous subnet mask, else -1."""
    if not is_valid_ip(mask):
        return -1
    bits = 0
    seen_zero = False
    for octet in [int(o) for o in str(mask).strip().split('.')]:
        for bit in (128, 64, 32, 16, 8, 4, 2, 1):
            if octet & bit:
                if seen_zero:
                    return -1
                bits += 1
            else:
                seen_zero = True
    return bits


def wild_to_prefix(mask: str) -> int:
    """Prefix length for a network-statement wildcard mask.

    Wildcard semantics must win over subnet-mask semantics, because the two only
    disagree on the all-zeros and all-ones masks — and `network 1.1.1.1
    0.0.0.0 area 0` (advertise one host) is by far the more common case. Reading
    0.0.0.0 as a /0 subnet mask silently turned every host statement into a
    default route.

    A subnet mask is still accepted as a fallback, so `network 10.0.0.0
    255.255.255.0 area 0` keeps working.
    """
    if not is_valid_ip(mask):
        return -1
    as_wildcard = mask_to_prefix(int_to_ip((~ip_to_int(mask)) & MASK32))
    if as_wildcard >= 0:
        return as_wildcard
    return mask_to_prefix(mask)


def prefix_to_mask(pref: int) -> str:
    n = 0 if pref == 0 else ((MASK32 << (32 - pref)) & MASK32)
    return int_to_ip(n)


def pref_to_wild(pref: int) -> str:
    host = MASK32 if pref == 0 else ((1 << (32 - pref)) - 1)
    return int_to_ip(host)


def net_of(ip, pref: int) -> int:
    n = 0 if pref == 0 else ((MASK32 << (32 - pref)) & MASK32)
    return (to_int(ip) & n) & MASK32


def net_addr(ip: str, pref: int) -> str:
    return int_to_ip(net_of(ip, pref))


def in_subnet(ip: str, subnet: str, pref: int) -> bool:
    return net_of(ip_to_int(ip), pref) == net_of(ip_to_int(subnet), pref)


def infer_prefix(ip: str) -> int:
    first = int(str(ip).split('.')[0])
    if first < 128:
        return 8
    if first < 192:
        return 16
    return 24


def parse_ip(ip: str):
    """Classful parse: returns (ip, pref) or None."""
    if not is_valid_ip(ip):
        return None
    return ip, infer_prefix(ip)


def parse_ip_mask(args: list[str]):
    """Accept ``a.b.c.d m.m.m.m`` or ``a.b.c.d/len``."""
    if len(args) == 1 and '/' in args[0]:
        ip, _, p = args[0].partition('/')
        try:
            pref = int(p)
        except ValueError:
            return None
        if not is_valid_ip(ip) or not 0 <= pref <= 32:
            return None
        return ip, pref, prefix_to_mask(pref)
    if len(args) >= 2 and is_valid_ip(args[0]) and is_valid_ip(args[1]):
        pref = mask_to_prefix(args[1])
        if pref < 0:
            return None
        return args[0], pref, args[1]
    return None


def is_summary(ip: str, pref: int) -> bool:
    return pref < infer_prefix(ip)
