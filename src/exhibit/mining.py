"""Mine candidates: verbatim quotes in citing opinions, located in the cited opinion."""

import collections
import functools
import html.parser
import json
import random
from pathlib import Path

from exhibit.citations import find_candidates
from exhibit.fetch import cached, citing_opinions, opinion_id, source_file, source_opinion, stored_text
from exhibit.quote_locator import locate_quote

SEED = 0
SAMPLE = 200
CONTEXT = 200
RECORDED = (
    "citing_opinion", "citing_cite", "court", "citing_sentence", "quote", "cited_opinion", "cited_cite",
    "pin_cite", "pin_cite_end", "start", "end", "context_before", "context_after",
)


def _alnum(text):
    return "".join(ch.lower() for ch in text if ch.isalnum())


class _Pages(html.parser.HTMLParser):
    """Collects an opinion's letters and digits and the page each stretch of them is on.

    Page labels exist only in the source's HTML. Footnotes sit apart from the
    page they were printed on, so text inside one has no known page.
    """

    def __init__(self, first_page):
        super().__init__()
        self.text, self.length, self.in_label, self.asides = [], 0, False, []
        self.pages = [(0, first_page)]  # (position in the text, page from there on)

    def handle_starttag(self, tag, attrs):
        classes = dict(attrs).get("class") or ""
        if tag == "a" and "page-label" in classes:
            self.pages.append((self.length, dict(attrs).get("data-label")))
            self.in_label = True
        elif tag == "aside":
            self.asides.append(self.pages[-1][1])  # the page to go back to when it closes
            if "footnote" in classes:
                self.pages.append((self.length, None))

    def handle_endtag(self, tag):
        if tag == "a":
            self.in_label = False
        elif tag == "aside" and self.asides:
            self.pages.append((self.length, self.asides.pop()))

    def handle_data(self, data):
        if not self.in_label:
            data = _alnum(data)
            self.text.append(data)
            self.length += len(data)


@functools.lru_cache(maxsize=8)
def _pages(html_path, first_page):
    parser = _Pages(first_page)
    parser.feed(html_path.read_bytes().decode("utf-8"))
    return "".join(parser.text), parser.pages


def pages_of(passage, html_path, first_page):
    """Return the (first, last) page `passage` is printed on, or None if that is unknown."""
    text, pages = _pages(html_path, first_page)
    passage = _alnum(passage)
    at = text.find(passage)
    if at < 0:
        return None
    try:
        return tuple(
            int([page for start, page in pages if start <= position][-1])
            for position in (at, at + len(passage) - 1)
        )
    except (TypeError, ValueError):  # in a footnote, or a page label that is not a number
        return None


def _inside_quotation(text, start):
    """Whether the cited opinion is itself quoting at `start`: an unclosed quote mark in the paragraph."""
    paragraph = text[text.rfind("\n", 0, start) + 1:start]
    return paragraph.count("“") > paragraph.count("”") or paragraph.count('"') % 2 == 1


def mine(data_dir, volumes):
    """Return {"sample", "funnel", "courts", "candidates"} for citing opinions in F.3d `volumes`."""
    data_dir = Path(data_dir)
    if not (data_dir / "manifest.json").exists():
        raise SystemExit(f"no manifest in {data_dir}: run `exhibit fetch` first")
    manifest = json.loads((data_dir / "manifest.json").read_text())
    courts = collections.Counter()
    candidates = []

    @functools.cache
    def cited_opinion(case_path):
        cited = source_opinion(data_dir, case_path)
        stored_id = opinion_id(manifest, cited, case_path)
        text = (data_dir / "opinions" / f"{stored_id}.txt").read_bytes().decode("utf-8")
        return stored_id, text, cited

    for citing in citing_opinions(data_dir, volumes):
        court = citing["court"]["name_abbreviation"]
        courts[court] += 1
        for candidate in find_candidates(citing):
            candidate |= {
                "citing_opinion": str(citing["id"]), "citing_cite": citing["citations"][0]["cite"], "court": court,
            }
            candidates.append(candidate)
            # Several opinions can start on the cited page: keep the one that holds the quote.
            for case_path in candidate["case_paths"]:
                stored_id, text, cited = cited_opinion(case_path)
                span = locate_quote(candidate["quote"], text)
                if span:
                    break
            else:
                continue
            start, end = span
            passage = text[start:end]
            if stored_id != str(cited["id"]):
                # Stored from a parallel reporter. The pin cite counts pages in the reporter
                # cited, so find the passage again in that reporter's own text.
                own_text = stored_text(cited)
                own = locate_quote(candidate["quote"], own_text)
                passage = own and own_text[own[0]:own[1]]
            pages = passage and pages_of(
                passage, cached(data_dir, source_file(case_path, "html")), cited["first_page"]
            )
            candidate |= {
                "cited_opinion": stored_id, "cited_cite": cited["citations"][0]["cite"],
                "start": start, "end": end,
                "context_before": text[max(0, start - CONTEXT):start], "context_after": text[end:end + CONTEXT],
                "on_page": bool(pages)
                and pages[0] <= candidate["pin_cite_end"] and pages[1] >= candidate["pin_cite"],
                "quotes_third_opinion": candidate["quotes_third_opinion"] or _inside_quotation(text, start),
            }

    located = [c for c in candidates if "start" in c]
    by_cited = collections.defaultdict(list)
    for c in located:
        by_cited[c["cited_opinion"]].append(c)
    for c in located:
        # A passage quoted by several citing opinions is boilerplate, and would make duplicate golden items.
        c["quoted_by"] = len({
            o["citing_opinion"] for o in by_cited[c["cited_opinion"]] if o["start"] < c["end"] and c["start"] < o["end"]
        })
        c["clean"] = c["on_page"] and not c["quotes_third_opinion"] and c["quoted_by"] == 1
    clean = collections.defaultdict(list)
    for c in located:
        if c["clean"]:
            clean[c["citing_opinion"]].append(c)

    rng = random.Random(SEED)
    one_each = [rng.choice(clean[citing_id]) for citing_id in sorted(clean)]
    sample = sorted(rng.sample(one_each, min(SAMPLE, len(one_each))), key=lambda c: c["citing_opinion"])
    funnel = {
        "citing opinions": sum(courts.values()),
        "candidates": len(candidates),
        "located": len(located),
        "on page": sum(c["on_page"] for c in located),
        "clean": sum(map(len, clean.values())),
        "citing opinions with a clean candidate": len(clean),
        "sampled": len(sample),
    }
    per_court = {
        court: {
            "citing opinions": courts[court],
            "with a clean candidate": sum(c["court"] == court for c in one_each),
            "sampled": sum(c["court"] == court for c in sample),
        }
        for court in sorted(courts)
    }
    return {"sample": sample, "funnel": funnel, "courts": per_court, "candidates": candidates}


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def run_mine(args):
    result = mine(args.data_dir, args.volumes)
    _write(args.out, [{key: c[key] for key in RECORDED} for c in result["sample"]])
    # Every candidate with the stage it reached: the located cited opinions are the pool of distractors.
    _write(args.data_dir / "mining" / "all_candidates.jsonl", result["candidates"])
    print(f"F.3d volumes {args.volumes[0]} to {args.volumes[1]}, federal courts of appeals")
    for stage, count in result["funnel"].items():
        print(f"{stage}: {count}")
    print(f"\n{'court':<12}{'citing opinions':>16}{'with a clean candidate':>24}{'sampled':>9}")
    for court, counts in result["courts"].items():
        print(f"{court:<12}{counts['citing opinions']:>16}{counts['with a clean candidate']:>24}{counts['sampled']:>9}")
    print(f"\nwrote {len(result['sample'])} candidates to {args.out}")
    if len(result["sample"]) < SAMPLE:
        raise SystemExit(
            f"fewer than {SAMPLE} clean candidates from distinct citing opinions: "
            "fetch and mine a wider range of volumes"
        )
