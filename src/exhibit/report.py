"""The comparison report: the ladder of configs scored on the tuning split, written as markdown."""

import random
from pathlib import Path
from statistics import quantiles

from exhibit.dense import load_embedder
from exhibit.evaluate import BUDGET, DEPTH, METRICS, Config, evaluate, load_corpus, load_golden_set, manifest_hash

RESAMPLES = 10_000
SEED = 0
# The only two readings a step can get. Neither says "better" or "improves".
WITHIN_NOISE = "within noise: the interval includes zero"
OUTSIDE_NOISE = "the interval excludes zero"

BGE_SMALL = "BAAI/bge-small-en-v1.5"
FLP = "freelawproject/modernbert-embed-base_finetune_512"
# The ladder: (name, config, name of the earlier step it is compared with). Adding a step is adding a line.
LADDER = [
    ("keyword", Config(1000, "keyword"), None),
    ("dense, bge-small", Config(1000, "dense", embedding_model=BGE_SMALL), "keyword"),
    ("dense, FLP modernbert", Config(1000, "dense", embedding_model=FLP), "keyword"),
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


def ladder_report(ladder, golden_set, corpus, corpus_manifest_hash, load_embedder=load_embedder, cache_dir="data/index"):
    """Score every config of `ladder` on the tuning split and return the report as markdown.

    Everything above the "## Timing" heading is the same on every run.
    """
    versions = {item["version"] for item in golden_set}
    if len(versions) != 1:
        raise ValueError(f"golden items of more than one version: {sorted(versions)}")
    tuning = [item for item in golden_set if item["split"] == "tuning"]
    results = {}
    for name, config, _ in ladder:
        embedder = load_embedder(config.embedding_model) if config.embedding_model else None
        results[name] = evaluate(config, tuning, corpus, embedder, cache_dir)

    categories = next(iter(results.values()))["categories"]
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
            "config for returning larger chunks.",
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

    parts += [
        "## Steps",
        "Each step is compared with an earlier one on the same queries. Gained are the queries that are a hit in "
        "the step and a miss in the config it is compared with; lost are the reverse. The interval is a paired "
        f"bootstrap 95% interval of the difference: {RESAMPLES:,} resamples of the queries, seed {SEED}, percentile "
        f"method. A step whose interval includes zero reads \"{WITHIN_NOISE}\", and no direction is claimed for it.",
    ]
    for metric, title in (("recall@10", "Top 10 results (recall@10)"), ("recall@budget", f"Within {BUDGET:,} characters")):
        rows = []
        for name, _, compared_with in ladder:
            if compared_with:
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

    rows = []
    for name, config, _ in ladder:
        timing = results[name]["timing"]
        if timing["index_build_seconds"] is None:
            build = "cached; the build time was not recorded" if "dense" in results[name] else "no index"
        elif "dense" in results[name]:
            build = f"{timing['index_build_seconds']:,.0f} s (recorded when the embeddings were built and cached)"
        else:
            build = f"{timing['index_build_seconds']:.1f} s (built in this run)"
        rows.append([name, f"{timing['median_query_seconds'] * 1000:.1f} ms", build])
    parts += [
        "## Timing",
        "Measured on the machine that wrote this file. On the same machine, the rows of this table are the only "
        "lines of the file that change from one run to the next. Latency is the median over the tuning queries of "
        f"one search for the top {DEPTH} chunks, which is what filling the budget needs (for a dense config it "
        "includes embedding the query), not counting the index build.",
        _table(["Config", "Median query latency", "Index build time"], rows),
    ]
    return "\n\n".join(parts) + "\n"


def run_report(args):
    report = ladder_report(LADDER, load_golden_set(args.golden_set), load_corpus(args.corpus, args.manifest),
                           manifest_hash(args.manifest), cache_dir=args.cache_dir)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(report)
    print(f"wrote the report on {len(LADDER)} configs to {args.out}")
