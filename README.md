# Exhibit

A retrieval evaluation harness for a legal research assistant: a golden set, retrieval metrics, and a gate that fails a pull request when recall@10 regresses.

## Setup

Needs [uv](https://docs.astral.sh/uv/), which installs Python 3.13 itself.

```
uv sync
uv run pytest
```
