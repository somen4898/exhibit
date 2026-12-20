"""Golden set v1: the review sheet, the review record, the split, word overlap and the corpus manifest.

A candidate and the golden item made from it share one id, `q-<citing opinion id>`.
Review is by a model (ADR-0002): one model drafts a query per candidate and a
reviewer, in a separate pass, accepts, rewords or rejects it.
"""

import json
import random
from pathlib import Path
from statistics import median

from exhibit.evaluate import load_corpus, load_golden_set
from exhibit.keyword import tokenize

VERSION = 1
SEED = 0
MAX_ITEMS = 120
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


def build_golden_set(candidates, review, categories):
    """The golden items: every used, accepted row of the review record, with its category and split.

    The split is random within each category, TUNING_SHARE to the tuning
    split, and depends only on SEED and the item ids.
    """
    candidates = {item_id(candidate): candidate for candidate in candidates}
    items = []
    for row in review:
        if "query" in row and row.get("used", True):
            candidate = candidates[row["id"]]
            category = categories["items"].get(row["id"])
            if category not in categories["definitions"]:
                raise ValueError(f"{row['id']}: category {category!r} has no definition")
            items.append({
                "id": row["id"],
                "version": VERSION,
                "query": row["query"],
                "category": category,
                "gold_spans": [
                    {"opinion_id": candidate["cited_opinion"], "start": candidate["start"], "end": candidate["end"]}
                ],
                "citing_opinion": candidate["citing_opinion"],
                "review": row["decision"],
                "drafter": row["drafter"],
                "reviewer": row["reviewer"],
            })
    items.sort(key=lambda item: item["id"])
    rng = random.Random(SEED)
    for category in sorted({item["category"] for item in items}):
        group = [item for item in items if item["category"] == category]
        rng.shuffle(group)
        for position, item in enumerate(group):
            item["split"] = "tuning" if position < round(TUNING_SHARE * len(group)) else "held-out"
    return items


def word_overlap(golden_set, corpus):
    """How much of each query's wording is in its gold span.

    A golden item's overlap is the share of the query's distinct terms that
    also occur in its gold spans, where terms are what keyword search sees:
    English stopwords removed and the rest stemmed. Items are ranked by
    (overlap, id); the lower half of the ranking is `low` and the rest `high`.
    """
    overlaps = {}
    for item in golden_set:
        spans = " ".join(corpus[span["opinion_id"]][span["start"]:span["end"]] for span in item["gold_spans"])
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
    items = build_golden_set(read_jsonl(args.candidates), read_jsonl(args.review), categories)
    write_jsonl(args.out, items)
    print(f"{'category':<24}{'tuning':>8}{'held-out':>10}")
    for category in [*sorted(categories["definitions"]), None]:
        counts = [
            sum(item["split"] == split and category in (item["category"], None) for item in items)
            for split in ("tuning", "held-out")
        ]
        print(f"{category or 'all':<24}{counts[0]:>8}{counts[1]:>10}")
    print(f"wrote {len(items)} golden items (version {VERSION}) to {args.out}")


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
    manifest = corpus_manifest(
        load_golden_set(args.golden_set),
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
