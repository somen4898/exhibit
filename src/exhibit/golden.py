"""The golden set: the review sheets, the review records, the split, word overlap and the corpus manifest.

A candidate and the golden item made from it share one id, `q-<citing opinion id>`.
Review is by a model (ADR-0002): one model drafts a query per candidate and a
reviewer, in a separate pass, accepts, rewords or rejects it. A second review
then judges every passed item from the query and the gold span alone, and a
third judges the items it rejected as fragments on the sentence the gold span
is in.
"""

import json
import random
from pathlib import Path
from statistics import median

from exhibit.evaluate import load_corpus, load_golden_set
from exhibit.keyword import tokenize

SEED = 0
MAX_ITEMS = 120
MIN_ITEMS = 100  # below this, the golden set is topped up from unused items that passed the later reviews
TUNING_SHARE = 0.6
CORPUS_SIZE = 1000
SPOT_CHECK = 20
# Why the reviewer rejects a candidate.
REASONS = {
    "not answered": "the gold span does not answer the query",
    "fragment": "the gold span makes no sense on its own",
    "boilerplate": "many opinions state the passage in near-identical words",
    "vague": "the query is too vague to have this gold span as its answer",
}
# The second review: each question's answers, the passing one first, then the question each reason code fails.
SECOND_ANSWERS = {
    "answered": ("yes", "partly", "no"),
    "specific": ("specific", "generic"),
    "standalone": ("standalone", "fragment"),
    "leak": ("no", "yes"),
}
SECOND_REASONS = {"not-answered": "answered", "generic": "specific", "fragment": "standalone", "leak": "leak"}
SHEETS = 7
DECOYS = 10
SECOND_INSTRUCTIONS = """\
# Review sheet

You are checking items for a test of a search engine that runs over a collection of about 1,000 United States
federal court opinions. Each item below pairs a query, a question a lawyer might type, with a passage from one
opinion. The marked text, between `[[` and `]]`, is claimed to be the text that answers the query. The text outside
the marks only shows where the marked text sits in the opinion; it is not part of the claimed answer.

Judge every item on its own, from this sheet alone. For each item answer these, in this order:

1. `answered`: does the marked text itself (not the surrounding context) answer the query? `yes`, `partly` or `no`.
2. `specific`: is the query specific enough that this passage is the kind of thing it asks for (`specific`), or
   would many unrelated passages in a collection of 1,000 federal opinions answer it just as well (`generic`)?
3. `standalone`: does the marked text make sense read alone (`standalone`), or is it a fragment that needs the
   surrounding text to mean anything (`fragment`)?
4. `leak`: does the query repeat distinctive wording of the marked text? `no` or `yes`.
5. `justification`: one sentence, written before the verdict, on what decides this item.
6. `verdict`: `keep` or `reject`. A rejection has exactly one `reason`: `not-answered`, `generic`, `fragment` or
   `leak`, the most serious problem you found.

Be strict. `partly` answered, a `generic` query, a `fragment` or a `leak` each mean `reject`, and when you are
unsure, reject. A reviewer who keeps everything is not doing the job, and neither is one who rejects to look
tough: each verdict must follow from your own answers to 1 to 4. `keep` is only for an item you answered `yes`,
`specific`, `standalone`, `no`.

Write one line of JSON per item, in the order of the sheet, with the keys in this order:

{"n": 12, "answered": "partly", "specific": "specific", "standalone": "fragment", "leak": "no", \
"justification": "One sentence.", "verdict": "reject", "reason": "fragment"}

`n` is the item's number. Leave `reason` out when the verdict is `keep`.
"""
# The third review: the items the second rejected as fragments, judged on the sentence around the gold span.
THIRD_ANSWERS = {"answered": SECOND_ANSWERS["answered"], "leak": SECOND_ANSWERS["leak"]}
THIRD_SHEETS = 4
THIRD_DECOYS = 8
THIRD_INSTRUCTIONS = """\
# Review sheet

You are checking items for a test of a search engine that runs over a collection of about 1,000 United States
federal court opinions. Each item below pairs a query, a question a lawyer might type, with an excerpt from one
opinion. Text is marked in the excerpt, between `[[` and `]]`. The marked text is often only part of a sentence.
The excerpt is cut to a fixed length, so it can start or stop in the middle of a word.

Judge every item on its own, from this sheet alone. For each item answer these, in this order:

1. `answered`: read the complete sentence or sentences that contain the marked text. Do they, as written in the
   opinion, answer the query? `yes`, `partly` or `no`. Sentences that do not contain any marked text do not count.
2. `leak`: does the query repeat distinctive wording of the marked text? `no` or `yes`.
3. `justification`: one sentence, written before the verdict, on what decides this item.
4. `verdict`: `keep` or `reject`. `keep` is only for an item you answered `yes` and `no`. A rejection has exactly
   one `reason`: `not-answered` when you answered `partly` or `no` to 1, otherwise `leak`.

Be strict: `partly` means `reject`, and when you are unsure, reject. A reviewer who keeps everything is not doing
the job, and neither is one who rejects to look tough: each verdict must follow from your own answers to 1 and 2.

Write one line of JSON per item, in the order of the sheet, with the keys in this order:

{"n": 12, "answered": "partly", "leak": "no", "justification": "One sentence.", "verdict": "reject", \
"reason": "not-answered"}

`n` is the item's number. Leave `reason` out when the verdict is `keep`.
"""


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path, rows):
    Path(path).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def item_id(candidate):
    return f"q-{candidate['citing_opinion']}"


def render_sheet(candidates, corpus_dir, notes=None):
    """Markdown showing each candidate's citing sentence and its gold span in context, then its note."""
    sections = []
    for candidate in candidates:
        text = (Path(corpus_dir) / f"{candidate['cited_opinion']}.txt").read_bytes().decode("utf-8")
        sections.append(
            f"## {item_id(candidate)}\n\n"
            f"**Citing sentence:** {candidate['citing_sentence']}\n\n"
            "**Gold span in context** (the gold span is between `[[` and `]]`):\n\n"
            f"{candidate['context_before']}[[{text[candidate['start']:candidate['end']]}]]{candidate['context_after']}\n"
            + (f"\n{notes[item_id(candidate)]}\n" if notes else "")
        )
    return "\n".join(sections)


def record_review(candidates, drafts, decisions, drafter, reviewer):
    """Read the reviewer's decisions back: one row of the review record per candidate.

    `drafts` are {id, query}; `decisions` are {id, decision, query if reworded,
    reason if rejected, note (optional)}. When more than MAX_ITEMS are
    accepted, a seeded random MAX_ITEMS are used and the rest are marked
    `"used": false`.
    """
    drafts = {draft["id"]: draft["query"] for draft in drafts}
    decisions = {decision["id"]: decision for decision in decisions}
    rows = []
    for candidate in candidates:
        id = item_id(candidate)
        if id not in drafts or id not in decisions:
            raise ValueError(f"{id}: every candidate needs a drafted query and a decision")
        decision = decisions[id]
        row = {"id": id, "decision": decision["decision"], "draft": drafts[id], "drafter": drafter, "reviewer": reviewer}
        if decision["decision"] == "accepted":
            row["query"] = drafts[id]
        elif decision["decision"] == "reworded":
            if not decision.get("query") or decision["query"] == drafts[id]:
                raise ValueError(f"{id}: a reworded item needs a query that differs from the draft")
            row["query"] = decision["query"]
        elif decision["decision"] == "rejected":
            if decision.get("reason") not in REASONS:
                raise ValueError(f"{id}: a rejection needs a reason, one of {sorted(REASONS)}")
            row["reason"] = decision["reason"]
        else:
            raise ValueError(f"{id}: unknown decision {decision['decision']!r}")
        if decision.get("note"):
            row["note"] = decision["note"]
        rows.append(row)
    kept = sorted(row["id"] for row in rows if "query" in row)
    if len(kept) > MAX_ITEMS:
        kept = set(random.Random(SEED).sample(kept, MAX_ITEMS))
        for row in rows:
            if "query" in row:
                row["used"] = row["id"] in kept
    return rows


def second_review_items(review, categories):
    """What the second reviewer is asked, in order: every item that passed the first review, and DECOYS decoys.

    A decoy pairs the query of one golden item with the gold span of an item
    in another category, so its right verdict is known: reject, not-answered.
    Items are dealt to SHEETS sheets in a seeded random order, a decoy never
    onto the sheet of the items it is made from. `n` numbers the items across
    the sheets and is all the reviewer sees of an item's identity.
    """
    rng = random.Random(SEED)
    ids = sorted(row["id"] for row in review if "query" in row)
    rng.shuffle(ids)
    items = [{"id": id, "decoy": False, "query_of": id, "span_of": id, "sheet": position % SHEETS + 1}
             for position, id in enumerate(ids)]
    sheet = {item["id"]: item["sheet"] for item in items}
    categorised = sorted(row["id"] for row in review if "query" in row and row.get("used", True))
    for number, query_of in enumerate(rng.sample(categorised, DECOYS), start=1):
        span_of = rng.choice([id for id in categorised if categories["items"][id] != categories["items"][query_of]])
        free = [other for other in range(1, SHEETS + 1) if other not in (sheet[query_of], sheet[span_of])]
        items.append({"id": f"decoy-{number:02}", "decoy": True, "query_of": query_of, "span_of": span_of,
                      "sheet": rng.choice(free)})
    rng.shuffle(items)
    items.sort(key=lambda item: item["sheet"])
    return [{"n": n, **item} for n, item in enumerate(items, start=1)]


def third_review_items(review, second_review, categories):
    """What the third reviewer is asked: every item the second review rejected as a fragment, and THIRD_DECOYS decoys.

    As `second_review_items`, on THIRD_SHEETS sheets. Each sheet gets the
    same number of decoys, and no item is the source of two decoys.
    """
    rng = random.Random(SEED)
    ids = sorted(row["id"] for row in second_review if not row["decoy"] and row.get("reason") == "fragment")
    rng.shuffle(ids)
    items = [{"id": id, "decoy": False, "query_of": id, "span_of": id, "sheet": position % THIRD_SHEETS + 1}
             for position, id in enumerate(ids)]
    sheet = {item["id"]: item["sheet"] for item in items}
    used = {row["id"] for row in review if "query" in row and row.get("used", True)}
    pool = sorted(used & set(ids))
    for number in range(1, THIRD_DECOYS + 1):
        on = (number - 1) % THIRD_SHEETS + 1
        free = [id for id in pool if sheet[id] != on]
        if len({categories["items"][id] for id in free}) < 2:
            raise ValueError(f"too few fragments in two categories to make {THIRD_DECOYS} decoys")
        query_of = rng.choice(free)
        span_of = rng.choice([id for id in free if categories["items"][id] != categories["items"][query_of]])
        pool = [id for id in pool if id not in (query_of, span_of)]
        items.append({"id": f"decoy-{number:02}", "decoy": True, "query_of": query_of, "span_of": span_of, "sheet": on})
    rng.shuffle(items)
    items.sort(key=lambda item: item["sheet"])
    return [{"n": n, **item} for n, item in enumerate(items, start=1)]


def render_second_sheet(items, candidates, review, corpus_dir, instructions=SECOND_INSTRUCTIONS):
    """The instructions, then for each item only its number, its query and its gold span marked in context."""
    candidates = {item_id(candidate): candidate for candidate in candidates}
    queries = {row["id"]: row["query"] for row in review if "query" in row}
    sections = [instructions]
    for item in items:
        candidate = candidates[item["span_of"]]
        text = (Path(corpus_dir) / f"{candidate['cited_opinion']}.txt").read_bytes().decode("utf-8")
        sections.append(
            f"## Item {item['n']}\n\n"
            f"**Query:** {queries[item['query_of']]}\n\n"
            f"{candidate['context_before']}[[{text[candidate['start']:candidate['end']]}]]{candidate['context_after']}\n"
        )
    return "\n".join(sections)


def record_second_review(items, answers, reviewer, questions=SECOND_ANSWERS):
    """Read the second reviewer's answers back: one row of the second review record per item, decoys included.

    A verdict that does not follow from its own answers is refused: `keep`
    needs the passing answer to every question, and a rejection's reason
    must name a question the reviewer answered otherwise. The third review
    is recorded the same way, with THIRD_ANSWERS as its `questions`.
    """
    numbers = [answer["n"] for answer in answers]
    if len(set(numbers)) < len(numbers) or set(numbers) - {item["n"] for item in items}:
        raise ValueError("answers repeat an item number or give one that is on no sheet")
    answers = {answer["n"]: answer for answer in answers}
    rows = []
    for item in items:
        answer = answers.get(item["n"])
        if answer is None:
            raise ValueError(f"item {item['n']}: no answer")
        failed = set()
        for question, allowed in questions.items():
            if answer.get(question) not in allowed:
                raise ValueError(f"item {item['n']}: {question} must be one of {allowed}")
            if answer[question] != allowed[0]:
                failed.add(question)
        if not answer.get("justification"):
            raise ValueError(f"item {item['n']}: no justification")
        if answer.get("verdict") == "keep":
            if failed:
                raise ValueError(f"item {item['n']}: kept although it fails {sorted(failed)}")
        elif answer.get("verdict") != "reject" or SECOND_REASONS.get(answer.get("reason")) not in failed:
            raise ValueError(f"item {item['n']}: a rejection needs a reason that its own answers give")
        row = {key: value for key, value in item.items() if not (key in ("query_of", "span_of") and not item["decoy"])}
        row |= {question: answer[question] for question in questions}
        row |= {"justification": answer["justification"], "verdict": answer["verdict"]}
        if answer["verdict"] == "reject":
            row["reason"] = answer["reason"]
        rows.append(row | {"reviewer": reviewer})
    return rows


def build_golden_set(candidates, review, categories, second_review=None, manifest=None, third_review=None,
                     hole_review=None, hole_confirmation=None):
    """The golden items: every used, accepted row of the review record, with its category and split.

    The split is random within each category, TUNING_SHARE to the tuning
    split, and depends only on SEED and the item ids.

    With a second review record, the items it rejected are left out and the
    rest keep their split. With a third review record as well, an item the
    second review rejected as a fragment stays in when the third kept it: a
    gold span marks where the answer is, and may be a fragment of it. Below
    MIN_ITEMS, unused items that passed are added in a seeded order, each to
    the split its category is short of; with a corpus `manifest`, only those
    whose cited opinion it lists, because the corpus is fixed. Any item
    removed or added makes every item version 2. Each item says how it
    passed: `second_review` is `kept` or `fragment`, and a `fragment` item
    has `third_review` `kept`.

    With a hole review record, every row of it that has a `span` adds that
    gold span to its item, after the mined one, with its `source`
    (`hole-filling`), reviewer and justification; the mined span of such an
    item is marked `mined`. Holes go on tuning items only. Every item is
    then version 3. With a confirmation record as well, only the holes it
    answered yes are added, and each says who confirmed it and why.
    """
    candidates = {item_id(candidate): candidate for candidate in candidates}

    def golden_item(row):
        candidate = candidates[row["id"]]
        category = categories["items"].get(row["id"])
        if category not in categories["definitions"]:
            raise ValueError(f"{row['id']}: category {category!r} has no definition")
        return {
            "id": row["id"],
            "version": 1,
            "query": row["query"],
            "category": category,
            "gold_spans": [
                {"opinion_id": candidate["cited_opinion"], "start": candidate["start"], "end": candidate["end"]}
            ],
            "citing_opinion": candidate["citing_opinion"],
            "review": row["decision"],
            "drafter": row["drafter"],
            "reviewer": row["reviewer"],
        }

    items = [golden_item(row) for row in review if "query" in row and row.get("used", True)]
    items.sort(key=lambda item: item["id"])
    rng = random.Random(SEED)
    for category in sorted({item["category"] for item in items}):
        group = [item for item in items if item["category"] == category]
        rng.shuffle(group)
        for position, item in enumerate(group):
            item["split"] = "tuning" if position < round(TUNING_SHARE * len(group)) else "held-out"
    if second_review is None:
        return items

    second = {row["id"]: row for row in second_review if not row["decoy"]}
    third = {row["id"]: row for row in third_review or [] if not row["decoy"]}
    passes = {}
    for row in review:
        if "query" not in row:
            continue
        if row["id"] not in second:
            raise ValueError(f"{row['id']}: passed the first review and has no second review")
        verdict = second[row["id"]]
        if verdict["verdict"] == "keep":
            passes[row["id"]] = {"second_review": "kept", "second_reviewer": verdict["reviewer"]}
        elif verdict["reason"] == "fragment" and third_review is not None:
            if row["id"] not in third:
                raise ValueError(f"{row['id']}: rejected as a fragment and has no third review")
            if third[row["id"]]["verdict"] == "keep":
                passes[row["id"]] = {
                    "second_review": "fragment", "second_reviewer": verdict["reviewer"],
                    "third_review": "kept", "third_reviewer": third[row["id"]]["reviewer"],
                }
    kept = [item for item in items if item["id"] in passes]
    spare = sorted(
        (
            row for row in review
            if row.get("used") is False and row["id"] in passes
            and (manifest is None or candidates[row["id"]]["cited_opinion"] in manifest)
        ),
        key=lambda row: row["id"],
    )
    random.Random(SEED).shuffle(spare)
    for row in spare[:max(0, MIN_ITEMS - len(kept))]:
        item = golden_item(row)
        group = [other["split"] for other in kept if other["category"] == item["category"]]
        item["split"] = "tuning" if group.count("tuning") < TUNING_SHARE * (len(group) + 1) else "held-out"
        kept.append(item)
    kept.sort(key=lambda item: item["id"])
    version = 1 if [item["id"] for item in kept] == [item["id"] for item in items] else 2
    kept = [item | {"version": version} | passes[item["id"]] for item in kept]
    if hole_review is None:
        return kept
    by_id = {item["id"]: item for item in kept}
    confirmations = {row["first_n"]: row for row in hole_confirmation or [] if not row["control"]}
    for row in hole_review:
        if "span" not in row:
            continue
        confirmed = {}
        if hole_confirmation is not None:
            if row["n"] not in confirmations:
                raise ValueError(f"hole review row {row['n']}: a yes with no confirmation")
            second = confirmations[row["n"]]
            if second["answers"] != "yes":
                continue
            confirmed = {"confirmed_by": second["reviewer"], "confirmation": second["justification"]}
        item = by_id[row["id"]]
        if item["split"] != "tuning":
            raise ValueError(f"{row['id']}: a hole can only be filled on a tuning item")
        item["gold_spans"][0]["source"] = "mined"
        item["gold_spans"].append({"opinion_id": row["opinion_id"], **row["span"], "source": "hole-filling",
                                   "reviewer": row["reviewer"], "justification": row["justification"], **confirmed})
    return [item | {"version": 3} for item in kept]


def word_overlap(golden_set, corpus):
    """How much of each query's wording is in its gold span.

    A golden item's overlap is the share of the query's distinct terms that
    also occur in its gold spans, leaving out spans added by hole filling: a
    query was drafted from its mined span, not from a hole. Terms are what
    keyword search sees: English stopwords removed and the rest stemmed. Items
    are ranked by (overlap, id); the lower half of the ranking is `low` and
    the rest `high`.
    """
    overlaps = {}
    for item in golden_set:
        spans = " ".join(corpus[span["opinion_id"]][span["start"]:span["end"]] for span in item["gold_spans"]
                         if span.get("source") != "hole-filling")
        query_terms, span_terms = map(set, tokenize([item["query"], spans]))
        overlaps[item["id"]] = len(query_terms & span_terms) / len(query_terms) if query_terms else 0.0
    ranked = sorted(overlaps, key=lambda id: (overlaps[id], id))
    half = len(ranked) // 2
    return {"overlap": overlaps, "median": median(overlaps.values()), "low": ranked[:half], "high": ranked[half:]}


def corpus_manifest(golden_set, stored, mined, size=CORPUS_SIZE):
    """The manifest of a corpus of `size` opinions: the golden items' cited opinions plus seeded random distractors.

    `stored` is the manifest of every stored opinion and `mined` is every
    candidate mining found. Distractors are other cited opinions mining
    located. No citing opinion is ever in the corpus.
    """
    cited = {span["opinion_id"] for item in golden_set for span in item["gold_spans"]}
    citing = {item["citing_opinion"] for item in golden_set} | {candidate["citing_opinion"] for candidate in mined}
    if cited & citing:
        raise ValueError(f"cited opinions {sorted(cited & citing)} are also citing opinions: drop those golden items")
    pool = {candidate["cited_opinion"] for candidate in mined if "cited_opinion" in candidate} - cited - citing
    distractors = random.Random(SEED).sample(sorted(pool), size - len(cited))
    return {id: stored[id] for id in sorted(cited | set(distractors))}


def run_review_sheet(args):
    candidates = read_jsonl(args.candidates)
    notes = args.drafts and {draft["id"]: f"**Drafted query:** {draft['query']}" for draft in read_jsonl(args.drafts)}
    batch, batches = args.batch
    print(render_sheet(candidates[batch - 1::batches], args.corpus, notes))


def second_or_third(args):
    """The items and the instructions of the second review, or of the third when `--third` is given."""
    review = read_jsonl(args.review)
    categories = json.loads(Path(args.categories).read_text(encoding="utf-8"))
    if args.third:
        return third_review_items(review, read_jsonl(args.second_review), categories), THIRD_INSTRUCTIONS, THIRD_ANSWERS
    return second_review_items(review, categories), SECOND_INSTRUCTIONS, SECOND_ANSWERS


def run_second_review_sheet(args):
    items, instructions, _ = second_or_third(args)
    print(render_second_sheet(
        [item for item in items if item["sheet"] == args.sheet], read_jsonl(args.candidates), read_jsonl(args.review),
        args.corpus, instructions,
    ))


def run_record_second_review(args):
    items, _, questions = second_or_third(args)
    answers = [answer for path in args.answers for answer in read_jsonl(path)]
    rows = record_second_review(items, answers, args.reviewer, questions)
    out = args.out or ("golden/review3.jsonl" if args.third else "golden/review2.jsonl")
    write_jsonl(out, rows)
    tally = {}
    for row in rows:
        key = ("decoy " if row["decoy"] else "") + row["verdict"] + (f": {row['reason']}" if "reason" in row else "")
        tally[key] = tally.get(key, 0) + 1
    for key in sorted(tally):
        print(f"{key}: {tally[key]}")
    print(f"wrote {len(rows)} review rows to {out}")


def run_record_review(args):
    decisions = [decision for path in args.decisions for decision in read_jsonl(path)]
    rows = record_review(read_jsonl(args.candidates), read_jsonl(args.drafts), decisions, args.drafter, args.reviewer)
    write_jsonl(args.out, rows)
    tally = {}
    for row in rows:
        key = row["decision"] + (f": {row['reason']}" if "reason" in row else "") + ("" if row.get("used", True) else ", not used")
        tally[key] = tally.get(key, 0) + 1
    for key in sorted(tally):
        print(f"{key}: {tally[key]}")
    print(f"wrote {len(rows)} decisions to {args.out}")


def run_golden_set(args):
    categories = json.loads(Path(args.categories).read_text(encoding="utf-8"))
    items = build_golden_set(
        read_jsonl(args.candidates), read_jsonl(args.review), categories, read_jsonl(args.second_review),
        json.loads(Path(args.manifest).read_text(encoding="utf-8")), read_jsonl(args.third_review),
        read_jsonl(args.hole_review), read_jsonl(args.hole_confirmation),
    )
    write_jsonl(args.out, items)
    print(f"{'category':<24}{'tuning':>8}{'held-out':>10}")
    for category in [*sorted(categories["definitions"]), None]:
        counts = [
            sum(item["split"] == split and category in (item["category"], None) for item in items)
            for split in ("tuning", "held-out")
        ]
        print(f"{category or 'all':<24}{counts[0]:>8}{counts[1]:>10}")
    print(f"wrote {len(items)} golden items (version {items[0]['version']}) to {args.out}")


def run_overlap(args):
    golden_set = load_golden_set(args.golden_set)
    report = word_overlap(golden_set, load_corpus(args.corpus, args.manifest))
    for half in ("low", "high"):
        for id in report[half]:
            print(f"{id}  {report['overlap'][id]:.4f}  {half}")
    print(f"median overlap: {report['median']:.4f} over {len(golden_set)} golden items")
    for half in ("low", "high"):
        print(f"{half}-overlap half: {' '.join(report[half])}")


def run_corpus_manifest(args):
    # The corpus was fixed on the golden items of the first review (version 1) and never redrawn: later reviews
    # removed items and hole filling added gold spans, and drawing from those would change the distractors.
    manifest = corpus_manifest(
        build_golden_set(read_jsonl(args.candidates), read_jsonl(args.review),
                         json.loads(Path(args.categories).read_text(encoding="utf-8"))),
        json.loads((args.data_dir / "manifest.json").read_text()),
        read_jsonl(args.data_dir / "mining" / "all_candidates.jsonl"),
    )
    args.out.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    characters = sum(len((args.data_dir / "opinions" / f"{id}.txt").read_bytes().decode("utf-8")) for id in manifest)
    print(f"wrote {len(manifest)} opinions ({characters} characters) to {args.out}")


def run_spot_check(args):
    golden_set = {item["id"]: item for item in load_golden_set(args.golden_set)}
    chosen = set(random.Random(SEED).sample(sorted(golden_set), SPOT_CHECK))
    notes = {
        id: f"**Query:** {golden_set[id]['query']}\n\n**Category:** {golden_set[id]['category']}\n\n**Agree or disagree:**"
        for id in chosen
    }
    print(
        f"# Optional spot check of {SPOT_CHECK} golden items\n\n"
        "The golden set is model-reviewed; nobody has checked these items. For each one, write `agree` after "
        "**Agree or disagree:** if the gold span answers the query, otherwise `disagree` and a few words on why.\n"
        f"The agreement rate is the number of `agree` out of {SPOT_CHECK}.\n"
    )
    print(render_sheet([c for c in read_jsonl(args.candidates) if item_id(c) in chosen], args.corpus, notes))
