"""Comparison keys for commercial references.

Each brand writes its references in its own way, and sellers add or drop separators, prefixes and
market suffixes. A key removes only what is known not to distinguish two watches.
"""

import re

_NON_ALNUM = re.compile(r"[^A-Z0-9]")
# Rolex and Tudor publish "M126610LN-0001": a site prefix and a configuration number.
_ROLEX_GROUP = re.compile(r"^M?(?P<core>\d[0-9A-Z]{4,})-(?P<variant>\d{4})$|^M(?P<bare>\d[0-9A-Z]{4,})$")
# Seiko adds a market or factory suffix: SRPD55K1, SPB143J1, SSC813P1.
_SEIKO = re.compile(r"^(?P<core>[A-Z]{3}[A-Z0-9]\d{2})[JKP]\d$")


def compact(reference: str) -> str:
    return _NON_ALNUM.sub("", reference.upper())


def reference_key(brand: str, reference: str) -> str:
    """Key under which two spellings of the same reference are equal."""
    upper = re.sub(r"\s+", "", reference.upper())
    if brand in ("Rolex", "Tudor"):
        found = _ROLEX_GROUP.match(upper)
        if found:
            return compact(found["core"] or found["bare"])
    key = compact(upper)
    if brand == "Seiko":
        found = _SEIKO.match(key)
        if found:
            return found["core"]
    return key
