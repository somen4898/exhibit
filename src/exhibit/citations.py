"""Find verbatim quotes followed by a citation with a pin cite in a citing opinion."""

import re

MIN_QUOTE = 80
_WINDOW = 300  # most characters allowed between the closing quote mark and the citation
_QUOTE = re.compile(r"“([^“”]{%d,2000})”|\"([^\"]{%d,2000})\"" % (MIN_QUOTE, MIN_QUOTE))
_PAGES = r"(\d+)(?:\s?[-–]\s?(\d+))?"


def _squash(reporter):
    return re.sub(r"\s", "", reporter)


def find_candidates(citing):
    """Return one record per quote of at least MIN_QUOTE characters in `citing`
    (an opinion as the source publishes it) that is followed by a citation
    with a pin cite to an opinion the source can supply.

    `case_paths` is the source's name for where it keeps a cited opinion.
    """
    first_pages = {}  # (volume, reporter) -> {first page: case paths, or None if the source has no file}
    for cited in citing["cites_to"]:
        m = re.fullmatch(r"(\d+) (.+) (\d+)", cited["cite"])
        if m:
            first_pages.setdefault((m[1], _squash(m[2])), {})[int(m[3])] = cited.get("case_paths")
    if not first_pages:
        return []

    def volume_starts(m, volume, reporter):
        return first_pages.get((m[volume], _squash(m[reporter])), {})

    reporters = "|".join(
        sorted({r"\s?".join(map(re.escape, reporter)) for _, reporter in first_pages}, key=len, reverse=True)
    )
    citation = re.compile(
        rf"(\d+)\s+({reporters})\s+(\d+)(?:,\s+{_PAGES}\b(?!\s+(?:{reporters})))?"  # 466 U.S. 668, 687
        rf"|(\d+)\s+({reporters})\s+at\s+{_PAGES}"  # 466 U.S. at 687
        rf"|\bId\.,?\s+at\s+{_PAGES}"  # Id. at 687
    )
    candidates = []
    for part in citing["casebody"]["opinions"]:  # majority, concurrence, dissent
        text = part["text"]
        citations, id_paths, last_end = [], None, None
        for m in citation.finditer(text):
            if m[1]:
                paths, pin, pin_end = volume_starts(m, 1, 2).get(int(m[3])), m[4], m[5]
                # A parallel citation (466 U.S. 668, 687, 104 S. Ct. 2052, 2064) is the same
                # opinion again: a later Id. takes its pages from the first reporter named.
                if last_end is None or text[last_end:m.start()].strip() != ",":
                    id_paths = paths
            elif m[6]:
                pin, pin_end = m[8], m[9]
                # The opinion that starts closest before the pin-cited page.
                starts = volume_starts(m, 6, 7)
                before = [page for page in starts if page <= int(pin)]
                paths = id_paths = starts[max(before)] if before else None
            else:
                paths, pin, pin_end = id_paths, m[10], m[11]  # Id.: the opinion cited last
            if pin_end and len(pin_end) < len(pin):  # 687-88 means 687 to 688
                pin_end = pin[: -len(pin_end)] + pin_end
            last_end = m.end()
            citations.append((m.start(), m.end(), paths, pin and int(pin), pin and int(pin_end or pin)))
        for q in _QUOTE.finditer(text):
            following = next((c for c in citations if c[0] >= q.end()), None)
            if not following:
                continue
            start, end, paths, pin, pin_end = following
            if not paths or pin is None or start - q.end() > _WINDOW or "“" in text[q.end():start]:
                continue
            quote = q[1] or q[2]
            sentence_start = max(text.rfind(". ", 0, q.start()), text.rfind("\n", 0, q.start())) + 1
            after = text[end:end + 250]
            candidates.append({
                "quote": quote,
                "citing_sentence": text[sentence_start:end].strip(),
                "case_paths": paths,
                "pin_cite": pin,
                "pin_cite_end": pin_end,
                "quotes_third_opinion": bool(
                    "‘" in quote
                    or re.search(r"\(quoting\b", after[:120])
                    or re.search(r"quotation marks?\)? omitted", after)
                ),
            })
    return candidates
