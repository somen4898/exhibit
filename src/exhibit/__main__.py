import argparse

from exhibit.evaluate import METRICS, RETRIEVAL_METHODS, Config, evaluate, load_corpus, load_golden_set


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

    args = parser.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
