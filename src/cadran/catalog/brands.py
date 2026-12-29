"""Brand names: one spelling per brand, and the other spellings met in the sources.

A line sold under its own name (G-Shock) leads to its manufacturer. A sister brand that only shares a word
with another one (Grand Seiko and Seiko, Certina and Citizen) is never merged with it.
"""

import re

from cadran.normalization.text import clean, words

# The brands the catalogue follows. Every other brand met in a source is kept as it is.
TARGETS = (
    "Rolex",
    "Omega",
    "Tudor",
    "Seiko",
    "Tissot",
    "Casio",
    "Citizen",
    "Timex",
    "Certina",
    "Hamilton",
    "Laco",
    "LIP",
    "Orient",
)

_OTHER_SPELLINGS: dict[str, tuple[str, ...]] = {
    "A. Lange & Söhne": ("A Lange Soehne", "Lange & Söhne", "A. Lange und Söhne"),
    "Audemars Piguet": ("AP", "Audemars-Piguet"),
    "Casio": ("G-Shock", "Casio G-Shock", "Baby-G", "Casio Edifice", "Casio Vintage", "Casio Pro Trek"),
    "Citizen": ("Citizen Watch", "Citizen Watches"),
    "F.P. Journe": ("FP Journe", "François-Paul Journe", "F.P.Journe"),
    "Hugo Boss": ("Boss", "Boss Watches"),
    "IWC": ("IWC Schaffhausen", "International Watch Company"),
    "Jaeger-LeCoultre": ("Jaeger Le Coultre", "JLC"),
    "Omega": ("Omega Watches",),
    "Rolex": ("Rolex SA", "Montres Rolex"),
    "Seiko": ("Seiko Watch", "Seiko Watches"),
    "Timex": ("Timex Group",),
    "Tudor": ("Montres Tudor", "Tudor Watch"),
    "Voutilainen": ("Kari Voutilainen",),
}
_CANONICAL = {words(spelling): brand for brand, others in _OTHER_SPELLINGS.items() for spelling in (brand, *others)}


def canonical_brand(name: str) -> str:
    """The spelling CADRAN uses. An unknown brand only loses its superfluous spaces."""
    return _CANONICAL.get(words(name), clean(name))


def spellings(brand: str) -> tuple[str, ...]:
    """Folded spellings under which a brand may be read in a title. Initials are too short to be safe."""
    return tuple(text for text, canonical in _CANONICAL.items() if canonical == brand and len(text) > 3) or (
        words(brand),
    )


def brand_slug(name: str) -> str:
    """Brand part of a stable identifier: letters and digits only."""
    return re.sub(r"[^a-z0-9]", "", words(canonical_brand(name)))


def watch_identifier(brand: str, reference_key: str) -> str:
    """Identifier shared by both levels of the catalogue. It never depends on a source."""
    return f"{brand_slug(brand)}-{reference_key}".lower()
