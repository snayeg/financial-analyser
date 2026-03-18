"""
Derives a clean, human-readable merchant name from a raw bank description.
Used at parse time and exposed for user edits.
"""
import re

# Noise patterns to strip before title-casing
_STRIP_PATTERNS = [
    r"\b\d{6,}\b",                          # long ref numbers
    r"\b\d{2}[/-]\d{2}([/-]\d{2,4})?\b",   # dates like 12/03 or 12/03/25
    r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\b",
    r"\*+\d+",                              # *1234 card suffixes
    r"\b(PTY|LTD|CC|INC|LLC|PLC|ZA|SA)\b", # legal suffixes
    r"\bCARD\s*\d+",                        # CARD 1234
    r"\bREF\s*[\w/]+",                      # REF 12345
    r"\bTRF\b",                             # TRF
    r"\bPOS\b",                             # POS
    r"\bPMT\b",                             # PMT
    r"\bPURCHASE\b",
    r"\bPAYMENT\b",
    r"\bTRANSACTION\b",
    r"#\w+",                                # #references
]

_NOISE_RE = re.compile("|".join(_STRIP_PATTERNS), re.IGNORECASE)
_SPACE_RE = re.compile(r"\s{2,}")


def clean_merchant(description: str) -> str:
    """Return a clean, title-cased merchant name from a raw bank description."""
    s = _NOISE_RE.sub(" ", description)
    s = _SPACE_RE.sub(" ", s).strip()
    # Title-case and cap length
    s = s.title()
    return s[:50] if s else description[:50]
