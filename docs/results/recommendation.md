# The recommended config

Written by hand for ticket 09. Every number in the sections up to "The held-out split" is from the tuning split unless it says otherwise, in
[`tuning-ladder.md`](tuning-ladder.md): 66 queries of golden set v3, where one query is 1.5 points of recall@10.
The golden set is model-reviewed. "Within noise" is the fixed wording for a difference whose paired bootstrap 95%
interval includes zero; no direction is claimed for such a difference anywhere below.

## The recommendation

**Dense retrieval with `freelawproject/modernbert-embed-base_finetune_512`, the top 50 re-sorted by the reranker
`BAAI/bge-reranker-v2-m3`, at chunk size 1000** (the ladder step "dense, FLP + reranker").

On the tuning split it has recall@10 0.8333, MRR@10 0.5282 and nDCG@10 0.6024, returns 9,989 characters in the top
10, and has recall within 10,000 characters of 0.8333. Scored on mined gold spans alone, which is how the held-out
split is scored, its tuning recall@10 is 0.6364.

## The rule, and how it was reworded

The config was chosen by a rule fixed before the held-out split was scored. The rule has two wordings, and the
history is part of the result.

**First wording** (the orchestrator, 2026-12-20): take the highest tuning recall within 10,000 characters; configs
whose difference from it is within noise are tied; among tied configs prefer fewer parts, then less retrieved text.

**What that wording picks.** The highest recall within 10,000 characters is "dense, FLP + reranker" at chunk size
1000 (0.8333). In that view three configs are within noise of it: hybrid + reranker (the leader is +0.0152 against
it, [-0.0303, +0.0606]), chunk size 2000 (-0.0152, [-0.0909, +0.0606]) and chunk size 500 (-0.0909,
[-0.1970, +0.0000], an interval that only touches zero). Fewer parts drops hybrid. Less retrieved text then picks
**chunk size 500** (4,998 characters in the top 10, against 9,989 and 19,914). The orchestrator had announced chunk
size 1000 as the result of this rule; applied literally it gives 500. The worker of ticket 09 noticed the mismatch
and stopped before scoring anything on the held-out split.

**Second wording** (the orchestrator, 2026-12-20, still before any held-out score existed): take the config with the
highest tuning recall within 10,000 characters. A config is tied with it only if its difference is within noise in
both views, the top 10 and the 10,000-character budget. Among tied configs prefer fewer parts, then less retrieved
text in the top 10.

**What the second wording picks.** Chunk size 500 is not tied: in the top 10 view it is behind with an interval that
excludes zero (-0.1515, [-0.2576, -0.0606]). Hybrid + reranker and chunk size 2000 are within noise in both views,
so they are tied. Fewer parts drops hybrid (it adds keyword search). Less retrieved text in the top 10 drops 2000.
The result is dense, FLP + reranker at chunk size 1000.

The rule was changed after its first result was seen on the tuning split, which is what a tuning split is for, and
before the held-out split was scored. It was not changed after.

## The tradeoff: recall, retrieved context, latency

| Config | recall@10 | Recall within 10,000 characters | Characters in the top 10 | Search, median per query | Reranker, per query |
| --- | --- | --- | --- | --- | --- |
| keyword, 1000 | 0.5455 | 0.5455 | 9,978 | 18.0 ms | |
| dense, FLP, 1000 | 0.7121 | 0.7121 | 9,976 | 14.4 ms | |
| hybrid, FLP + reranker, 1000 | 0.8182 | 0.8182 | 9,992 | 34.7 ms | 5.0 s |
| **dense, FLP + reranker, 1000** | **0.8333** | **0.8333** | **9,989** | **14.3 ms** | **5.0 s** |
| dense, FLP + reranker, 500 | 0.6818 | 0.7424 | 4,998 | 21.1 ms | 1.8 s |
| dense, FLP + reranker, 2000 | 0.8636 | 0.8182 | 19,914 | 11.5 ms | 4.9 s |

Times are from one Apple Silicon laptop (models on MPS), shared with other work while they were measured. The
search time includes embedding the query; the reranker time is the first-run scoring of a query's 50 pairs.

**What the reranker costs and gains.** It turns a 14 ms search into one that takes about 5 seconds on this laptop:
333 s to score the 66 tuning queries. On a GitHub hosted runner's 4 CPU cores it scored 100 pairs in 76.5 s, about
38 s for one query's 50 pairs. For that it gains 10 queries and loses 2 against dense alone: +0.1212 recall@10, with
an interval of [+0.0303, +0.2273], which excludes zero but is wide. It also moves the first relevant chunk up (MRR@10
0.3517 to 0.5282). The reranker is where almost all of the latency is, and it is the part to drop first when an
answer is needed in well under a second.

**Why not hybrid.** Hybrid alone is behind dense alone (-0.1364, [-0.2576, -0.0152], excludes zero): keyword search
is weak on these paraphrased queries, and fusing its results in displaces relevant dense results. With the reranker
on top, hybrid and dense are within noise of each other in both views, so the keyword index, the fusion step and the
longer search buy nothing that this golden set can show.

**Why not chunk size 2000.** It is within noise of chunk size 1000 in both views (+0.0303 in the top 10, -0.0152
within the budget), so it is tied. Its top 10 holds 19,914 characters, twice the text for the reader or the answering
model to get through, and neither view shows that the extra text finds more: no direction can be claimed in the top
10 or within the same 10,000 characters. Also 78.6% of its reranker pairs (2,595 of 3,300) are over the reranker's 512-token limit
and are truncated, so the reranker ranks most chunks without seeing their ends.

**Why not chunk size 500.** In the top 10 view it is behind chunk size 1000 with an interval that excludes zero
(-0.1515: 1 query gained, 11 lost). Its top 10 holds half the text, so that view is harsh on it, but given the same
10,000 characters it is still not ahead (-0.0909, [-0.1970, +0.0000], within noise by the fixed wording, with an
interval that only touches zero). It also doubles the chunks to embed (112,873 against 56,603; 2,177 s against
1,418 s on MPS). Its one advantage is reranker time, 1.8 s per query.

**If you cannot afford the reranker.** Use dense retrieval with the FLP model alone at chunk size 1000: recall@10
0.7121 at 14.4 ms per query, after embedding the corpus once (1,418 s on MPS here; projected 267 minutes on a hosted
runner's CPU). Against keyword search that is +0.1667, [+0.0455, +0.2879], which excludes zero. The smaller
`BAAI/bge-small-en-v1.5` (0.6667, embedded in 297 s) is within noise of keyword search on this split, so nothing
here shows it is worth its index. Do not add keyword search to dense by fusion: that is the hybrid step above.

**What this does not show.** 66 queries make every interval wide. Tuning gold spans include those added by hole
filling from these same configs' results, which favours the configs that were pooled. All review was by models.

## The held-out split

Scored once, by this command, after this document and the command were committed:

```
HF_HOME=DATA/hf HF_HUB_OFFLINE=1 uv run exhibit report --split held-out --corpus DATA/opinions --cache-dir DATA/index
```

It writes [`held-out-ladder.md`](held-out-ladder.md): all 8 ladder steps on the 46 held-out queries. The held-out
split has mined gold spans only, so its numbers are read against the tuning ladder's "mined gold spans only" column
and not against the numbers above. Whatever it shows, the recommendation above stands.

### What it showed

Added after the run (commit `801da04`; the text above this heading was committed first, in `7926a17`). The run
completed the first time; a second run from the caches wrote the same file above its Timing table. With 46 queries,
one query is 2.2 points.

| Config | Held-out recall@10 | 95% interval | Held-out recall within 10,000 characters | Tuning recall@10, mined gold spans only |
| --- | --- | --- | --- | --- |
| keyword | 0.1957 | [0.0870, 0.3261] | 0.1957 | 0.3182 |
| dense, bge-small | 0.3696 | [0.2391, 0.5000] | 0.3696 | 0.4545 |
| dense, FLP modernbert | 0.4783 | [0.3261, 0.6304] | 0.4783 | 0.5303 |
| hybrid, FLP | 0.3696 | [0.2391, 0.5217] | 0.3696 | 0.3939 |
| hybrid, FLP + reranker | 0.5652 | [0.4130, 0.6957] | 0.5652 | 0.6212 |
| **dense, FLP + reranker** | **0.6522** | **[0.5000, 0.7826]** | **0.6522** | **0.6364** |
| dense, FLP + reranker, 500 | 0.4130 | [0.2826, 0.5652] | 0.5000 | 0.4848 |
| dense, FLP + reranker, 2000 | 0.7391 | [0.6087, 0.8696] | 0.6739 | 0.7273 |

**Does the held-out split confirm the tuning ordering?** Mostly, and nowhere does it point the other way.

- The configs fall in the same order by recall@10 on both splits.
- No step has intervals that exclude zero in opposite directions on the two splits.
- 5 of 8 steps read the same in the top 10 view and 4 of 8 within the budget. Where the reading differs, one split
  is within noise and the other is not:
  - Hybrid against dense alone: behind on tuning; on held-out -0.1087 with [-0.2174, +0.0000], within noise.
  - The reranker on dense: on tuning scored on mined gold spans alone +0.1061 with [+0.0000, +0.2121], within noise
    (it excludes zero on the full tuning gold spans); on held-out +0.1739 with [+0.0435, +0.3261], excludes zero.
  - Dense + reranker against hybrid + reranker: within noise on tuning; on held-out +0.0870 (4 queries gained, none
    lost) with [+0.0217, +0.1739], excludes zero. The tuning split called these tied and the rule preferred dense
    for having fewer parts; the held-out split does not call them tied.
  - Chunk size 500 within the budget: within noise on tuning; on held-out -0.1522 with [-0.2826, -0.0217], excludes
    zero. In the top 10 view it is behind on both splits.
- **The recommended config is not the highest on the held-out split.** Chunk size 2000 has recall@10 0.7391 against
  0.6522, and 0.6739 against 0.6522 within 10,000 characters. Both differences are within noise ([-0.0435, +0.2174]
  and [-0.1087, +0.1522]), as they were on tuning, so no direction is claimed, and 2000 still returns 19,918
  characters in the top 10 with 77.7% of its reranker pairs truncated. The recommendation is unchanged.
- Every held-out number is a lower bound (mined gold spans only), and every interval above is wide: the recommended
  config's own recall@10 could plausibly be anywhere from 0.50 to 0.78.

## The gate

The ticket asks for the gate to run the recommended config if its run time on a hosted runner is acceptable. The
orchestrator fixed "acceptable" before measuring: at most 10 minutes with every cache restored, at most 30 minutes
when a pull request changes retrieval so that every reranker pair is scored again, and at most 90 minutes on a full
cache miss.

Measured on a GitHub hosted runner (ubuntu-latest, 4 cores, 15 GB, no GPU; Actions run
[50613736700](https://github.com/somen4898/exhibit/actions/runs/50613736700), a throwaway workflow since removed):

| Measured | Result |
| --- | --- |
| `uv sync --locked --extra dense` | 29 s, a 5.7 GB environment |
| Embed 500 chunks with the FLP model | 141.7 s |
| Score 100 reranker pairs | 76.5 s |
| Download and load the two models | 14.4 s and 16.9 s, 2.7 GB of files |

| Projected | Time | Limit | Holds |
| --- | --- | --- | --- |
| Full cache miss: embed 56,603 chunks, score 112 x 50 pairs, fetch the corpus | about 345 min (267 + 71 + 6) | 90 min | no |
| Every pair scored again | 71 min | 30 min | no |
| Everything restored from the cache | a few minutes (not measured) | 10 min | probably |

Not measured: a CPU-only torch build. The attempt to pin one through `tool.uv.sources` had no effect, because torch
is not a direct dependency of this project, and the install is not what breaks the limits.

**So the fallback is taken.**

- **The required CI check stays on keyword search at chunk size 1000** (`ci` in `golden/gate_config.json`, baseline
  `golden/baseline.json`). It runs in under a minute with the corpus cached and catches regressions in chunking, the
  corpus, the golden set, scoring and keyword search. It does not exercise the embedding model or the reranker.
- **The recommended config has its own baseline**, `golden/baseline-recommended.json` (`recommended` in the same
  gate config record), computed on a developer's machine with the device recorded in the file, and checked by the
  same comparison. Run it before merging a change to retrieval:

```
EXHIBIT_CORPUS=DATA/opinions EXHIBIT_CACHE=DATA/index HF_HOME=DATA/hf HF_HUB_OFFLINE=1 \
  uv run --extra dense pytest -m recommended_gate -s
```

That baseline, computed on an Apple Silicon laptop (device `mps:0`) over all 112 queries of golden set v3: recall@10
0.7589, MRR@10 0.4526, nDCG@10 0.5264. With embeddings and reranker scores cached the local gate takes about 8
seconds. On another device the cache keys differ, so the first run embeds the corpus and scores every pair again,
and the hits may not match a baseline made on MPS (MPS against CPU was compared only for bge-small, in ticket 05).

Nothing enforces that local run. A change that degrades only dense retrieval or the reranker passes CI.

## The red pull request

[Pull request #26](https://github.com/somen4898/exhibit/pull/26), "DO NOT MERGE: gate demonstration, a deliberately
bad change to keyword search", is left open and unmerged to show the gate failing. Its one change makes keyword
search index only the first 300 characters of each chunk. The unit tests pass and the `gate` check fails
([the failing run](https://github.com/somen4898/exhibit/actions/runs/50629963736/job/156226612502)):

```
gate FAILED: recall@10 went from 0.4018 to 0.2589 over 112 queries; the gate allows a drop of 0.01.
26 flipped queries (rank of the first relevant chunk in the top 10, baseline -> this run):
  q-4340327  commercial  rank 6 -> none
  q-4340450  criminal  rank 4 -> none
  q-4340529  civil-procedure  rank none -> 3
  ...
```

The run is the second attempt. The first attempt stopped before the gate on an unrelated unit test that asserts a
latency of 0.0 ms and fails on a slow runner (`test_a_second_run_changes_nothing_above_the_timing_section`); it was
re-run without any change to the branch.
