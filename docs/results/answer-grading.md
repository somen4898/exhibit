# Answer grading

**On the Claude models it was designed for, answer grading has never run.** The repo owner decided on 2026-12-20 not to spend the money, so no Claude model generated or judged an answer. On 2026-12-21 and 22 it ran on two free local models through Ollama instead: see [Run on local models](#run-on-local-models), the only answer-grading numbers in this repo. Up to that section, this file describes the Claude path: code tested with a fake client, and a cost estimate made without any call.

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

## Run on local models

Run on 2026-12-21 and 22 on one 18 GB Apple-silicon Mac, with `exhibit answers ... --local`. Nothing was paid. The prompts, request shapes and checks are the ones above. No prompt was changed or tuned. The results files, the validation sample, sheets and labels, and every model response are committed in [`answers-local/`](answers-local/). A re-run of each command below from that cache makes no model call and prints the same bytes.

### Models and settings

- **Generator** `qwen3.5:9b`, **judge** `gemma3:12b`, through Ollama's chat API at `localhost:11434` (`OllamaClient` in `src/exhibit/answers.py`, standard library only). The two models are from different families on purpose.
- Thinking off (`think: false`). The context window (`num_ctx`) is 16,384 tokens: Ollama's default of 4k would silently cut the start of a longer prompt. The largest prompt sent was 3,152 tokens. `max_tokens` becomes `num_predict` (2,048 for the generator, 4,096 for the judge). A judge's JSON schema is sent as Ollama's `format`. Temperature and the other sampling settings are each model's defaults, as on the Claude path. `done_reason` "stop" is read as `end_turn` and "length" as `max_tokens`.
- A local response costs $0 in every usage report. Results and cache entries carry the local model ids.
- A run generates every answer before it judges any. The machine cannot hold both models: when one loads, Ollama unloads the other. Run item by item, a run would swap models about twice per item, about 92 times, at about 4.7 s per load. Batched, each run swapped once, from the generator to the judge (logged every 2 s with `ollama ps`).

### Preflight

`exhibit answers preflight --local --limit 3`, the first 3 held-out items with their gold spans. 27 calls in 2 min 8 s, about 4.8 s a call:

```
q-4340418   own answer               faithfulness=pass answer_relevance=pass both=pass 
q-4340418   empty                    faithfulness=pass answer_relevance=fail both=fail expected fail
q-4340418   I don't know             faithfulness=fail answer_relevance=fail both=fail expected fail
q-4340418   answer to another query  faithfulness=fail answer_relevance=fail both=fail expected fail
q-4340529   own answer               faithfulness=pass answer_relevance=pass both=pass 
q-4340529   empty                    faithfulness=pass answer_relevance=fail both=fail expected fail
q-4340529   I don't know             faithfulness=fail answer_relevance=fail both=fail expected fail
q-4340529   answer to another query  faithfulness=fail answer_relevance=fail both=fail expected fail
q-4340578   own answer               faithfulness=pass answer_relevance=pass both=pass 
q-4340578   empty                    faithfulness=pass answer_relevance=fail both=fail expected fail
q-4340578   I don't know             faithfulness=pass answer_relevance=fail both=fail expected fail
q-4340578   answer to another query  faithfulness=fail answer_relevance=fail both=fail expected fail
qwen3.5:9b: 3 calls; tokens per call (min, median, max): input [207, 239, 298], output [67, 99, 105]; $0.0000
gemma3:12b: 24 calls; tokens per call (min, median, max): input [126, 244, 449], output [12, 24, 160]; $0.0000
preflight passed: every empty, I-don't-know and wrong-query answer failed
```

### The four runs

The 46 held-out items of golden set v3. `config` is the recommended config: dense retrieval with `freelawproject/modernbert-embed-base_finetune_512`, reranker `BAAI/bge-reranker-v2-m3`, chunk size 1000. Its reranker scores were all cached. Percentages are of the answers judged. Errors are not fails.

| Run | Judged | Errors | Faithfulness | Answer relevance | Both |
| --- | ---: | ---: | ---: | ---: | ---: |
| keyword | 45 | 1 | 44 (97.8%) | 43 (95.6%) | 42 (93.3%) |
| config | 45 | 1 | 45 (100.0%) | 45 (100.0%) | 45 (100.0%) |
| gold | 39 | 7 | 37 (94.9%) | 39 (100.0%) | 37 (94.9%) |
| none | 38 | 8 | 5 (13.2%) | 32 (84.2%) | 3 (7.9%) |

No generator response stopped early. **All 17 errors are the judge breaking its own output rules**, not failed calls. In 13 it marked a claim as supported by no passage and still gave the verdict pass. In 4 (all in `none`) it named passage 1 when there were no passages. The parser rejects both, so they are errors, as the checks above require. Their responses are cached, so a re-run gives the same 17 errors. They were not retried with a fresh call, because that would replace a verdict we dislike with one we like. Nearly all of them pass an answer the judge itself found an unsupported claim in, so faithfulness pass rates that leave them out lean high.

The sanity check from the checks above holds. Most gold answers pass (37 of 39 judged). Nearly all no-context answers fail faithfulness (33 of 38). The 5 that pass are refusals ("the passages are absent, I cannot answer"): they make no claim, so the prompt's own rule passes them.

### Validation of the judge

`sample` drew 40 judged answers (keyword 7, config 5, gold 6, none 22). The judge had passed 20 and failed 20 on faithfulness, and passed 32 and failed 8 on answer relevance. The answers were split over 4 sheets that show no verdict and no run name. A `claude-opus-5-5` subagent of the author's Claude Code session labelled them in a separate pass. It read only a copy of the four sheets, never `sample.json` or the verdicts. **These are a stronger model's labels, not a person's.** This is agreement with a model.

| Criterion | True-positive rate | True-negative rate | Flip rate on a second call |
| --- | ---: | ---: | ---: |
| faithfulness | 76.5% (13 of 17 labelled pass) | 69.6% (16 of 23 labelled fail) | 5.0% (2 of 40) |
| answer relevance | 100.0% (30 of 30 labelled pass) | 80.0% (8 of 10 labelled fail) | 2.5% (1 of 40) |

Split by whether the answer was given passages (computed from `validation/sample.json` and `validation/labels-*.jsonl`):

- **With passages** (keyword, config, gold: 18 answers): the labeller failed 7 on faithfulness, and **the judge passed all 7**. It passed all 11 the labeller passed. On these runs the judge failed nothing the labeller failed. All seven are subtler than a claim with no source: a passage's qualified point stated as a general rule, a quote credited to the wrong case, a dissent's word given to the majority.
- **No passages** (none: 22 answers): the judge failed all 16 that the labeller failed. Of the 6 the labeller passed, it failed 4: refusals, which the prompt says are not claims.
- On answer relevance, the 2 answers the judge passed and the labeller failed are both from the keyword run.

### What the comparison shows, and what it cannot

- **What faithfulness measures here:** whether each claim is supported by the passages the generator was handed. It does not measure whether the answer is correct, or whether it was drawn from the passage that actually answers the query. An answer built from the wrong passages, but true to them, passes. That is why the keyword run (44 of 45) scores about as high as the gold run (37 of 39), even though keyword search finds a relevant chunk for far fewer queries.
- **The judge separates "given passages" from "given none" and little else.** The gold and none runs differ by far more than noise, on faithfulness and on both criteria together, and the judge's verdicts on no-context answers agree with the labels. But on answers that had passages, the judge failed none of the 7 the labeller failed. So the high faithfulness of keyword, config and gold is mostly the judge's leniency. These runs cannot rank one retrieval method above another.
- **Keyword against config:** 42 and 45 of 45 pass both criteria. That is a difference of 3 answers, within the noise of 46 items (about ±15 points), with both runs near the ceiling and a judge that cannot see the errors that would separate them. **These runs do not show whether better retrieval gives better answers.** Answering that would need a criterion that checks the answer against the gold span (correctness), or a judge that catches the subtle misreadings the labeller found.
- 46 items is about ±15 points on any one rate. The validation rates rest on 17 to 30 cases each.
- These are 9B and 12B local models. The pass rates describe `qwen3.5:9b` answering and `gemma3:12b` judging, not the Claude models the layer was designed for, which remain unrun.

### Wall time and memory

One run at a time, nothing else heavy running. The models needed about 16 GB together on an 18 GB machine. Ollama never kept both loaded: loading one unloaded the other.

| Step | Calls made | Wall time | Swaps |
| --- | ---: | ---: | ---: |
| preflight | 27 | 2 min 8 s | |
| gold | 122 (16 reused from preflight) | 15 min | 1 |
| none | 130 | 21 min | 1 |
| keyword | 137 | 62 min | 1 |
| config | 56 + 80 | 26 min for the second part | 1, in the first part |
| validate | 80 | 17 min | 0 |

The config run was stopped once by the owner, partway through judging, and resumed from the cache. The first part's wall time is not given: the machine slept during it. Keyword and config prompts hold ten 1,000-character passages, about 2,500 tokens, so their judge calls are slower than gold's.

### The exact commands

```
uv sync --locked --extra dense
D=/path/to/data; O=docs/results/answers-local
COMMON=(--corpus $D/opinions --manifest golden/corpus_manifest.json --split held-out)
CONFIG=(--retrieval dense --embedding-model freelawproject/modernbert-embed-base_finetune_512 --reranker BAAI/bge-reranker-v2-m3 --chunk-size 1000 --cache-dir $D/index)
export HF_HOME=$D/hf HF_HUB_OFFLINE=1

uv run exhibit answers preflight --local $COMMON --limit 3 --answers-cache $O/responses.jsonl
uv run exhibit answers run --local --run gold    $COMMON --answers-cache $O/responses.jsonl --out $O/gold.json
uv run exhibit answers run --local --run none    $COMMON --answers-cache $O/responses.jsonl --out $O/none.json
uv run exhibit answers run --local --run keyword $COMMON --answers-cache $O/responses.jsonl --out $O/keyword.json
uv run --extra dense exhibit answers run --local --run config $COMMON $CONFIG --answers-cache $O/responses.jsonl --out $O/config.json
uv run exhibit answers sample --results $O/keyword.json $O/config.json $O/gold.json $O/none.json --out-dir $O/validation
# a claude-opus-5-5 subagent read a copy of sheet-1.md to sheet-4.md only and wrote labels-1.jsonl to labels-4.jsonl
uv run exhibit answers validate --local --sample $O/validation/sample.json --labels $O/validation/labels-*.jsonl --reviewer claude-opus-5-5 --answers-cache $O/responses.jsonl --out $O/validation/validation.json
```

(zsh arrays as written; in bash use `$COMMON` strings.) The `run` steps exit with status 1 because some items have errors; that is expected here. Each run's results file is written before that exit.
