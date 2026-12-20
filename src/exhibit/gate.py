"""The gate: compare a fresh evaluation of the gate config with the committed baseline."""

import json
from fractions import Fraction
from pathlib import Path

from exhibit.dense import load_embedder
from exhibit.evaluate import METRICS, Config, evaluate, load_corpus, load_golden_set, manifest_hash
from exhibit.rerank import load_reranker

ALLOWED_DROP = Fraction(1, 100)  # the drop in recall@10 the gate allows


BASELINES = {"ci": "golden/baseline.json", "recommended": "golden/baseline-recommended.json"}


def evaluate_gate_config(config_path, golden_set_path, corpus_dir, manifest_path, gate="ci", cache_dir="data/index",
                         device=None, load_embedder=load_embedder, load_reranker=load_reranker):
    """Evaluate one config of the gate config record on the whole golden set, in the form its baseline file stores.

    The record names two configs: `ci`, which the required check runs on every pull request, and
    `recommended`, which needs models and is run on a developer's machine. A config with models also
    records which embeddings and reranker scores it used and on what device.
    """
    config = Config(**json.loads(Path(config_path).read_text())[gate])
    golden_set = load_golden_set(golden_set_path)
    versions = {item["version"] for item in golden_set}
    if len(versions) != 1:
        raise ValueError(f"golden items of more than one version in {golden_set_path}: {sorted(versions)}")
    result = evaluate(
        config, golden_set, load_corpus(corpus_dir, manifest_path),
        load_embedder(config.embedding_model, device) if config.embedding_model else None, cache_dir,
        load_reranker(config.reranker, device) if config.reranker else None,
    )
    queries = []
    for query in result["queries"]:
        flags = [chunk["relevant"] for chunk in query["results"]]
        queries.append(
            {
                "id": query["id"],
                "category": query["category"],
                **{metric: query[metric] for metric in METRICS},
                "rank": flags.index(True) + 1 if True in flags else None,  # of the first relevant chunk
            }
        )
    return {
        "golden_set_version": versions.pop(),
        "corpus_manifest_hash": manifest_hash(manifest_path),
        "config": result["config"],
        **{key: result[key] for key in ("dense", "rerank") if key in result},
        "aggregates": result["aggregates"],
        "queries": queries,
    }


def compare(baseline, current):
    """Compare two evaluations; return {passed, message, flipped}.

    Fails when recall@10 dropped by more than ALLOWED_DROP, or when the two were
    not scored on the same golden set and corpus. `flipped` lists the queries
    that went from hit to miss or back, with the old and new rank of the first
    relevant chunk (None when none is in the top 10).
    """
    differences = [
        f"{name}: baseline {baseline[key]}, this run {current[key]}"
        for key, name in (("golden_set_version", "golden set version"), ("corpus_manifest_hash", "corpus manifest hash"))
        if baseline[key] != current[key]
    ]
    old_ranks = {query["id"]: query["rank"] for query in baseline["queries"]}
    if not differences and set(old_ranks) != {query["id"] for query in current["queries"]}:
        differences = ["the golden items differ although the golden set version is the same"]
    if differences:
        message = "The baseline cannot be compared with this run, so the gate fails without comparing recall@10.\n"
        message += "\n".join(f"  {difference}" for difference in differences)
        message += "\nIf the change is intended, update the baseline with `exhibit baseline` and commit it."
        return {"passed": False, "message": message, "flipped": []}

    flipped = [
        {"id": query["id"], "category": query["category"], "old_rank": old_ranks[query["id"]], "new_rank": query["rank"]}
        for query in current["queries"]
        if (old_ranks[query["id"]] is None) != (query["rank"] is None)
    ]
    # Whole hits over whole queries as exact fractions, so rounding error can never move the line.
    old, new = (
        Fraction(sum(query["rank"] is not None for query in record["queries"]), len(record["queries"]))
        for record in (baseline, current)
    )
    passed = old - new <= ALLOWED_DROP
    lines = [
        f"gate {'passed' if passed else 'FAILED'}: recall@10 went from {float(old):.4f} to {float(new):.4f} "
        f"over {len(current['queries'])} queries; the gate allows a drop of {float(ALLOWED_DROP)}.",
        f"{len(flipped)} flipped queries (rank of the first relevant chunk in the top 10, baseline -> this run):",
    ]
    for query in flipped:
        old_rank, new_rank = (query[key] or "none" for key in ("old_rank", "new_rank"))
        lines.append(f"  {query['id']}  {query['category']}  rank {old_rank} -> {new_rank}")
    return {"passed": passed, "message": "\n".join(lines), "flipped": flipped}


def run_baseline(args):
    out = args.out or BASELINES[args.gate]
    baseline = evaluate_gate_config(args.config, args.golden_set, args.corpus, args.manifest, args.gate,
                                    args.cache_dir, args.device)
    Path(out).write_text(json.dumps(baseline, indent=1) + "\n")
    aggregates = baseline["aggregates"]
    print(f"wrote the baseline of the {args.gate} gate config to {out}: {aggregates['queries']} queries, "
          + ", ".join(f"{metric} {aggregates[metric]:.4f}" for metric in METRICS))
