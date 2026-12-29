"""Texts that come from sources, written in files a person opens in a spreadsheet."""

_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def inert[T](value: T) -> T | str:
    """A spreadsheet runs a cell that starts like a formula."""
    return f"'{value}" if isinstance(value, str) and value.startswith(_FORMULA) else value


def original(value: str) -> str:
    """The text as it was before ``inert``."""
    return value[1:] if value.startswith("'") and value[1:].startswith(_FORMULA) else value
