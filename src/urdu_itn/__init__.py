"""urdu-itn: inverse text normalization for Urdu (spoken numbers -> written digits)."""

from .normalizer import Change, Options, explain, normalize
from .parser import Parsed, parse_digit_run, parse_number
from . import lexicon


def parse(words: str):
    """Parse a spoken Urdu number such as ``"ڈھائی ہزار"``.

    Returns an ``int`` (or a ``fractions.Fraction`` for values like 2.5), or
    ``None`` if ``words`` is not *entirely* one number.
    """
    keys = [lexicon.fold(w) for w in words.split()]
    if not keys:
        return None
    parsed = parse_number(keys, 0, allow_bare_scale=True)
    if parsed is None or parsed.end != len(keys):
        return None
    return int(parsed.value) if parsed.value.denominator == 1 else parsed.value


__version__ = "0.1.0"
__all__ = ["Change", "Options", "explain", "normalize", "parse", "parse_number", "parse_digit_run", "lexicon", "__version__"]
