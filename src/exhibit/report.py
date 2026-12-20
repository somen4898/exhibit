"""The comparison report: the ladder of configs scored on the tuning split, written as markdown."""

import random
from dataclasses import replace
from pathlib import Path
from statistics import quantiles

from exhibit.dense import load_embedder
from exhibit.evaluate import (
    BUDGET, DEPTH, METRICS, RERANK_DEPTH, Chunk, Config, evaluate, is_relevant, load_corpus, load_golden_set,
    manifest_hash,
)
from exhibit.rerank import load_reranker

RESAMPLES = 10_000
SEED = 0
# The only two readings a step can get. Neither says "better" or "improves".
WITHIN_NOISE = "within noise: the interval includes zero"
OUTSIDE_NOISE = "the interval excludes zero"

BGE_SMALL = "BAAI/bge-small-en-v1.5"
FLP = "freelawproject/modernbert-embed-base_finetune_512"
RERANKER = "BAAI/bge-reranker-v2-m3"
# The ladder: (name, config, names of the earlier steps it is compared with). Adding a step is adding a line.
# The first config's chunk size is the ladder's own; a step at another chunk size must be the best method at
# that size (highest recall@10, ties by MRR@10), and the report refuses a ladder where it is not.
LADDER = [
    ("keyword", Config(1000, "keyword"), ()),
    ("dense, bge-small", Config(1000, "dense", embedding_model=BGE_SMALL), ("keyword",)),
    ("dense, FLP modernbert", Config(1000, "dense", embedding_model=FLP), ("keyword",)),
    ("hybrid, FLP", Config(1000, "hybrid", embedding_model=FLP), ("dense, FLP modernbert",)),
    ("hybrid, FLP + reranker", Config(1000, "hybrid", embedding_model=FLP, reranker=RERANKER), ("hybrid, FLP",)),
    ("dense, FLP + reranker", Config(1000, "dense", embedding_model=FLP, reranker=RERANKER),
     ("dense, FLP modernbert", "hybrid, FLP + reranker")),
    ("dense, FLP + reranker, 500", Config(500, "dense", embedding_model=FLP, reranker=RERANKER), ("dense, FLP + reranker",)),
    ("dense, FLP + reranker, 2000", Config(2000, "dense", embedding_model=FLP, reranker=RERANKER), ("dense, FLP + reranker",)),
]
HOLE_NOTE = (
    "- **Hole filling:** gold spans were added by hole filling on the tuning split only. A tuning query now has "
    "more ways to be a hit than a held-out query, so the numbers here are no longer comparable with held-out "
    "numbers at the same strictness: the held-out split is scored on mined gold spans alone, which is a lower bound."
)
LADDER_NOTES = [
    "- **Added step:** \"dense, FLP + reranker\" is not in the spec's ladder. The orchestrator added it because "
    "hybrid alone scores below dense alone here, so the spec's ladder would not show the reranker on the stronger "
    "retrieval method.",
]


def paired_comparison(before, after, metric="recall@10", resamples=RESAMPLES, seed=SEED):
    """Compare two evaluate results on the same queries, on a per-query metric that is 1 or 0.

    Returns {gained, lost, difference, interval, reading}: the ids of the queries
    that hit only in `after` and only in `before`, the difference in the metric
    (after minus before), its paired bootstrap 95% interval (queries resampled
    with replacement, percentile method) and WITHIN_NOISE or OUTSIDE_NOISE.
    """
    ids = [query["id"] for query in before["queries"]]
    if ids != [query["id"] for query in after["queries"]]:
        raise ValueError("the two results are not over the same queries, so they cannot be paired")
    if any(query[metric] not in (0, 1) for result in (before, after) for query in result["queries"]):
        raise ValueError(f"{metric} is not 1 or 0 for every query, so queries cannot be counted as gained or lost")
    changes = [int(new[metric] - old[metric]) for old, new in zip(before["queries"], after["queries"])]
    rng = random.Random(seed)
    totals = [sum(rng.choices(changes, k=len(ids))) for _ in range(resamples)]
    cuts = quantiles(totals, n=40, method="inclusive")  # the first and last of 39 cuts are 2.5% and 97.5%
    low, high = cuts[0] / len(ids), cuts[-1] / len(ids)
    return {
        "gained": [query_id for query_id, change in zip(ids, changes) if change > 0],
        "lost": [query_id for query_id, change in zip(ids, changes) if change < 0],
        "difference": sum(changes) / len(ids),
        "interval": (low, high),
        "reading": WITHIN_NOISE if low <= 0 <= high else OUTSIDE_NOISE,
    }


def _table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(cell) for cell in line) + " |" for line in lines)


def score_ladder(ladder, golden_set, corpus, load_embedder=load_embedder, load_reranker=load_reranker,
                 cache_dir="data/index"):
    """Evaluate every config of `ladder` on `golden_set`: {step name: evaluate result}."""
    results, models = {}, {}

    def loaded(load, model):  # each model once, however many configs use it
        if model and model not in models:
            models[model] = load(model)
        return models.get(model)

    for name, config, _ in ladder:
        results[name] = evaluate(config, golden_set, corpus, loaded(load_embedder, config.embedding_model), cache_dir,
                                 loaded(load_reranker, config.reranker))
    return results


def ladder_report(ladder, golden_set, corpus, corpus_manifest_hash, load_embedder=load_embedder,
                  load_reranker=load_reranker, cache_dir="data/index", notes=()):
    """Score every config of `ladder` on the tuning split and return the report as markdown.

    Everything above the "## Timing" heading is the same on every run. `notes` are extra lines for the list
    at the top.
    """
    versions = {item["version"] for item in golden_set}
    if len(versions) != 1:
        raise ValueError(f"golden items of more than one version: {sorted(versions)}")
    tuning = [item for item in golden_set if item["split"] == "tuning"]
    results = score_ladder(ladder, tuning, corpus, load_embedder, load_reranker, cache_dir)

    # The best method is chosen at the ladder's own chunk size, and only it may be run at another.
    own_size = ladder[0][1].chunk_size
    best_name, best_config = max(
        ((name, config) for name, config, _ in ladder if config.chunk_size == own_size),
        key=lambda step: (results[step[0]]["aggregates"]["recall@10"], results[step[0]]["aggregates"]["mrr@10"]),
    )
    for name, config, _ in ladder:
        if config.chunk_size != own_size and replace(config, chunk_size=own_size) != best_config:
            raise ValueError(f"{name!r} is at chunk size {config.chunk_size} but is not the best method at "
                                 f"chunk size {own_size}, which is {best_name!r}")

    best_readings = [
        (compared_with, paired_comparison(results[compared_with], results[best_name])["reading"])
        for name, _, earlier in ladder if name == best_name for compared_with in earlier
    ]
    categories = next(iter(results.values()))["categories"]
    filled = any(span.get("source") == "hole-filling" for item in tuning for span in item["gold_spans"])
    parts = [
        "# The config ladder on the tuning split",
        "Written by `exhibit report`. Do not edit it by hand: run the command again.",
        "\n".join([
            f"- **Split:** the tuning split, {len(tuning)} of the {len(golden_set)} golden items of golden set "
            f"v{versions.pop()}. The held-out split is not scored here.",
            f"- **Corpus manifest hash:** `{corpus_manifest_hash}`",
            f"- **Noise:** with {len(tuning)} tuning queries, one query is {100 / len(tuning):.1f} points of "
            "recall@10, so the intervals below are wide.",
            "- **Metrics:** a query's gold spans are alternatives, so one relevant chunk in the top 10 is a hit. "
            "MRR@10 is 1 / rank of the first relevant chunk and nDCG@10 is 1 / log2(rank + 1) of that same chunk.",
            "- **Characters retrieved:** the total length of a query's top 10 chunks, averaged over the queries.",
            f"- **Recall within {BUDGET:,} characters:** a query's ranked chunks are read in order until the next one "
            f"would pass {BUDGET:,} characters, and the query is a hit if one of those is relevant. Each chunk counts "
            "its full length, so text shared by two overlapping chunks counts twice. This view does not reward a "
            f"config for returning larger chunks. Without a reranker the chunks are read from the top {DEPTH} of the "
            f"retrieval method. With a reranker they are read from the {RERANK_DEPTH} chunks it re-sorted, in its "
            f"order: about 20 chunks at chunk size 500, 10 at 1000 and 5 at 2000, where the top 10 holds about "
            "5,000, 10,000 and 20,000 characters.",
            f"- **Best method:** at chunk size {own_size:,} the config with the highest recall@10, ties broken by "
            f"MRR@10, is \"{best_name}\". It is the only method run at other chunk sizes. This picks what to run at "
            "other sizes; it is not a recommendation."
            + "".join(f" Its difference in recall@10 from \"{compared_with}\" is {reading}." for compared_with, reading in best_readings),
            *notes,
            *([HOLE_NOTE] if filled else []),
        ]),
        "## Configs",
        _table(
            ["Config", "Chunk size", "recall@10", "MRR@10", "nDCG@10", "Characters retrieved",
             f"Recall within {BUDGET:,} characters"],
            [[name, config.chunk_size, *(f"{results[name]['aggregates'][metric]:.4f}" for metric in METRICS),
              f"{results[name]['aggregates']['characters@10']:,.0f}", f"{results[name]['aggregates']['recall@budget']:.4f}"]
             for name, config, _ in ladder],
        ),
        "## Per category",
        "The number after each category is its tuning queries.",
    ]
    for metric, title in zip(METRICS, ("recall@10", "MRR@10", "nDCG@10")):
        parts += [
            f"### {title}",
            _table(
                ["Config", *(f"{category} ({aggregates['queries']})" for category, aggregates in categories.items())],
                [[name, *(f"{aggregates[metric]:.4f}" for aggregates in results[name]["categories"].values())]
                 for name, _, _ in ladder],
            ),
        ]

    if filled:
        mined = {item["id"]: [span for span in item["gold_spans"] if span.get("source") != "hole-filling"] for item in tuning}
        rows = []
        for name, _, _ in ladder:
            hits = [query for query in results[name]["queries"] if query["recall@10"]]
            on_mined = sum(any(is_relevant(Chunk(r["opinion_id"], r["start"], r["end"], ""), mined[query["id"]])
                               for r in query["results"]) for query in hits)
            rows.append([name, f"{on_mined / len(tuning):.4f}", f"{len(hits) / len(tuning):.4f}", len(hits) - on_mined])
        parts += [
            "## Hole filling",
            f"{sum(len(item['gold_spans']) - len(mined[item['id']]) for item in tuning)} gold spans on "
            f"{sum(len(item['gold_spans']) > len(mined[item['id']]) for item in tuning)} tuning queries were added by "
            "hole filling. The first column of numbers scores each config on the mined gold spans alone, which is "
            "how the held-out split is scored; the last counts the queries that are a hit only through an added "
            f"gold span. {sum(len(item['gold_spans']) >= 5 for item in tuning)} tuning queries have 5 or more gold "
            "spans: a query with that many answers in the corpus is a generic question.",
            _table(["Config", "recall@10, mined gold spans only", "recall@10", "Queries gained from hole filling"], rows),
        ]

    parts += [
        "## Steps",
        "Each step is compared with an earlier one on the same queries. Gained are the queries that are a hit in "
        "the step and a miss in the config it is compared with; lost are the reverse. The interval is a paired "
        f"bootstrap 95% interval of the difference: {RESAMPLES:,} resamples of the queries, seed {SEED}, percentile "
        f"method. A step whose interval includes zero reads \"{WITHIN_NOISE}\", and no direction is claimed for it.",
    ]
    for metric, title in (("recall@10", "Top 10 results (recall@10)"), ("recall@budget", f"Within {BUDGET:,} characters")):
        rows = []
        for name, _, earlier in ladder:
            for compared_with in earlier:
                step = paired_comparison(results[compared_with], results[name], metric)
                rows.append([name, compared_with, len(step["gained"]), len(step["lost"]), f"{step['difference']:+.4f}",
                             "[{:+.4f}, {:+.4f}]".format(*step["interval"]), step["reading"]])
        parts += [f"### {title}", _table(["Step", "Compared with", "Gained", "Lost", "Difference", "95% interval", "Reading"], rows)]

    dense = [[name, f"`{config.embedding_model}`", f"`{results[name]['dense']['cache_key']}`", results[name]["dense"]["device"],
              f"{results[name]['dense']['chunks']:,}", f"{results[name]['dense']['over_limit']:,}", f"{results[name]['dense']['max_tokens']:,}"]
             for name, config, _ in ladder if "dense" in results[name]]
    if dense:
        parts += [
            "## Embeddings",
            "Chunks over the input limit are truncated to it.",
            _table(["Config", "Embedding model", "Cache key", "Device", "Chunks", "Chunks over the input limit", "Input limit (tokens)"], dense),
        ]

    reranked = [[name, f"`{config.reranker}`", f"{rerank['pairs']:,}", f"{rerank['over_limit']:,}",
                 f"{rerank['over_limit'] / rerank['pairs']:.1%}", f"{rerank['max_tokens']:,}", rerank["reordered"],
                 rerank["hits_gained"], rerank["hits_lost"]]
                for name, config, _ in ladder if (rerank := results[name].get("rerank")) and rerank["pairs"]]
    if reranked:
        parts += [
            "## Reranker",
            f"The reranker scores each query with each of the top {RERANK_DEPTH} chunks of the retrieval method. "
            "A pair is the query and one chunk together; a pair over the input limit is truncated to it, so the "
            "reranker does not see the end of that chunk. The last three columns count the queries whose top 10 "
            "the reranker changed, and those that became or stopped being hits.",
            _table(["Config", "Reranker", "Pairs", "Pairs over the input limit", "Share over", "Input limit (tokens)",
                    "Top 10 changed", "Became hits", "Stopped being hits"], reranked),
        ]

    rows = []
    for name, config, _ in ladder:
        timing = results[name]["timing"]
        builds = []
        if timing["keyword_build_seconds"] is not None:
            builds.append(f"keyword index {timing['keyword_build_seconds']:.1f} s (built in this run)")
        if timing["embedding_build_seconds"] is not None:
            builds.append(f"embeddings {timing['embedding_build_seconds']:,.0f} s (recorded when they were built and cached)")
        elif "dense" in results[name]:
            builds.append("embeddings cached; the build time was not recorded")
        if "rerank" not in results[name]:
            scoring = ""
        elif timing["rerank_seconds"] is None:
            scoring = "cached; the scoring time was not recorded"
        else:
            scoring = (f"{timing['rerank_seconds']:,.0f} s for {len(tuning)} queries, "
                       f"{timing['rerank_seconds'] / len(tuning):.1f} s per query (recorded when they were scored)")
        rows.append([name, f"{timing['median_query_seconds'] * 1000:.1f} ms", scoring, "; ".join(builds) or "no index"])
    parts += [
        "## Timing",
        "Measured on the machine that wrote this file. On the same machine, the rows of this table are the only "
        "lines of the file that change from one run to the next. Latency is the median over the tuning queries of "
        f"one search for the top {DEPTH} chunks ({RERANK_DEPTH} with a reranker), which is what filling the budget "
        "needs. For a dense or hybrid config it includes embedding the query. It does not count the index build or "
        "the reranker: reranker scores are cached, so the time the reranker took the first time is in its own "
        "column, and a query through a reranked config costs the latency plus the per-query scoring time.",
        _table(["Config", "Median query latency", "Reranker scoring", "Index build time"], rows),
    ]
    return "\n\n".join(parts) + "\n"


def run_report(args):
    report = ladder_report(LADDER, load_golden_set(args.golden_set), load_corpus(args.corpus, args.manifest),
                           manifest_hash(args.manifest), cache_dir=args.cache_dir, notes=LADDER_NOTES)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(report)
    print(f"wrote the report on {len(LADDER)} configs to {args.out}")
