"""Locate a verbatim quote in an opinion's stored text."""

import functools
import itertools
import re

_UNIFY = dict.fromkeys("“”„‟″", '"') | dict.fromkeys("‘’′`", "'") | dict.fromkeys("–—―‐‑−", "-")
_ALTERED = re.compile(r"(\[[^\]]{0,60}\])|\.(?: ?\.){2,3}|…")
_BRACKET_GAP = ".{0,60}?"
_ELLIPSIS_GAP = ".{0,400}?"
_GAPS = ("", _BRACKET_GAP, _ELLIPSIS_GAP)


@functools.lru_cache(maxsize=4)
def _normalise(text):
    """Collapse whitespace and unify quote and dash characters.

    Returns the normalised copy and, for each of its characters, the offset
    of the character it came from in `text`.
    """
    out, offsets = [], []
    for i, ch in enumerate(text):
        if ch.isspace():
            if out and out[-1] == " ":
                continue
            ch = " "
        out.append(_UNIFY.get(ch, ch))
        offsets.append(i)
    return "".join(out), offsets


def _pattern(quote):
    norm = _normalise(quote)[0].strip(" ,.;:")
    pieces, pos = [], 0
    for m in _ALTERED.finditer(norm):
        pieces += [re.escape(norm[pos:m.start()].strip()), _BRACKET_GAP if m[1] else _ELLIPSIS_GAP]
        pos = m.end()
    pieces.append(re.escape(norm[pos:].strip()))
    # A gap at either end would stretch the match over text that is not quoted.
    while pieces and pieces[0] in _GAPS:
        pieces.pop(0)
    while pieces and pieces[-1] in _GAPS:
        pieces.pop()
    if not pieces:
        return None
    # "[w]hen" quotes "When": take the one altered letter back into the span.
    lead = r"\w?" if re.match(r"\[\w\]\w", norm) else ""
    return re.compile(lead + "".join(pieces))


def locate_quote(quote, text):
    """Return (start, end) offsets of `quote` in `text`, or None.

    Tries an exact match, then a match that tolerates whitespace, quote and
    dash variants, bracketed alterations and ellipses. Returns None when the
    quote is absent or matches more than once.
    """
    pattern = _pattern(quote)
    if pattern is None:
        return None
    norm, offsets = _normalise(text)
    matches = list(itertools.islice(pattern.finditer(norm), 2))
    if len(matches) != 1:
        return None
    exact = text.find(quote)
    if exact >= 0:  # keeps the quote's own closing punctuation in the span
        return exact, exact + len(quote)
    return offsets[matches[0].start()], offsets[matches[0].end() - 1] + 1
