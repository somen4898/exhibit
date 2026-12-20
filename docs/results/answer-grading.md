# Answer grading: built and tested offline, never run

**No answer-quality number exists.** The answer-grading layer has never been run against the API: the repo owner decided on 2026-12-20 not to spend the money. No answer was generated, no answer was judged, and the judge is unvalidated: its agreement with a reviewer and its flip rate were never measured. Everything below describes code that is tested with a fake client, and a cost estimate made without any call.

## What was built

`src/exhibit/answers.py` and the `exhibit answers` subcommand (tests in `tests/test_answers.py`):

- **Four runs.** A generator (`claude-haiku-5-5`) writes an answer to each query from the passages of one run: `keyword` (the keyword baseline's top 10 chunks), `config` (a named config's top 10 chunks), `gold` (each gold span with 200 characters either side) and `none` (no passages).
- **Two judges.** A judge (`claude-sonnet-5-5`) marks each answer pass or fail on faithfulness (every claim is supported by a passage it names) and on answer relevance (the answer addresses the query). A response that fails to arrive or cannot be read is an error, never a fail.
- **Response cache.** Every response is kept in one JSON-lines file keyed on the whole request, so a re-run makes no call and prints the same output.
- **Judge validation tooling.** `sample` picks about 40 judged answers balanced between pass and fail and writes sheets without verdicts; a stronger reviewer model labels them in a separate pass; `validate` reports the judge's true positive rate, true negative rate and flip rate (a second, uncached judge call on the same answers).
- **Dry run.** `estimate` runs the real pipeline with a client that makes no call and counts what would be sent.

The `anthropic` SDK is an optional extra (`uv sync --extra answers`), imported only when a paid step starts. The default install and CI do not have it.

## Estimate for the held-out split

46 golden items (golden set v3), chunk size 1000, with the keyword baseline standing in for the config run. Printed by `exhibit answers estimate --split held-out` on 2026-12-20; no retrieval was scored.

| Run | Model | Calls | Input tokens | Output tokens | Dollars |
| --- | --- | ---: | ---: | ---: | ---: |
| keyword | claude-haiku-5-5 | 46 | 160,823 | 27,600 | 0.03 |
| keyword | claude-sonnet-5-5 | 92 | 205,387 | 69,000 | 1.10 |
| config | claude-haiku-5-5 | 46 | 160,823 | 27,600 | 0.03 |
| config | claude-sonnet-5-5 | 92 | 205,387 | 69,000 | 1.10 |
| gold | claude-haiku-5-5 | 46 | 15,302 | 27,600 | 0.02 |
| gold | claude-sonnet-5-5 | 92 | 59,863 | 69,000 | 0.81 |
| none | claude-haiku-5-5 | 46 | 6,605 | 27,600 | 0.01 |
| none | claude-sonnet-5-5 | 92 | 51,455 | 69,000 | 0.79 |
| validation: second judge pass on 40 answers | claude-sonnet-5-5 | 80 | 90,332 | 60,000 | 0.78 |

**Estimate: $4.67. With a margin of x1.5: $7.01.** If every response ran to its max tokens: $19.80.

How it was computed:

- **Calls** are counted by running the pipeline: one generator call and two judge calls per golden item per run, and two more judge calls for each of the 40 validation answers.
- **Input tokens** are the characters of everything sent, divided by 3 and rounded up. That is deliberately high; there is no offline tokenizer for these models.
- **Output tokens are assumed, not measured**: 600 for a generator response, 1,000 for a faithfulness verdict and 500 for an answer-relevance verdict, thinking included. Judge output is most of the total, so the real cost depends on this guess. The `preflight` step would measure it.
- **Prices** per million tokens, input and output: `claude-haiku-5-5` $0.10 and $0.50, `claude-sonnet-5-5` $2.00 and $10.00 (platform.claude.com/docs/en/about-claude/pricing, read 2026-12-20).
- With dense retrieval standing in for the config run the estimate differed by 4 cents (on golden set v2, whose held-out split is the same 46 items).

## The commands that would run it

Each `preflight`, `run` and `validate` command makes paid API calls and needs an API key the SDK can find. `DATA` is the data directory. The config flags are the recommended config.

```
uv sync --locked --extra dense --extra answers
COMMON="--corpus DATA/opinions --manifest golden/corpus_manifest.json --split held-out"
CONFIG="--retrieval dense --embedding-model freelawproject/modernbert-embed-base_finetune_512 --reranker BAAI/bge-reranker-v2-m3 --chunk-size 1000 --cache-dir DATA/index"

uv run exhibit answers estimate $COMMON $CONFIG                                   # no call
uv run exhibit answers preflight $COMMON --limit 3 --answers-cache DATA/answers/responses.jsonl
uv run exhibit answers run --run gold    $COMMON --answers-cache DATA/answers/responses.jsonl --out DATA/answers/gold.json
uv run exhibit answers run --run none    $COMMON --answers-cache DATA/answers/responses.jsonl --out DATA/answers/none.json
uv run exhibit answers run --run keyword $COMMON --answers-cache DATA/answers/responses.jsonl --out DATA/answers/keyword.json
uv run exhibit answers run --run config  $COMMON $CONFIG --answers-cache DATA/answers/responses.jsonl --out DATA/answers/config.json
uv run exhibit answers sample --results DATA/answers/keyword.json DATA/answers/config.json DATA/answers/gold.json DATA/answers/none.json --out-dir DATA/answers/validation
# a reviewer model reads each sheet-N.md, without sample.json, and writes labels-N.jsonl: {"n": 1, "faithfulness": "pass", "answer_relevance": "fail"}
uv run exhibit answers validate --sample DATA/answers/validation/sample.json --labels DATA/answers/validation/labels-*.jsonl --reviewer MODEL --answers-cache DATA/answers/responses.jsonl --out DATA/answers/validation.json
```

In zsh, write `${=COMMON}` and `${=CONFIG}`. The `estimate` and `run --run config` lines retrieve on the held-out split with the reranker, which scores pairs on first use (about 5 s a query).

## Checks before a first paid call

1. The owner has agreed to the amount, and an API key is set.
2. `estimate` has been run again on the current golden set and the config that will be used.
3. `preflight` passes: an empty answer, "I don't know." and the answer to a different query each fail at least one of the two criteria, on 3 golden items (27 calls, a few cents). It prints the measured tokens per call; redo the estimate from them.
4. The `gold` and `none` runs go first. Most gold answers should pass; nearly all answers written without passages should fail faithfulness. If not, stop: the judge or the prompts are wrong.
5. Errors are counted beside the pass rates and are not fails. A run with errors is re-run (cached responses cost nothing) before its numbers are read.
6. The judge is validated before any pass rate is quoted: true positive rate, true negative rate and flip rate from `validate`, with labels from a different, stronger model. Those labels are a model's, not a person's.
7. Any difference between runs is read against the noise of 46 items, about ±15 points.
