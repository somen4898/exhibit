import argparse


def main(argv=None):
    parser = argparse.ArgumentParser(prog="exhibit")
    subcommands = parser.add_subparsers(required=True)
    args = parser.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
