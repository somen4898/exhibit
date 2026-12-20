"""Error analysis: the tuning-split queries the recommended config fails, and why.

`diagnose` runs the config and computes, for every query, the facts a cause
label needs. The listing shows each failure with those facts, its gold spans
and what was retrieved instead. Two passes label every failure with one cause:
a first labeller and, separately, a reviewer (both models, ADR-0002) whose
label stands. The analysis is written from the facts and the label record.
"""

from collections import Counter
from dataclasses import asdict
from pathlib import Path

from exhibit.dense import dense_search, load_embedder
from exhibit.evaluate import K, RERANK_DEPTH, Config, chunk_corpus, is_relevant, load_corpus, load_golden_set
from exhibit.golden import read_jsonl, word_overlap, write_jsonl
from exhibit.report import FLP, RERANKER, _table
from exhibit.rerank import cached_reranker, load_reranker

# Decided by the orchestrator before the held-out split was scored: the ladder step "dense, FLP + reranker".
RECOMMENDED = Config(1000, "dense", embedding_model=FLP, reranker=RERANKER)
DEEP = 1000  # how far down dense retrieval a relevant chunk is looked for
CONTEXT = 200  # characters of the opinion shown either side of a gold span, as in the reviews
WRITE_UPS = 5
EXCERPT = 300  # characters of a retrieved chunk quoted in a write-up
GENERIC = 5  # a query with this many gold spans or more is a generic one

GOLDEN_SET_ERROR = "golden-set error"
SPLIT = "gold span split across chunks"
RANKING = "ranking"
WRONG_PASSAGE = "right opinion but wrong passage"
VOCABULARY = "vocabulary mismatch"
WRONG_OPINION = "wrong opinion"
# In order of precedence: a failure gets the first cause that applies. Only the first needs judgment;
# `rule_label` gives the others from the computed facts.
CAUSES = {
    GOLDEN_SET_ERROR: (
        "The fault is in the golden set, not the search: the passage at the gold span does not answer the query, or "
        "a chunk in the top 10 answers the query and is not recorded as a gold span (a hole that hole filling "
        "missed), or the query is too generic to have one answer."),
    SPLIT: "No chunk contains at least half of any of the query's gold spans, so no chunk could be relevant.",
    RANKING: (
        f"A relevant chunk was among the {RERANK_DEPTH} chunks dense retrieval passed to the reranker, and the "
        f"reranker left it below rank {K}."),
    WRONG_PASSAGE: (
        f"No relevant chunk was among the {RERANK_DEPTH}, and a chunk in the top {K} comes from an opinion that "
        "holds a gold span: the search found the opinion and not the place in it."),
    VOCABULARY: (
        f"No relevant chunk was among the {RERANK_DEPTH}, no chunk in the top {K} comes from an opinion that holds a "
        "gold span, and the query shares no stemmed term with its mined gold span."),
    WRONG_OPINION: (
        f"No relevant chunk was among the {RERANK_DEPTH} and no chunk in the top {K} comes from an opinion that "
        "holds a gold span, although the query shares at least one stemmed term with its mined gold span."),
}
LABEL_INSTRUCTIONS = f"""\
# Failures of the recommended config on the tuning split

Written by `exhibit error-listing`. Do not edit it by hand: run the command again.

A search engine runs over about 1,000 United States federal court opinions cut into chunks of 1,000 characters.
Each section below is one query the search failed: none of its top {K} chunks contains at least half of a gold
span, a passage recorded as answering the query. A section has the query, facts computed from the run, every gold
span marked between `[[` and `]]` in {CONTEXT} characters of context each side, and the top {K} chunks that were
retrieved instead. Chunks are cut at fixed positions, so they can start or stop in the middle of a word.

## How to label

Give every failure exactly one cause. The causes are in order of precedence: go down the list and take the first
one that applies.

{chr(10).join(f"{n}. **{cause}**: {definition}" for n, (cause, definition) in enumerate(CAUSES.items(), start=1))}

Cause 1 needs your judgment: read the query, the gold spans and all {K} retrieved chunks. Be strict about it. A
retrieved chunk on the subject of the query is not an answer: it must state what the query asks for. A gold span
that marks a fragment is fine when the sentence it sits in answers the query. Causes 2 to 6 follow from the
computed facts.

Write one line of JSON per failure, with the keys in this order:

{{"id": "q-1234567", "justification": "One sentence on what decides this failure.", "label": "ranking"}}

When the label is "{GOLDEN_SET_ERROR}" because retrieved chunks answer the query, add `"answered_by": [3]`, the
ranks of those chunks.
"""


def diagnose(config, golden_set, corpus, embedder=None, cache_dir="data/index", reranker=None):
    """Run a dense config with a reranker; return one row per golden item with the facts a cause label needs.

    A row has `hit` (a relevant chunk in the top K), `dense_rank` (the rank of the first relevant chunk in
    dense retrieval, looked for down to DEEP; None when deeper), `rerank_rank` (its rank among the
    RERANK_DEPTH chunks after reranking; None when the reranker never saw one), the same three under `mined`
    for the mined gold spans alone, `gold_opinion_in_top` (a top K chunk is from an opinion that holds a
    gold span), `unreachable_spans` (gold spans that no chunk contains half of), `gold_spans` (how many),
    `overlap` (the share of the query's stemmed terms in its mined gold span, as `word_overlap` defines it)
    and `results`, the top K chunks. Everything is the same on every run.
    """
    chunks = chunk_corpus(corpus, config.chunk_size, config.chunk_overlap)
    nearest, _ = dense_search(config, corpus, chunks, embedder or load_embedder(config.embedding_model), cache_dir)
    rerank, _, _ = cached_reranker(config, reranker or load_reranker(config.reranker), cache_dir)
    overlap = word_overlap(golden_set, corpus)["overlap"]
    of_opinion = {}
    for chunk in chunks:
        of_opinion.setdefault(chunk.opinion_id, []).append(chunk)
    rows = []
    for item in golden_set:
        deep = [chunks[i] for i in nearest(item["query"], DEEP)]
        # The same 50 chunks in the same order as `evaluate` hands the reranker, so its cached scores are reused.
        reranked = rerank(item["query"], deep[:RERANK_DEPTH])

        def positions(spans):
            before, after = (next((rank for rank, chunk in enumerate(ranked, start=1) if is_relevant(chunk, spans)), None)
                             for ranked in (deep, reranked))
            return {"hit": after is not None and after <= K, "dense_rank": before, "rerank_rank": after}

        spans = item["gold_spans"]
        gold_opinions = {span["opinion_id"] for span in spans}
        rows.append({
            "id": item["id"],
            "category": item["category"],
            "query": item["query"],
            **positions(spans),
            "mined": positions([span for span in spans if span.get("source") != "hole-filling"]),
            "gold_opinion_in_top": any(chunk.opinion_id in gold_opinions for chunk in reranked[:K]),
            "unreachable_spans": sum(not any(is_relevant(chunk, [span]) for chunk in of_opinion[span["opinion_id"]])
                                     for span in spans),
            "gold_spans": len(spans),
            "overlap": overlap[item["id"]],
            "results": [{**chunk._asdict(), "relevant": is_relevant(chunk, spans)} for chunk in reranked[:K]],
        })
    return rows


def rule_label(row):
    """The cause the computed facts give a failure: the first of CAUSES that applies, leaving out the judged one."""
    if row["unreachable_spans"] == row["gold_spans"]:
        return SPLIT
    if row["rerank_rank"]:
        return RANKING
    if row["gold_opinion_in_top"]:
        return WRONG_PASSAGE
    return VOCABULARY if row["overlap"] == 0 else WRONG_OPINION


def _dense(row):
    return f"rank {row['dense_rank']:,}" if row["dense_rank"] else f"below {DEEP:,}"


def _reranked(row):
    return f"rank {row['rerank_rank']}" if row["rerank_rank"] else f"not among the {RERANK_DEPTH}"


def _marked(span, corpus):
    text, start, end = corpus[span["opinion_id"]], span["start"], span["end"]
    return f"{text[max(0, start - CONTEXT):start]}[[{text[start:end]}]]{text[end:end + CONTEXT]}"


def render_listing(rows, golden_set, corpus):
    """The labelling instructions, then every failure: its query, facts, gold spans in context and top K chunks."""
    items = {item["id"]: item for item in golden_set}
    sections = [LABEL_INSTRUCTIONS]
    for row in rows:
        if row["hit"]:
            continue
        spans = items[row["id"]]["gold_spans"]
        gold_opinions = {span["opinion_id"] for span in spans}
        lines = [
            f"## {row['id']}", "",
            f"**Query:** {row['query']}", "",
            "**Facts, computed:**", "",
            "- Best relevant chunk in dense retrieval, before the reranker: "
            + (f"rank {row['dense_rank']:,} of the top {DEEP:,}" if row["dense_rank"] else f"not in the top {DEEP:,}")
            + f". The reranker saw the top {RERANK_DEPTH}.",
            "- Best relevant chunk after reranking: "
            + (f"rank {row['rerank_rank']} of {RERANK_DEPTH}" if row["rerank_rank"] else f"not among the {RERANK_DEPTH}") + ".",
            f"- A chunk in the top {K} comes from an opinion that holds a gold span: "
            f"{'yes' if row['gold_opinion_in_top'] else 'no'}.",
            f"- Gold spans: {row['gold_spans']}. Gold spans that no chunk contains at least half of: "
            f"{row['unreachable_spans']}.",
            f"- Share of the query's stemmed terms that appear in its mined gold span: {row['overlap']:.4f}.",
        ]
        for n, span in enumerate(spans, start=1):
            lines += ["", f"### Gold span {n} of {len(spans)}: opinion {span['opinion_id']}, characters {span['start']} "
                          f"to {span['end']}, {'added by hole filling' if span.get('source') == 'hole-filling' else 'mined'}",
                      "", _marked(span, corpus)]
        for rank, chunk in enumerate(row["results"], start=1):
            lines += ["", f"### Retrieved, rank {rank}: opinion {chunk['opinion_id']}, characters {chunk['start']} to "
                          f"{chunk['end']}" + ("; this opinion holds a gold span" if chunk["opinion_id"] in gold_opinions else ""),
                      "", "<<<", chunk["text"], ">>>"]
        sections.append("\n".join(lines) + "\n")
    return "\n".join(sections)


def record_labels(first, review, labeller, reviewer):
    """Join the two labelling passes into the label record: one row per failure, ordered by id.

    Each pass is a list of {id, label, justification}; the review may add
    `answered_by`, the ranks of retrieved chunks that answer the query. Both
    must label the same failures, each once, with one of CAUSES. The
    reviewer's label is the row's `label`; the first labeller's is kept
    beside it, with whether they agree.
    """
    passes = []
    for name, answers in (("first pass", first), ("review", review)):
        ids = [answer["id"] for answer in answers]
        if len(set(ids)) < len(ids):
            raise ValueError(f"the {name} labels a failure twice")
        for answer in answers:
            if not isinstance(answer.get("label"), str) or answer["label"] not in CAUSES:
                raise ValueError(f"{answer['id']}, {name}: the label must be one of {list(CAUSES)}")
            if not answer.get("justification"):
                raise ValueError(f"{answer['id']}, {name}: no justification")
        passes.append({answer["id"]: answer for answer in answers})
    first, review = passes
    if set(first) != set(review):
        raise ValueError(f"the two passes label different failures: {sorted(set(first) ^ set(review))}")
    return [
        {"id": id, "first_label": first[id]["label"], "first_justification": first[id]["justification"],
         "labeller": labeller, "label": review[id]["label"], "justification": review[id]["justification"],
         "reviewer": reviewer, "agree": first[id]["label"] == review[id]["label"],
         **({"answered_by": review[id]["answered_by"]} if review[id].get("answered_by") else {})}
        for id in sorted(first)
    ]


def _cell(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def error_analysis(config, rows, labels, golden_set, corpus, notes=""):
    """The analysis as markdown, from `diagnose` rows and the label record.

    Raises unless the record labels every failure exactly once. `notes` is
    recorded prose, printed as it is under its own heading.
    """
    failures = [row for row in rows if not row["hit"]]
    labelled = Counter(label["id"] for label in labels)
    for problem, ids in (("no label", [row["id"] for row in failures if row["id"] not in labelled]),
                         ("more than one label", [id for id, count in labelled.items() if count > 1]),
                         ("not a failure", sorted(set(labelled) - {row["id"] for row in failures}))):
        if ids:
            raise ValueError(f"{problem}: {', '.join(ids)}")
    labels = {label["id"]: label for label in labels}
    for label in labels.values():
        if label["label"] not in CAUSES:
            raise ValueError(f"{label['id']}: the label must be one of {list(CAUSES)}")
    items = {item["id"]: item for item in golden_set}
    counts = Counter(label["label"] for label in labels.values())
    agreed = sum(label["agree"] for label in labels.values())
    by_rule = sum(labels[row["id"]]["label"] == rule_label(row) for row in failures)
    labellers, reviewers = (sorted({label[key] for label in labels.values()}) for key in ("labeller", "reviewer"))
    settings = ", ".join(f"{key} {value}" for key, value in asdict(config).items())

    parts = [
        "# Error analysis of the recommended config",
        "Written by `exhibit error-analysis`. Do not edit it by hand: run the command again.",
        f"The recommended config ({settings}) fails **{len(failures)} of the {len(rows)} tuning-split queries** of "
        f"golden set v{items[rows[0]['id']]['version']}: none of its top {K} chunks is relevant to any of the query's "
        "gold spans. This file says why, one cause per failure. The held-out split is not looked at here.",
        "**What is computed and what is recorded.** The failures, the ranks, the other facts, the label the rule "
        "gives, the tables and the choice of the five write-ups are computed by the command from the cached "
        "embeddings and reranker scores, and come out the same on every run. The cause labels and their "
        "justifications are recorded in `golden/error_labels.jsonl`, and the section \"Reading the counts\" is "
        "recorded in `golden/error_notes.md`. Every label was given by a model, not a person: a first pass by "
        f"`{'`, `'.join(labellers)}`, then a separate pass by the reviewer `{'`, `'.join(reviewers)}` in a fresh "
        "context that saw the query, the gold spans, the retrieved chunks, the facts and the definitions, and not "
        "the first label. [`error-listing.md`](error-listing.md) is exactly what both read.",
        "## Counts per cause",
        "A failure gets the first cause in this order that applies. The first cause is a judgment; the other five "
        "follow from the computed facts.",
        _table(["Cause", "Failures", "Definition"], [[cause, counts[cause], definition] for cause, definition in CAUSES.items()]),
        f"**Agreement between the two passes:** they agreed on {agreed} of {len(failures)} failures. Where they "
        "differ the reviewer's label stands, and both are in the table below. "
        f"The reviewer's label is the one the rule gives from the facts for {by_rule} of {len(failures)}; any other "
        "is a judgment that departs from the rule.",
        "## Every failure",
        f"Dense rank is the rank of the best relevant chunk in dense retrieval, looked for down to {DEEP:,}; the "
        f"reranker saw the top {RERANK_DEPTH}. Word overlap is the share of the query's stemmed terms that appear "
        "in its mined gold span.",
        _table(
            ["Query", "Category", "Cause", "First pass", "Rule", "Dense rank", "After reranking",
             f"Gold opinion in top {K}", "Word overlap", "Gold spans", "Reviewer's justification"],
            [[row["id"], row["category"], labels[row["id"]]["label"], labels[row["id"]]["first_label"], rule_label(row),
              _dense(row).removeprefix("rank "), _reranked(row).removeprefix("rank "),
              "yes" if row["gold_opinion_in_top"] else "no", f"{row['overlap']:.4f}", row["gold_spans"],
              _cell(labels[row["id"]]["justification"])] for row in failures]),
    ]

    # The write-ups: one failure of each cause in turn, in order of precedence and then id, until there are five.
    of_cause = {cause: [row for row in failures if labels[row["id"]]["label"] == cause] for cause in CAUSES}
    chosen = [group[turn] for turn in range(len(failures)) for group in of_cause.values() if turn < len(group)][:WRITE_UPS]
    parts += [
        f"## {'Five' if len(chosen) == 5 else len(chosen)} failures written up",
        "Chosen by the command to cover the causes: one failure of each cause in turn, in the order of the table "
        "of counts. The full text of every gold span and retrieved chunk is in [`error-listing.md`](error-listing.md).",
    ]
    for row in chosen:
        label, spans = labels[row["id"]], items[row["id"]]["gold_spans"]
        answered = label.get("answered_by", [])
        lines = [
            f"### {row['id']}: {label['label']}",
            f"**Query:** {row['query']}",
            f"**Gold span** (opinion {spans[0]['opinion_id']}, marked between `[[` and `]]`"
            + (f"; the first of {len(spans)}" if len(spans) > 1 else "") + f"): {_cell(_marked(spans[0], corpus))}",
            "**What ranked instead:**",
            "\n".join(
                f"{rank}. Opinion {chunk['opinion_id']}"
                + (", which holds a gold span elsewhere" if any(s["opinion_id"] == chunk["opinion_id"] for s in spans) else "")
                + ("; the reviewer says this chunk answers the query" if rank in answered else "")
                + f": \"{_cell(chunk['text'][:EXCERPT])}...\""
                for rank, chunk in enumerate(row["results"], start=1) if rank <= 3 or rank in answered),
            f"**Cause:** {label['label']}. {label['justification']} The best relevant chunk was at {_dense(row)} in "
            f"dense retrieval and {_reranked(row)} after reranking."
            + ("" if label["agree"] else f" The first pass said \"{label['first_label']}\": {label['first_justification']}"),
        ]
        parts.append("\n\n".join(lines))

    mined_only = [row for row in rows if row["hit"] and not row["mined"]["hit"]]
    generic = [row for row in rows if row["gold_spans"] >= GENERIC]
    others = len(rows) - len(generic)
    parts += [
        "## Failures on mined gold spans only",
        f"Scored on mined gold spans only, the way the held-out split is scored, the config fails "
        f"{len(failures) + len(mined_only)} of {len(rows)} tuning-split queries: the {len(failures)} above and "
        f"{len(mined_only)} that are a hit only through a gold span added by hole filling. For those "
        f"{len(mined_only)} the search returned a passage that answers the query, and not the one the citing "
        "opinion quoted. The ranks in this table are of the mined gold span's chunk.",
        _table(["Query", "Category", "Gold spans", "Rank of the hit", "Mined span, dense rank", "Mined span, after reranking"],
               [[row["id"], row["category"], row["gold_spans"], row["rerank_rank"], _dense(row["mined"]).removeprefix("rank "),
                 _reranked(row["mined"]).removeprefix("rank ")] for row in mined_only]),
        "## Generic queries",
        f"{len(generic)} tuning-split queries have {GENERIC} or more gold spans, which marks them as generic: many "
        f"passages answer them. {sum(row['hit'] for row in generic)} of those {len(generic)} are hits, against "
        f"{sum(row['hit'] for row in rows) - sum(row['hit'] for row in generic)} of the other {others}. "
        f"On mined gold spans only the count is {sum(row['mined']['hit'] for row in generic)} of the {len(generic)}. "
        "They stay in the golden set.",
        _table(["Query", "Gold spans", "Hit", "Hit on the mined span only"],
               [[row["id"], row["gold_spans"], "yes" if row["hit"] else "no", "yes" if row["mined"]["hit"] else "no"]
                for row in generic]),
    ]
    if notes:
        parts += ["## Reading the counts",
                  f"Recorded, not computed: written by `{'`, `'.join(labellers)}` after reading the counts above.",
                  notes.strip()]
    return "\n\n".join(parts) + "\n"


def _diagnose_tuning(args):
    golden_set = load_golden_set(args.golden_set)
    corpus = load_corpus(args.corpus, args.manifest)
    tuning = [item for item in golden_set if item["split"] == "tuning"]
    return diagnose(RECOMMENDED, tuning, corpus, cache_dir=args.cache_dir), tuning, corpus


def run_error_listing(args):
    rows, tuning, corpus = _diagnose_tuning(args)
    Path(args.out).write_text(render_listing(rows, tuning, corpus), encoding="utf-8")
    failures = [row for row in rows if not row["hit"]]
    print(f"{len(failures)} of {len(rows)} tuning-split queries fail: recall@{K} {1 - len(failures) / len(rows):.4f}")
    for row in failures:
        print(f"  {row['id']}  dense {_dense(row)}; after reranking {_reranked(row)}; by the rule: {rule_label(row)}")
    print(f"wrote the listing to {args.out}")


def run_record_error_labels(args):
    record = record_labels(read_jsonl(args.first), read_jsonl(args.review), args.labeller, args.reviewer)
    write_jsonl(args.out, record)
    print(f"the two passes agree on {sum(row['agree'] for row in record)} of {len(record)} failures")
    for row in record:
        if not row["agree"]:
            print(f"  disagree: {row['id']} first pass \"{row['first_label']}\", reviewer \"{row['label']}\" (stands)")
    print(f"wrote {len(record)} rows to {args.out}")


def run_error_analysis(args):
    rows, tuning, corpus = _diagnose_tuning(args)
    labels = read_jsonl(args.labels)
    notes = Path(args.notes).read_text(encoding="utf-8") if Path(args.notes).exists() else ""
    Path(args.out).write_text(error_analysis(RECOMMENDED, rows, labels, tuning, corpus, notes), encoding="utf-8")
    counts = Counter(label["label"] for label in labels)
    print(f"{len(labels)} failures of {len(rows)} tuning-split queries, each with exactly one cause label")
    for cause in CAUSES:
        print(f"  {cause}: {counts[cause]}")
    print(f"wrote the analysis to {args.out}")


def add_commands(subcommands):
    """The subcommands of the error analysis."""
    def command(name, run, help, **options):
        parser = subcommands.add_parser(name, help=help)
        for option, default in options.items():
            parser.add_argument("--" + option.replace("_", "-"), required=default is None, default=default)
        parser.set_defaults(run=run)

    run_options = {"corpus": None, "manifest": "golden/corpus_manifest.json", "golden_set": "golden/golden_set.jsonl",
                   "cache_dir": "data/index"}
    record = "golden/error_labels.jsonl"
    command("error-listing", run_error_listing,
            "list every tuning-split query the recommended config fails, with what was retrieved instead",
            **run_options, out="docs/results/error-listing.md")
    command("record-error-labels", run_record_error_labels, "join the two labelling passes into the label record",
            first=None, review=None, labeller=None, reviewer=None, out=record)
    command("error-analysis", run_error_analysis, "write the error analysis from the label record",
            **run_options, labels=record, notes="golden/error_notes.md", out="docs/results/error-analysis.md")
