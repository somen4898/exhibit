"""The numbers in README.md are copied from committed files that commands write. This keeps them from drifting.

A block of the README between `<!-- numbers: FILE, FILE -->` and `<!-- /numbers -->` may only hold numbers that
its files hold, and a table row in it must agree, cell by cell, with a row of the same name in one of them.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text()
BLOCK = re.compile(r"<!-- numbers: (.+?) -->\n(.*?)<!-- /numbers -->", re.S)
NUMBER = re.compile(r"(?<![\w.])[+-]?\d+(?:,\d{3})*(?:\.\d+)?|\d+(?:,\d{3})*(?:\.\d+)?")  # a sign is part of the number
INTERVAL = re.compile(r"\[[+-]?\d\.\d+, [+-]?\d\.\d+\]")
FIX = ("Correct README.md from that file. If the file is the one that is stale, run the command named at its top, "
       "or `exhibit baseline` for a baseline.")


def numbers(text):
    return {number.replace(",", "") for number in NUMBER.findall(text)}


def cells(row):
    return [cell.strip().strip("*") for cell in row.strip().strip("|").split("|")]


def in_order(row, source):
    """Whether the cells of `row` are cells of `source` in the same order, so two columns cannot be swapped."""
    rest = iter(source)
    return all(cell in rest for cell in row)


def as_printed(value):
    """The numbers of a baseline file, written the way the reports and the gate print them."""
    if isinstance(value, dict):
        return " ".join(as_printed(v) for key, v in value.items() if not isinstance(v, list))  # not the per-query rows
    return f"{value:.4f}" if isinstance(value, float) else str(value)


def read(path):
    text = (ROOT / path).read_text()
    return as_printed(json.loads(text)) if path.endswith(".json") else text


def blocks():
    # Link targets are dropped: a pull request or run number in a URL is not a result.
    found = [(paths.split(", "), re.sub(r"\]\([^)]*\)", "]", body)) for paths, body in BLOCK.findall(README)]
    assert found, "README.md has no <!-- numbers: FILE --> block"
    return found


def test_every_number_in_a_marked_block_is_in_the_file_it_comes_from():
    for paths, body in blocks():
        held = numbers(" ".join(read(path) for path in paths))
        missing = sorted(numbers(body) - held)
        assert not missing, f"README.md has {missing} in a block that takes its numbers from {paths}. {FIX}"


def test_every_interval_in_a_marked_block_is_one_interval_of_its_files():
    for paths, body in blocks():
        text = " ".join(read(path) for path in paths)
        missing = [interval for interval in INTERVAL.findall(body) if interval not in text]
        assert not missing, f"README.md has the intervals {missing}, and none of {paths} holds them whole. {FIX}"


def test_every_table_row_in_a_marked_block_agrees_with_the_row_of_that_name():
    for paths, body in blocks():
        source_rows = [cells(line) for path in paths for line in read(path).splitlines() if line.startswith("|")]
        for line in body.splitlines():
            if not line.startswith("|") or set(line) <= set("|- "):
                continue
            row = cells(line)
            same_name = [source for source in source_rows if source[0] == row[0]]
            assert any(in_order(row, source) for source in same_name), (
                f"README.md has the table row {row}, and no row named {row[0]!r} in {paths} holds its cells in that "
                f"order. {FIX}")


def test_no_score_is_written_outside_a_marked_block():
    outside = BLOCK.sub("", README)
    scores = re.findall(r"\d\.\d{4}", outside)
    assert not scores, f"README.md has the scores {scores} outside a <!-- numbers: FILE --> block. Move them into one."
