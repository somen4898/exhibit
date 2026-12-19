import argparse
from pathlib import Path

from exhibit.evaluate import METRICS, RETRIEVAL_METHODS, Config, evaluate, load_corpus, load_golden_set
from exhibit.fetch import run_fetch
from exhibit.mining import run_mine


def run_evaluate(args):
    config = Config(chunk_size=args.chunk_size, retrieval=args.retrieval)
    result = evaluate(config, load_golden_set(args.golden_set), load_corpus(args.corpus))
    print("config:", " ".join(f"{key}={value}" for key, value in result["config"].items()))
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
    evaluate_command.add_argument("--chunk-size", type=int, default=1000, help="characters per chunk")
    evaluate_command.add_argument("--retrieval", choices=RETRIEVAL_METHODS, default="keyword")
    evaluate_command.set_defaults(run=run_evaluate)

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

    args = parser.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
