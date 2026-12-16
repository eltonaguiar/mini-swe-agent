"""Text helpers that make lone UTF-16 surrogates safe for the terminal.

Model or tool text can carry lone surrogates (U+D800..U+DFFF), for example a
pasted string or a truncated UTF-16 value. Encoding such text as UTF-8 raises
``UnicodeEncodeError: ... surrogates not allowed`` and ends the run or drops
the trajectory. These helpers replace lone surrogates with U+FFFD and join
valid pairs; they never raise.
"""


def contains_surrogate(text) -> bool:
    """True when *text* has any surrogate code point."""
    return isinstance(text, str) and any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def clean_surrogates(text):
    """Replace lone surrogates and join valid pairs. Never raises."""
    if not isinstance(text, str) or not any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return text
    out = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        o = ord(ch)
        if 0xD800 <= o <= 0xDBFF:
            if i + 1 < n and 0xDC00 <= ord(text[i + 1]) <= 0xDFFF:
                out.append(chr(0x10000 + ((o - 0xD800) << 10) + (ord(text[i + 1]) - 0xDC00)))
                i += 2
                continue
            out.append("\ufffd")
        elif 0xDC00 <= o <= 0xDFFF:
            out.append("\ufffd")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def safe_write_text(path, text, encoding: str = "utf-8") -> None:
    """Write *text* with replacement so a lone surrogate never raises."""
    from pathlib import Path

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(clean_surrogates(text), encoding=encoding, errors="replace")
