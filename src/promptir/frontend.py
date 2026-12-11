"""Conservative, lossless parsing; unknown syntax is passed through."""

import re

_LITERAL = re.compile(
    r"\b(?:verbatim|exact(?:ly)?|literal(?:ly|mente)?|whitespace|spaces?|spacing|"
    r"espacios?|espaciado|textualmente|exactamente|tal cual|sin modificar|"
    r"character(?:s)?|caracteres|format(?:ting|o)?|indent(?:ation)?|indentaci[oó]n)\b",
    re.IGNORECASE,
)


def protection_reason(text: str) -> str | None:
    if not text:
        return "empty input"
    if _LITERAL.search(text):
        return "possible literal or formatting requirement"
    if any(not (c.isalpha() or c in " .,?!¿¡") for c in text):
        return "non-prose, multiline or unsupported syntax"
    return None
