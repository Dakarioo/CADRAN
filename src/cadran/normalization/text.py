"""Text folding used for comparisons. The original text is always stored separately."""

import re
import unicodedata

_SPACES = re.compile(r"\s+")
# Letters that Unicode decomposition does not reduce to ASCII.
_SPECIAL = str.maketrans({"ß": "ss", "œ": "oe", "æ": "ae", "ø": "o", "’": "'", "‘": "'", "–": "-", "—": "-"})


def clean(text: str) -> str:
    """Normalise Unicode compatibility forms and whitespace, keeping case and accents."""
    return _SPACES.sub(" ", unicodedata.normalize("NFKC", text)).strip()


def fold(text: str) -> str:
    """Lowercase, accent-free form of a text."""
    lowered = clean(text).casefold().translate(_SPECIAL)
    decomposed = unicodedata.normalize("NFKD", lowered)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def words(text: str) -> str:
    """Folded text where every separator is a single space: suited to whole-word searches."""
    return re.sub(r"[^a-z0-9]+", " ", fold(text)).strip()
