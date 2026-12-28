"""Condition of a watch and its horological category, read in the words of each source.

An unknown word gives ``None``: it is never brought to the nearest known value.
"""

import re
from collections.abc import Mapping
from enum import StrEnum

from cadran.normalization.text import words


class ConditionGrade(StrEnum):
    NEW = "new"
    """Never sold nor worn."""
    UNWORN = "unworn"
    """Already sold once, never worn."""
    VERY_GOOD = "very_good"
    GOOD = "good"
    FAIR = "fair"
    FOR_PARTS = "for_parts"


class WatchCategory(StrEnum):
    DRESS = "dress"
    CASUAL = "casual"
    DIVER = "diver"
    CHRONOGRAPH = "chronograph"
    PILOT = "pilot"
    FIELD = "field"
    SPORT = "sport"
    DIGITAL = "digital"


# Read in this order: "neuf de stock ancien" is unworn, "comme neuf" is not new.
_CONDITIONS: tuple[tuple[str, ConditionGrade], ...] = (
    (r"pour pieces|for parts|not working|hors service|a reparer|defekt", ConditionGrade.FOR_PARTS),
    (r"jamais portee?|non portee?|unworn|nos|new old stock|neuf de stock ancien|ungetragen", ConditionGrade.UNWORN),
    (
        r"comme neu(?:f|ve)|like new|mint|excellente?|exceptionnel|tres bon(?: etat)?|very good|sehr gut"
        r"|occasion certifiee",
        ConditionGrade.VERY_GOOD,
    ),
    (r"neu(?:f|ve)|new|neu", ConditionGrade.NEW),
    (r"bon(?: etat)?|good|gut", ConditionGrade.GOOD),
    (r"correcte?|satisfaisante?|etat moyen|use(?:e|s)?|fair|poor|befriedigend", ConditionGrade.FAIR),
)
_PATTERNS = tuple((re.compile(rf"\b(?:{pattern})\b"), grade) for pattern, grade in _CONDITIONS)


def condition_grade(text: str | None, vocabulary: Mapping[str, ConditionGrade] | None = None) -> ConditionGrade | None:
    """``vocabulary`` holds the exact scale of a supplier: it comes before the general rules."""
    if not text:
        return None
    folded = words(text)
    for label, grade in (vocabulary or {}).items():
        if words(label) == folded:
            return grade
    return next((grade for pattern, grade in _PATTERNS if pattern.search(folded)), None)


def watch_category(text: str | None) -> WatchCategory | None:
    """Only a category stated by the source, in its own column. A title is not enough."""
    folded = words(text or "")
    return WatchCategory(folded) if folded in set(WatchCategory) else None
