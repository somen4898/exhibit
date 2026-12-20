import argparse
from pathlib import Path

from exhibit import answers
from exhibit.dense import MODELS, load_embedder
from exhibit.errors import add_commands as add_error_commands
from exhibit.evaluate import K, METRICS, RETRIEVAL_METHODS, Config, evaluate, load_corpus, load_golden_set
from exhibit.fetch import run_fetch
from exhibit.gate import run_baseline
from exhibit.golden import (
    run_corpus_manifest, run_golden_set, run_overlap, run_record_review, run_record_second_review, run_review_sheet,
    run_second_review_sheet, run_spot_check,
)
from exhibit.holes import add_commands as add_hole_commands
from exhibit.mining import run_mine
from exhibit.report import run_report
from exhibit.rerank import RERANKERS, load_reranker


def run_evaluate(args):
    config = Config(chunk_size=args.chunk_size, retrieval=args.retrieval, embedding_model=args.embedding_model,
                    reranker=args.reranker)
    golden_set = load_golden_set(args.golden_set)
    if args.split:
        golden_set = [item for item in golden_set if item.get("split") == args.split]
    embedder = load_embedder(args.embedding_model, args.device) if args.embedding_model else None
    reranker = load_reranker(args.reranker, args.device) if args.reranker else None
    result = evaluate(config, golden_set, load_corpus(args.corpus, args.manifest), embedder, args.cache_dir, reranker)
    print("config:", " ".join(f"{key}={value}" for key, value in result["config"].items()))
    if "dense" in result:
        dense = result["dense"]
        print(f"embeddings: key={dense['cache_key']} device={dense['device']} chunks={dense['chunks']};",
              f"{dense['over_limit']} chunks are over the model's input limit of {dense['max_tokens']} tokens"
              + (" and were truncated to it" if dense["over_limit"] else ""))
    if "rerank" in result:
        rerank = result["rerank"]
        print(f"reranker: key={rerank['cache_key']} device={rerank['device']} pairs={rerank['pairs']};",
              f"{rerank['over_limit']} pairs are over the model's input limit of {rerank['max_tokens']} tokens"
              + (" and were truncated to it" if rerank["over_limit"] else ""))
        print(f"reranker: changed the top {K} of {rerank['reordered']} of {len(result['queries'])} queries;",
              f"{rerank['hits_gained']} became hits and {rerank['hits_lost']} stopped being hits")
    rows = [("query", "category", *METRICS)]
    for query in result["queries"]:
        rows.append((query["id"], query["category"], *(f"{query[m]:.4f}" for m in METRICS)))
    aggregates = result["aggregates"]
    rows.append(("all", f"{aggregates['queries']} queries", *(f"{aggregates[m]:.4f}" for m in METRICS)))
    widths = [max(len(row[column]) for row in rows) for column in range(len(rows[0]))]
    for row in rows:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


def main(argv=None):
    parser = argparse.ArgumentParser(prog="exhibit")
    subcommands = parser.add_subparsers(dest="command", required=True)

    evaluate_command = subcommands.add_parser("evaluate", help="score a config against a golden set")
    evaluate_command.add_argument("--corpus", required=True, help="directory of <opinion id>.txt files")
    evaluate_command.add_argument("--golden-set", required=True, help="golden items, one JSON object per line")
    evaluate_command.add_argument("--manifest", help="corpus manifest: load only the opinions it lists")
    evaluate_command.add_argument("--chunk-size", type=int, default=1000, help="characters per chunk")
    evaluate_command.add_argument("--retrieval", choices=RETRIEVAL_METHODS, default="keyword")
    evaluate_command.add_argument("--embedding-model", choices=MODELS, help="the model of --retrieval dense or hybrid")
    evaluate_command.add_argument("--reranker", choices=RERANKERS, help="re-sort the top 50 results with this model")
    evaluate_command.add_argument("--device", help="where the model runs, e.g. cpu or mps (default: mps if present)")
    evaluate_command.add_argument("--cache-dir", default="data/index", help="where chunk embeddings and reranker scores are kept")
    evaluate_command.add_argument("--split", choices=("tuning", "held-out"), help="score only this split")
    evaluate_command.set_defaults(run=run_evaluate)

    baseline_command = subcommands.add_parser("baseline", help="evaluate the gate config and write the baseline")
    baseline_command.add_argument("--corpus", required=True, help="directory of <opinion id>.txt files")
    baseline_command.add_argument("--manifest", default="golden/corpus_manifest.json")
    baseline_command.add_argument("--golden-set", default="golden/golden_set.jsonl")
    baseline_command.add_argument("--config", default="golden/gate_config.json", help="the gate config record")
    baseline_command.add_argument("--gate", choices=("ci", "recommended"), default="ci",
                                  help="which config of the record: the one CI checks, or the recommended config")
    baseline_command.add_argument("--cache-dir", default="data/index", help="where chunk embeddings and reranker scores are kept")
    baseline_command.add_argument("--device", help="where the models of the recommended config run, e.g. cpu or mps")
    baseline_command.add_argument("--out", help="default golden/baseline.json, or golden/baseline-recommended.json")
    baseline_command.set_defaults(run=run_baseline)

    report_command = subcommands.add_parser(
        "report", help="score the ladder of configs on one split and write the comparison report")
    report_command.add_argument("--corpus", required=True, help="directory of <opinion id>.txt files")
    report_command.add_argument("--manifest", default="golden/corpus_manifest.json")
    report_command.add_argument("--golden-set", default="golden/golden_set.jsonl")
    report_command.add_argument("--cache-dir", default="data/index", help="where chunk embeddings are kept")
    report_command.add_argument("--split", choices=("tuning", "held-out"), default="tuning",
                                help="held-out is for the final table, scored once")
    report_command.add_argument("--out", help="default docs/results/<split>-ladder.md")
    report_command.set_defaults(run=run_report)

    fetch_command = subcommands.add_parser("fetch", help="download opinions and verify them against a manifest")
    fetch_command.add_argument("--data-dir", type=Path, default=Path("data"), help="where downloads are kept")
    fetch_command.add_argument("--manifest", type=Path, help="opinions to fetch (default: DATA_DIR/manifest.json)")
    fetch_command.add_argument("--volumes", type=int, nargs=2, metavar=("FIRST", "LAST"),
                               help="also fetch what mining these F.3d volumes needs, and add it to the manifest")
    fetch_command.set_defaults(run=run_fetch)

    mine_command = subcommands.add_parser("mine", help="mine candidates from citing opinions already fetched")
    mine_command.add_argument("--data-dir", type=Path, default=Path("data"), help="where downloads are kept")
    mine_command.add_argument("--volumes", type=int, nargs=2, metavar=("FIRST", "LAST"), default=(800, 803),
                              help="F.3d volumes the citing opinions come from")
    mine_command.add_argument("--out", type=Path, default=Path("golden/candidates.jsonl"))
    mine_command.set_defaults(run=run_mine)

    sheet_command = subcommands.add_parser("review-sheet", help="print candidates for the drafter or the reviewer")
    sheet_command.add_argument("--candidates", default="golden/candidates.jsonl")
    sheet_command.add_argument("--corpus", required=True, help="directory of <opinion id>.txt files")
    sheet_command.add_argument("--drafts", help="drafted queries to show, as JSONL of {id, query}")
    sheet_command.add_argument("--batch", type=int, nargs=2, metavar=("I", "N"), default=(1, 1),
                               help="print only batch I of N")
    sheet_command.set_defaults(run=run_review_sheet)

    record_command = subcommands.add_parser("record-review", help="read the reviewer's decisions into the review record")
    record_command.add_argument("--candidates", default="golden/candidates.jsonl")
    record_command.add_argument("--drafts", required=True, help="JSONL of {id, query}")
    record_command.add_argument("--decisions", required=True, nargs="+",
                                help="JSONL of {id, decision, query if reworded, reason if rejected}")
    record_command.add_argument("--drafter", required=True, help="id of the model that drafted the queries")
    record_command.add_argument("--reviewer", required=True, help="id of the model that reviewed them")
    record_command.add_argument("--out", default="golden/review.jsonl")
    record_command.set_defaults(run=run_record_review)

    second_sheet_command = subcommands.add_parser(
        "second-review-sheet", help="print one sheet for the second reviewer: queries and gold spans only")
    second_sheet_command.add_argument("--candidates", default="golden/candidates.jsonl")
    second_sheet_command.add_argument("--review", default="golden/review.jsonl")
    second_sheet_command.add_argument("--categories", default="golden/categories.json")
    second_sheet_command.add_argument("--corpus", required=True, help="directory of <opinion id>.txt files")
    second_sheet_command.add_argument("--sheet", type=int, required=True, help="which sheet to print, from 1")
    second_sheet_command.add_argument("--third", action="store_true",
                                      help="the third review: the items the second rejected as fragments")
    second_sheet_command.add_argument("--second-review", default="golden/review2.jsonl")
    second_sheet_command.set_defaults(run=run_second_review_sheet)

    second_record_command = subcommands.add_parser(
        "record-second-review", help="read the second reviewer's answers into the second review record")
    second_record_command.add_argument("--review", default="golden/review.jsonl")
    second_record_command.add_argument("--categories", default="golden/categories.json")
    second_record_command.add_argument("--answers", required=True, nargs="+", help="JSONL of the reviewer's answers")
    second_record_command.add_argument("--reviewer", required=True, help="id of the model that did the second review")
    second_record_command.add_argument("--third", action="store_true", help="record the third review")
    second_record_command.add_argument("--second-review", default="golden/review2.jsonl")
    second_record_command.add_argument("--out", help="default golden/review2.jsonl, or golden/review3.jsonl with --third")
    second_record_command.set_defaults(run=run_record_second_review)

    golden_command = subcommands.add_parser("golden-set", help="write the golden set from the review record")
    golden_command.add_argument("--candidates", default="golden/candidates.jsonl")
    golden_command.add_argument("--review", default="golden/review.jsonl")
    golden_command.add_argument("--categories", default="golden/categories.json")
    golden_command.add_argument("--second-review", default="golden/review2.jsonl")
    golden_command.add_argument("--third-review", default="golden/review3.jsonl")
    golden_command.add_argument("--manifest", default="golden/corpus_manifest.json",
                                help="corpus manifest: top up only with items whose cited opinion it lists")
    golden_command.add_argument("--hole-review", default="golden/hole_review.jsonl")
    golden_command.add_argument("--hole-confirmation", default="golden/hole_confirmation.jsonl")
    golden_command.add_argument("--out", default="golden/golden_set.jsonl")
    golden_command.set_defaults(run=run_golden_set)

    overlap_command = subcommands.add_parser("overlap", help="report the wording each query shares with its gold span")
    overlap_command.add_argument("--corpus", required=True, help="directory of <opinion id>.txt files")
    overlap_command.add_argument("--manifest", help="corpus manifest: load only the opinions it lists")
    overlap_command.add_argument("--golden-set", default="golden/golden_set.jsonl")
    overlap_command.set_defaults(run=run_overlap)

    manifest_command = subcommands.add_parser("corpus-manifest", help="fix the corpus: write its manifest")
    manifest_command.add_argument("--data-dir", type=Path, default=Path("data"), help="where downloads are kept")
    manifest_command.add_argument("--candidates", default="golden/candidates.jsonl")
    manifest_command.add_argument("--review", default="golden/review.jsonl")
    manifest_command.add_argument("--categories", default="golden/categories.json")
    manifest_command.add_argument("--out", type=Path, default=Path("golden/corpus_manifest.json"))
    manifest_command.set_defaults(run=run_corpus_manifest)

    spot_command = subcommands.add_parser("spot-check", help="print random golden items for an optional check")
    spot_command.add_argument("--candidates", default="golden/candidates.jsonl")
    spot_command.add_argument("--corpus", required=True, help="directory of <opinion id>.txt files")
    spot_command.add_argument("--golden-set", default="golden/golden_set.jsonl")
    spot_command.set_defaults(run=run_spot_check)

    add_hole_commands(subcommands)
    add_error_commands(subcommands)
    answers.add_arguments(subcommands, MODELS, RERANKERS, RETRIEVAL_METHODS)

    args = parser.parse_args(argv)
    if "retrieval" in args and (args.retrieval in ("dense", "hybrid")) != bool(args.embedding_model):
        parser.error("--retrieval dense or hybrid and --embedding-model go together")
    args.run(args)


if __name__ == "__main__":
    main()
