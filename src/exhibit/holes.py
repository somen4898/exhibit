"""Hole filling and the blind re-label.

A hole is a passage that answers a query but is not recorded as a gold span.
The listing pools what the ladder's configs retrieved for the tuning queries
that some config missed; a reviewer (a model, ADR-0002) says which passages
answer their query and quotes the sentences that do; a located quote becomes
an extra gold span. The re-label gives the reviewer items of the second and
third reviews again, blind, and counts how often it agrees with itself.
"""

import random
import re
from pathlib import Path

from exhibit.evaluate import Chunk, is_relevant, load_corpus, load_golden_set, manifest_hash
from exhibit.golden import (
    SECOND_ANSWERS, SECOND_INSTRUCTIONS, THIRD_ANSWERS, THIRD_INSTRUCTIONS, read_jsonl, record_second_review,
    render_second_sheet, write_jsonl,
)
from exhibit.keyword import tokenize
from exhibit.quote_locator import locate_quote
from exhibit.report import LADDER, score_ladder

SEED = 0
PER_SHEET = 30
CONTROLS = 15  # of each kind
MAX_SPAN = 500  # characters; a hole's gold span is passage-sized like the mined ones, never a whole chunk
RELABEL = 20
ANSWERS = ("yes", "no")
NOT_ADDED = ("not located", "too long", "overlaps a gold span")
# The confirmation pass: every yes of the hole review again, on the quoted text alone.
CONFIRM_PER_SHEET = 25
HARD_NEGATIVES = 20
CONFIRM_POSITIVES = 10
CONTEXT = 200  # characters of the opinion shown either side of the marked text, as in the second and third reviews
SENTENCE = (60, MAX_SPAN)  # the shortest and longest sentence a hard negative control may mark
_SENTENCE_END = re.compile(r"(?<=[.?!])[\"”’)]*\s+(?=[\"“(]?[A-Z])")
_ABBREVIATION = re.compile(r"(?:\w\.\w.*|\b\w|\b(?:v|vs|No|Nos|Inc|Corp|Co|Ltd|Cir|Ct|Stat|Rev|Fed|Supp|App|Cf|See|Id|Mr|Mrs|Ms|Dr|Jr|Sr))\.$", re.I)
CONFIRM_INSTRUCTIONS = """\
# Review sheet

You are checking items for a test of a search engine that runs over a collection of about 1,000 United States
federal court opinions. Each item below pairs a query, a question a lawyer might type, with an excerpt from one
opinion. Text is marked in the excerpt, between `[[` and `]]`. The excerpt is cut to a fixed length, so it can start
or stop in the middle of a word, and the marked text can start or stop in the middle of a sentence.

Judge every item on its own, from this sheet alone. For each item give, in this order:

1. `justification`: one sentence, written before the verdict, on what decides this item.
2. `answers`: read the marked text as its complete sentences, finishing a sentence the marks cut. Does that text
   itself answer the question the query asks, so that a lawyer who asked it would accept this as the answer? `yes`
   or `no`. Sentences that contain no marked text do not count.

Be strict. `yes` needs the specific point the query asks about, not the general rule of the area. Text on the
subject of the query, a neighbouring rule, or an answer to a broader or a narrower question is `no`. When you are
unsure, say `no`. A reviewer who says `yes` to everything on the subject is not doing the job, and neither is one
who says `no` to look tough.

Write one line of JSON per item, in the order of the sheet, with the keys in this order:

{"n": 12, "justification": "One sentence.", "answers": "no"}

`n` is the item's number.
"""
HOLE_INSTRUCTIONS = f"""\
# Review sheet

You are checking results of a search engine that runs over a collection of about 1,000 United States federal
court opinions. Each item below pairs a query, a question a lawyer might type, with a passage from one opinion,
printed between a line of `<<<` and a line of `>>>`. A passage is cut at fixed positions, so it can start or stop
in the middle of a word.

Judge every item on its own, from this sheet alone. For each item give, in this order:

1. `justification`: one sentence, written before the verdict, on what decides this item.
2. `answers`: does the passage, as written, answer the question the query asks? `yes` or `no`.
3. `quote`: only when you said `yes`: the sentence or sentences of the passage that answer the query, copied
   character for character. Quote the shortest run of consecutive sentences that answers the query, complete
   sentences where the passage has them, and no more than {MAX_SPAN} characters. Change nothing: no ellipsis, no
   brackets, no corrected spelling, no words left out.

Be strict. A passage on the subject of the query is not an answer: `yes` is only for a passage that states what
the query asks for. A passage that answers a different question about the same subject, that answers only part of
the query, or that would need another passage to answer it, is `no`. When you are unsure, say `no`. A reviewer who
says `yes` to everything on the subject is not doing the job, and neither is one who says `no` to look tough.

Write one line of JSON per item, in the order of the sheet, with the keys in this order:

{{"n": 12, "justification": "One sentence.", "answers": "yes", "quote": "The sentence that answers the query."}}

`n` is the item's number. Leave `quote` out when you said `no`.
"""


def hole_listing(results, golden_set):
    """The passages to review, and the passages left out because they hold a gold span.

    `results` are evaluate results of several configs on the same queries.
    For every query that at least one of them missed, the top results of all
    of them are pooled and overlapping chunks of one opinion are merged into
    one passage, so each stretch of text is read once. Returns two lists of
    {id, opinion_id, start, end}, ordered by query, opinion and start.
    """
    items = {item["id"]: item for item in golden_set}
    pooled = {}
    for result in results:
        for query in result["queries"]:
            pooled.setdefault(query["id"], {"missed": False, "chunks": set()})
            pooled[query["id"]]["missed"] |= not query["recall@10"]
            pooled[query["id"]]["chunks"] |= {(r["opinion_id"], r["start"], r["end"]) for r in query["results"]}
    listing, held = [], []
    for id in sorted(pooled):
        if not pooled[id]["missed"]:
            continue
        passages = []
        for opinion_id, start, end in sorted(pooled[id]["chunks"]):
            if passages and passages[-1]["opinion_id"] == opinion_id and start < passages[-1]["end"]:
                passages[-1]["end"] = max(passages[-1]["end"], end)
            else:
                passages.append({"id": id, "opinion_id": opinion_id, "start": start, "end": end})
        for passage in passages:
            chunk = Chunk(passage["opinion_id"], passage["start"], passage["end"], "")
            (held if is_relevant(chunk, items[id]["gold_spans"]) else listing).append(passage)
    return listing, held


def hole_items(listing, held, golden_set, per_sheet=PER_SHEET, controls=CONTROLS, seed=SEED):
    """What the reviewer is asked, in sheet order: every listed passage, and `controls` controls of each kind.

    A positive control is a passage that holds its query's gold span, so the
    reviewer should say yes. A negative control pairs a query with a passage
    listed for a query in another category, from an opinion the query has no
    passage or gold span in, so the reviewer should say no. Controls are not
    marked on the sheet. The order is random with a fixed seed; `n` numbers
    the items across the sheets.
    """
    rng = random.Random(seed)
    items = {item["id"]: item for item in golden_set}
    opinions = {}
    for passage in [*listing, *held]:
        opinions.setdefault(passage["id"], {span["opinion_id"] for span in items[passage["id"]]["gold_spans"]})
        opinions[passage["id"]].add(passage["opinion_id"])
    rows = [{**passage, "control": None} for passage in listing]
    rows += [{**passage, "control": "positive"} for passage in rng.sample(held, min(controls, len(held)))]
    listed = sorted({passage["id"] for passage in listing})
    for id in rng.sample(listed, min(controls, len(listed))):
        other = rng.choice([passage for passage in listing
                            if items[passage["id"]]["category"] != items[id]["category"]
                            and passage["opinion_id"] not in opinions[id]])
        rows.append({**other, "id": id, "control": "negative", "passage_of": other["id"]})
    rng.shuffle(rows)
    return [{"n": n, "sheet": (n - 1) // per_sheet + 1, **row} for n, row in enumerate(rows, start=1)]


def render_hole_sheet(items, golden_set, corpus_dir, instructions=HOLE_INSTRUCTIONS):
    """The instructions, then for each item only its number, its query and its passage."""
    queries = {item["id"]: item["query"] for item in golden_set}
    sections = [instructions]
    for item in items:
        text = (Path(corpus_dir) / f"{item['opinion_id']}.txt").read_bytes().decode("utf-8")
        sections.append(f"## Item {item['n']}\n\n**Query:** {queries[item['id']]}\n\n"
                        f"<<<\n{text[item['start']:item['end']]}\n>>>\n")
    return "\n".join(sections)


def record_holes(items, answers, golden_set, corpus, reviewer):
    """Read the reviewer's answers back: one row of the hole review record per item, controls included.

    A `yes` on a listed passage has its quote located in the passage; the
    located text is the hole's gold span, `span`. A quote that is absent or
    matches twice, is over MAX_SPAN characters, or overlaps a gold span the
    query already has, gives no span and says why in `not_added`. A control
    never gives a span.
    """
    numbers = [answer["n"] for answer in answers]
    if len(set(numbers)) < len(numbers) or set(numbers) - {item["n"] for item in items}:
        raise ValueError("answers repeat an item number or give one that is on no sheet")
    answers = {answer["n"]: answer for answer in answers}
    gold = {item["id"]: [dict(span) for span in item["gold_spans"]] for item in golden_set}
    rows = []
    for item in items:
        answer = answers.get(item["n"])
        if answer is None:
            raise ValueError(f"item {item['n']}: no answer")
        if answer.get("answers") not in ANSWERS:
            raise ValueError(f"item {item['n']}: answers must be one of {ANSWERS}")
        if not answer.get("justification"):
            raise ValueError(f"item {item['n']}: no justification")
        if (answer["answers"] == "yes") != bool(answer.get("quote")):
            raise ValueError(f"item {item['n']}: a quote goes with yes and only with yes")
        row = {**item, "justification": answer["justification"], "answers": answer["answers"]}
        if answer["answers"] == "yes":
            row["quote"] = answer["quote"]
            if not item["control"]:
                found = locate_quote(answer["quote"], corpus[item["opinion_id"]][item["start"]:item["end"]])
                span = found and {"opinion_id": item["opinion_id"], "start": item["start"] + found[0],
                                  "end": item["start"] + found[1]}
                if not found:
                    row["not_added"] = "not located"
                elif span["end"] - span["start"] > MAX_SPAN:
                    row["not_added"] = "too long"
                elif any(other["opinion_id"] == span["opinion_id"] and other["start"] < span["end"]
                         and span["start"] < other["end"] for other in gold[item["id"]]):
                    row["not_added"] = "overlaps a gold span"
                else:
                    row["span"] = {"start": span["start"], "end": span["end"]}
                    gold[item["id"]].append(span)
        rows.append(row | {"reviewer": reviewer})
    return rows


def tally(rows):
    """Counts of a hole review record, as the lines `record-holes` prints."""
    listed = [row for row in rows if not row["control"]]
    yes = [row for row in listed if row["answers"] == "yes"]
    lines = [f"listed passages: {len(listed)}, yes {len(yes)}, no {len(listed) - len(yes)}",
             f"holes added as gold spans: {sum('span' in row for row in yes)} "
             f"on {len({row['id'] for row in yes if 'span' in row})} queries"]
    lines += [f"quotes not added, {reason}: {sum(row.get('not_added') == reason for row in yes)}" for reason in NOT_ADDED]
    for kind, right in (("positive", "yes"), ("negative", "no")):
        controls = [row for row in rows if row["control"] == kind]
        lines.append(f"{kind} controls answered {right}: {sum(row['answers'] == right for row in controls)} of {len(controls)}")
    return lines


def sentences(text):
    """(start, end) of each sentence of `text`. A period after an abbreviation or an initial does not end one."""
    starts = [0]
    for match in _SENTENCE_END.finditer(text):
        if not _ABBREVIATION.search(text[starts[-1]:match.start()].split()[-1]):
            starts.append(match.end())
    return [(start, start + len(text[start:end].rstrip())) for start, end in zip(starts, [*starts[1:], len(text)])]


def confirmation_items(hole_review, golden_set, corpus, per_sheet=CONFIRM_PER_SHEET, hard_negatives=HARD_NEGATIVES,
                       positives=CONFIRM_POSITIVES, seed=SEED):
    """What the confirming reviewer is asked, in sheet order: every yes of the hole review, and two kinds of control.

    Each item is a query and a marked stretch of one opinion, {id, opinion_id,
    start, end}. For a yes the marked text is the located quote, also when it
    was too long to add, and `first_n` is its row in the hole review. A hard
    negative control is, for a query, a passage of its own listing that the
    hole review answered no, with the sentence marked that shares the most
    terms with the query; of the query's no passages the one whose sentence
    shares the most is taken. It is on the subject and should be answered no.
    A positive control is a tuning query with its mined gold span marked, and
    should be answered yes. Controls are not marked on the sheet.
    """
    rng = random.Random(seed)
    items = {item["id"]: item for item in golden_set}
    rows, refused = [], {}
    for row in hole_review:
        if row["control"]:
            continue
        passage = corpus[row["opinion_id"]][row["start"]:row["end"]]
        if row["answers"] == "no":
            refused.setdefault(row["id"], []).append((row, passage))
        elif found := "span" in row and (row["span"]["start"], row["span"]["end"]) or locate_quote(row["quote"], passage):
            start, end = found if "span" in row else (row["start"] + found[0], row["start"] + found[1])
            rows.append({"id": row["id"], "opinion_id": row["opinion_id"], "start": start, "end": end, "control": None,
                         "first_n": row["n"]})
    for id in rng.sample(sorted(refused), min(hard_negatives, len(refused))):
        query_terms = set(tokenize([items[id]["query"]])[0])
        best = None
        for row, passage in refused[id]:
            for start, end in sentences(passage):
                if SENTENCE[0] <= end - start <= SENTENCE[1]:
                    shared = len(query_terms & set(tokenize([passage[start:end]])[0]))
                    if best is None or shared > best[0]:
                        best = (shared, row, start, end)
        if best:
            _, row, start, end = best
            rows.append({"id": id, "opinion_id": row["opinion_id"], "start": row["start"] + start,
                         "end": row["start"] + end, "control": "hard-negative", "first_n": row["n"]})
    tuning = sorted(id for id, item in items.items() if item["split"] == "tuning")
    for id in rng.sample(tuning, min(positives, len(tuning))):
        span = items[id]["gold_spans"][0]
        rows.append({"id": id, **{key: span[key] for key in ("opinion_id", "start", "end")}, "control": "positive"})
    rng.shuffle(rows)
    return [{"n": n, "sheet": (n - 1) // per_sheet + 1, **row} for n, row in enumerate(rows, start=1)]


def render_confirmation_sheet(items, golden_set, corpus):
    """The instructions, then for each item only its number, its query and the marked text in CONTEXT characters each side."""
    queries = {item["id"]: item["query"] for item in golden_set}
    sections = [CONFIRM_INSTRUCTIONS]
    for item in items:
        text, start, end = corpus[item["opinion_id"]], item["start"], item["end"]
        sections.append(f"## Item {item['n']}\n\n**Query:** {queries[item['id']]}\n\n"
                        f"{text[max(0, start - CONTEXT):start]}[[{text[start:end]}]]{text[end:end + CONTEXT]}\n")
    return "\n".join(sections)


def record_confirmation(items, answers, reviewer):
    """Read the confirming reviewer's answers back: one row of the confirmation record per item, controls included."""
    numbers = [answer["n"] for answer in answers]
    if len(set(numbers)) < len(numbers) or set(numbers) - {item["n"] for item in items}:
        raise ValueError("answers repeat an item number or give one that is on no sheet")
    answers = {answer["n"]: answer for answer in answers}
    rows = []
    for item in items:
        answer = answers.get(item["n"])
        if answer is None:
            raise ValueError(f"item {item['n']}: no answer")
        if answer.get("answers") not in ANSWERS:
            raise ValueError(f"item {item['n']}: answers must be one of {ANSWERS}")
        if not answer.get("justification"):
            raise ValueError(f"item {item['n']}: no justification")
        rows.append({**item, "justification": answer["justification"], "answers": answer["answers"], "reviewer": reviewer})
    return rows


def confirmation_tally(rows):
    """Counts of a confirmation record, as the lines `record-confirmation` prints."""
    lines = []
    for kind, name, right in ((None, "yes verdicts of the hole review", "yes"), ("hard-negative", "hard negative controls", "no"),
                              ("positive", "positive controls", "yes")):
        of_kind = [row for row in rows if row["control"] == kind]
        lines.append(f"{name} answered {right}: {sum(row['answers'] == right for row in of_kind)} of {len(of_kind)}")
    return lines


def relabel_items(second_review, third_review, count=RELABEL, seed=SEED):
    """The items to judge again, blind: `count` items the second or third review judged, half kept, half rejected.

    Sheet 1 is judged as the third review judged it and holds items the
    third review rejected (all of them, or a seeded quarter of `count` when
    there are more) and kept items up to half of `count`. Sheet 2 is judged as the second review judged it and
    holds other items, with the rejected ones the balance still needs. No
    decoy is drawn and no item twice.
    """
    rng = random.Random(seed)
    half = count // 2

    def draw(review, verdict, size, taken=()):
        pool = sorted(row["id"] for row in review if not row["decoy"] and row["verdict"] == verdict and row["id"] not in taken)
        return rng.sample(pool, min(size, len(pool)))

    third = draw(third_review, "reject", half // 2)
    rejected = len(third)
    third += draw(third_review, "keep", half - rejected)
    second = draw(second_review, "reject", half - rejected, third)
    second += draw(second_review, "keep", count - half - len(second), third)
    items = []
    for sheet, (name, review, ids) in enumerate((("third", third_review, third), ("second", second_review, second)), start=1):
        rows = {row["id"]: row for row in review}
        rng.shuffle(ids)
        for id in ids:
            first = {"first_verdict": rows[id]["verdict"]} | ({"first_reason": rows[id]["reason"]} if "reason" in rows[id] else {})
            items.append({"n": len(items) + 1, "id": id, "sheet": sheet, "review": name, **first})
    return items


def record_relabel(items, answers, reviewer):
    """One row per re-labelled item: the first verdict, the new answers and verdict, and whether the verdicts agree."""
    rows = []
    for sheet, questions in ((1, THIRD_ANSWERS), (2, SECOND_ANSWERS)):
        on_sheet = [{**item, "decoy": False} for item in items if item["sheet"] == sheet]
        numbers = {item["n"] for item in on_sheet}
        for row in record_second_review(on_sheet, [a for a in answers if a["n"] in numbers], reviewer, questions):
            del row["decoy"]
            rows.append(row | {"agree": row["verdict"] == row["first_verdict"]})
    if len(answers) != len(rows):
        raise ValueError("answers repeat an item number or give one that is on no sheet")
    return rows


def relabel_results(rows, golden_set):
    """The self-agreement results as markdown."""
    in_set = {item["id"] for item in golden_set}
    agreed = sum(row["agree"] for row in rows)
    lines = [
        "# Blind re-label: the reviewer's agreement with itself",
        "",
        "Written by `exhibit record-relabel`. Do not edit it by hand: run the command again.",
        "",
        f"**Self-agreement: {agreed} of {len(rows)} verdicts.** This is the rate at which a model agrees with itself: "
        f"reviewer `{rows[0]['reviewer']}` judged {len(rows)} items again, in a fresh context that saw no earlier "
        "verdict, with the instructions and the limited context of the review that first judged them. It is not "
        "agreement with a person, and no golden item was changed because of it.",
        "",
        "| Item | Judged as in | First verdict | Re-label | Agree | In the golden set |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        first, new = (row[verdict] + (f": {row[reason]}" if reason in row else "")
                      for verdict, reason in (("first_verdict", "first_reason"), ("verdict", "reason")))
        lines.append(f"| {row['id']} | the {row['review']} review | {first} | {new} | {'yes' if row['agree'] else 'no'} "
                     f"| {'yes' if row['id'] in in_set else 'no'} |")
    for verdict in ("keep", "reject"):
        first = [row for row in rows if row["first_verdict"] == verdict]
        lines += ["", f"First verdict {verdict}: {sum(row['agree'] for row in first)} of {len(first)} agree."]
    return "\n".join(lines) + "\n"


def run_hole_listing(args):
    golden_set = load_golden_set(args.golden_set)
    corpus = load_corpus(args.corpus, args.manifest)
    tuning = [item for item in golden_set if item["split"] == "tuning"]
    results = score_ladder(LADDER, tuning, corpus, cache_dir=args.cache_dir)
    listing, held = hole_listing(results.values(), tuning)
    items = hole_items(listing, held, tuning)
    write_jsonl(args.out, items)
    print(f"{len({passage['id'] for passage in listing})} of {len(tuning)} tuning queries were missed by at least one "
          f"of {len(LADDER)} configs (corpus manifest {manifest_hash(args.manifest)[:12]})")
    print(f"listing: {len(listing)} passages, {sum(p['end'] - p['start'] for p in listing):,} characters; "
          f"{len(held)} more passages hold a gold span and are left out")
    print(f"wrote {len(items)} items ({sum(item['control'] == 'positive' for item in items)} positive and "
          f"{sum(item['control'] == 'negative' for item in items)} negative controls) on {items[-1]['sheet']} sheets, "
          f"{sum(item['end'] - item['start'] for item in items):,} characters, to {args.out}")


def run_hole_sheet(args):
    items = [item for item in read_jsonl(args.listing) if item["sheet"] == args.sheet]
    print(render_hole_sheet(items, load_golden_set(args.golden_set), args.corpus))


def run_record_holes(args):
    items = [{key: row[key] for key in row if key in ("n", "sheet", "id", "opinion_id", "start", "end", "control", "passage_of")}
             for row in read_jsonl(args.listing)]
    opinions = {item["opinion_id"] for item in items}
    corpus = {id: (Path(args.corpus) / f"{id}.txt").read_bytes().decode("utf-8") for id in opinions}
    answers = [answer for path in args.answers for answer in read_jsonl(path)]
    rows = record_holes(items, answers, load_golden_set(args.golden_set), corpus, args.reviewer)
    write_jsonl(args.out, rows)
    print("\n".join(tally(rows)))
    print(f"wrote {len(rows)} review rows to {args.out}")


def _confirmation(args):
    hole_review, golden_set = read_jsonl(args.hole_review), load_golden_set(args.golden_set)
    opinions = {row["opinion_id"] for row in hole_review} | {s["opinion_id"] for item in golden_set for s in item["gold_spans"]}
    corpus = {id: (Path(args.corpus) / f"{id}.txt").read_bytes().decode("utf-8") for id in opinions}
    return confirmation_items(hole_review, golden_set, corpus), golden_set, corpus


def run_confirmation_sheet(args):
    items, golden_set, corpus = _confirmation(args)
    print(render_confirmation_sheet([item for item in items if item["sheet"] == args.sheet], golden_set, corpus))


def run_record_confirmation(args):
    answers = [answer for path in args.answers for answer in read_jsonl(path)]
    rows = record_confirmation(_confirmation(args)[0], answers, args.reviewer)
    write_jsonl(args.out, rows)
    print("\n".join(confirmation_tally(rows)))
    print(f"wrote {len(rows)} confirmation rows to {args.out}")


def _relabel(args):
    return relabel_items(read_jsonl(args.second_review), read_jsonl(args.third_review))


def run_relabel_sheet(args):
    items = [{**item, "query_of": item["id"], "span_of": item["id"]} for item in _relabel(args) if item["sheet"] == args.sheet]
    print(render_second_sheet(items, read_jsonl(args.candidates), read_jsonl(args.review), args.corpus,
                              THIRD_INSTRUCTIONS if args.sheet == 1 else SECOND_INSTRUCTIONS))


def run_record_relabel(args):
    answers = [answer for path in args.answers for answer in read_jsonl(path)]
    rows = record_relabel(_relabel(args), answers, args.reviewer)
    write_jsonl(args.out, rows)
    golden_set = load_golden_set(args.golden_set)
    Path(args.results).write_text(relabel_results(rows, golden_set), encoding="utf-8")
    in_set = {item["id"] for item in golden_set}
    print(f"self-agreement: {sum(row['agree'] for row in rows)} of {len(rows)}")
    for row in rows:
        if not row["agree"]:
            print(f"  disagrees: {row['id']} ({row['review']} review) first {row['first_verdict']}, now {row['verdict']}; "
                  f"{'in' if row['id'] in in_set else 'not in'} the golden set")
    print(f"wrote {len(rows)} rows to {args.out} and the results to {args.results}")


def add_commands(subcommands):
    """The subcommands of hole filling and the re-label."""
    def command(name, run, help, **options):
        parser = subcommands.add_parser(name, help=help)
        for option, default in options.items():
            flag = "--" + option.replace("_", "-")
            if default is int:
                parser.add_argument(flag, type=int, required=True)
            elif default is list:
                parser.add_argument(flag, required=True, nargs="+")
            else:
                parser.add_argument(flag, required=default is None, default=default)
        parser.set_defaults(run=run)

    golden_set, record = "golden/golden_set.jsonl", "golden/hole_review.jsonl"
    reviews = {"second_review": "golden/review2.jsonl", "third_review": "golden/review3.jsonl"}
    command("hole-listing", run_hole_listing, "list what the ladder retrieved for the tuning queries a config missed",
            corpus=None, out=None, manifest="golden/corpus_manifest.json", golden_set=golden_set, cache_dir="data/index")
    command("hole-sheet", run_hole_sheet, "print one sheet of the hole review: queries and passages only",
            corpus=None, sheet=int, listing=record, golden_set=golden_set)
    command("record-holes", run_record_holes, "read the reviewer's answers into the hole review record",
            corpus=None, answers=list, reviewer=None, listing=record, golden_set=golden_set, out=record)
    command("confirmation-sheet", run_confirmation_sheet, "print one sheet of the confirmation of the hole review's yes verdicts",
            corpus=None, sheet=int, hole_review=record, golden_set=golden_set)
    command("record-confirmation", run_record_confirmation, "read the confirming reviewer's answers into the confirmation record",
            corpus=None, answers=list, reviewer=None, hole_review=record, golden_set=golden_set,
            out="golden/hole_confirmation.jsonl")
    command("relabel-sheet", run_relabel_sheet, "print a sheet of the blind re-label (1: as the third review, 2: as the second)",
            corpus=None, sheet=int, candidates="golden/candidates.jsonl", review="golden/review.jsonl", **reviews)
    command("record-relabel", run_record_relabel, "read the re-label answers and write the self-agreement rate",
            answers=list, reviewer=None, golden_set=golden_set, out="golden/relabel.jsonl",
            results="docs/results/self-agreement.md", **reviews)
