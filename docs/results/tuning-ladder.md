# The config ladder on the tuning split

Written by `exhibit report`. Do not edit it by hand: run the command again.

- **Split:** the tuning split, 66 of the 112 golden items of golden set v3. The held-out split is not scored here.
- **Corpus manifest hash:** `2ca28a8dc3f194a9aca17d309edd8317f671a85758d2664261a63c17bfecbd90`
- **Noise:** with 66 tuning queries, one query is 1.5 points of recall@10, so the intervals below are wide.
- **Metrics:** a query's gold spans are alternatives, so one relevant chunk in the top 10 is a hit. MRR@10 is 1 / rank of the first relevant chunk and nDCG@10 is 1 / log2(rank + 1) of that same chunk.
- **Characters retrieved:** the total length of a query's top 10 chunks, averaged over the queries.
- **Recall within 10,000 characters:** a query's ranked chunks are read in order until the next one would pass 10,000 characters, and the query is a hit if one of those is relevant. Each chunk counts its full length, so text shared by two overlapping chunks counts twice. This view does not reward a config for returning larger chunks. Without a reranker the chunks are read from the top 100 of the retrieval method. With a reranker they are read from the 50 chunks it re-sorted, in its order: about 20 chunks at chunk size 500, 10 at 1000 and 5 at 2000, where the top 10 holds about 5,000, 10,000 and 20,000 characters.
- **Best method:** at chunk size 1,000 the config with the highest recall@10, ties broken by MRR@10, is "dense, FLP + reranker". It is the only method run at other chunk sizes. This picks what to run at other sizes; it is not a recommendation. Its difference in recall@10 from "dense, FLP modernbert" is the interval excludes zero. Its difference in recall@10 from "hybrid, FLP + reranker" is within noise: the interval includes zero.
- **Added step:** "dense, FLP + reranker" is not in the spec's ladder. The orchestrator added it because hybrid alone scores below dense alone here, so the spec's ladder would not show the reranker on the stronger retrieval method.
- **Hole filling:** gold spans were added by hole filling on the tuning split only. A tuning query now has more ways to be a hit than a held-out query, so the numbers here are no longer comparable with held-out numbers at the same strictness: the held-out split is scored on mined gold spans alone, which is a lower bound.

## Configs

| Config | Chunk size | recall@10 | MRR@10 | nDCG@10 | Characters retrieved | Recall within 10,000 characters |
| --- | --- | --- | --- | --- | --- | --- |
| keyword | 1000 | 0.5455 | 0.2396 | 0.3109 | 9,978 | 0.5455 |
| dense, bge-small | 1000 | 0.6667 | 0.2888 | 0.3788 | 9,972 | 0.6667 |
| dense, FLP modernbert | 1000 | 0.7121 | 0.3517 | 0.4374 | 9,976 | 0.7121 |
| hybrid, FLP | 1000 | 0.5758 | 0.3263 | 0.3869 | 9,985 | 0.5758 |
| hybrid, FLP + reranker | 1000 | 0.8182 | 0.5315 | 0.6007 | 9,992 | 0.8182 |
| dense, FLP + reranker | 1000 | 0.8333 | 0.5282 | 0.6024 | 9,989 | 0.8333 |
| dense, FLP + reranker, 500 | 500 | 0.6818 | 0.4033 | 0.4698 | 4,998 | 0.7424 |
| dense, FLP + reranker, 2000 | 2000 | 0.8636 | 0.6019 | 0.6656 | 19,914 | 0.8182 |

## Per category

The number after each category is its tuning queries.

### recall@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.7000 | 0.5000 | 0.4286 | 0.6923 | 0.5000 | 0.1250 | 0.7500 |
| dense, bge-small | 0.6000 | 0.5000 | 1.0000 | 0.6923 | 0.6667 | 0.6250 | 0.7500 |
| dense, FLP modernbert | 0.7000 | 0.7143 | 0.7143 | 0.7692 | 0.6667 | 0.6250 | 0.7500 |
| hybrid, FLP | 0.5000 | 0.5714 | 0.7143 | 0.7692 | 0.5000 | 0.1250 | 0.7500 |
| hybrid, FLP + reranker | 0.8000 | 0.6429 | 0.8571 | 0.9231 | 0.8333 | 0.7500 | 1.0000 |
| dense, FLP + reranker | 0.8000 | 0.5714 | 1.0000 | 1.0000 | 0.8333 | 0.7500 | 1.0000 |
| dense, FLP + reranker, 500 | 0.5000 | 0.6429 | 0.8571 | 0.9231 | 0.1667 | 0.6250 | 0.8750 |
| dense, FLP + reranker, 2000 | 0.7000 | 0.7143 | 1.0000 | 1.0000 | 0.8333 | 0.8750 | 1.0000 |

### MRR@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.3717 | 0.3065 | 0.1159 | 0.1816 | 0.2278 | 0.1250 | 0.2835 |
| dense, bge-small | 0.2644 | 0.2864 | 0.3302 | 0.1734 | 0.3102 | 0.2847 | 0.4625 |
| dense, FLP modernbert | 0.3917 | 0.3827 | 0.1694 | 0.4821 | 0.2917 | 0.2972 | 0.2948 |
| hybrid, FLP | 0.3333 | 0.3423 | 0.2444 | 0.4551 | 0.3750 | 0.1250 | 0.3167 |
| hybrid, FLP + reranker | 0.4319 | 0.4881 | 0.7347 | 0.5000 | 0.5278 | 0.4449 | 0.6949 |
| dense, FLP + reranker | 0.4643 | 0.4524 | 0.7786 | 0.5218 | 0.5278 | 0.3484 | 0.7125 |
| dense, FLP + reranker, 500 | 0.2810 | 0.5595 | 0.3109 | 0.5342 | 0.0833 | 0.2420 | 0.5521 |
| dense, FLP + reranker, 2000 | 0.5033 | 0.5060 | 0.7905 | 0.7205 | 0.6000 | 0.4283 | 0.7104 |

### nDCG@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.4463 | 0.3524 | 0.1884 | 0.3010 | 0.2905 | 0.1250 | 0.3936 |
| dense, bge-small | 0.3450 | 0.3362 | 0.4928 | 0.2963 | 0.3938 | 0.3665 | 0.5310 |
| dense, FLP modernbert | 0.4693 | 0.4630 | 0.2959 | 0.5489 | 0.3872 | 0.3683 | 0.4025 |
| hybrid, FLP | 0.3762 | 0.3984 | 0.3495 | 0.5315 | 0.4051 | 0.1250 | 0.4263 |
| hybrid, FLP + reranker | 0.5184 | 0.5281 | 0.7619 | 0.6061 | 0.6030 | 0.5150 | 0.7650 |
| dense, FLP + reranker | 0.5457 | 0.4830 | 0.8311 | 0.6416 | 0.6030 | 0.4402 | 0.7804 |
| dense, FLP + reranker, 500 | 0.3320 | 0.5808 | 0.4395 | 0.6283 | 0.1052 | 0.3293 | 0.6311 |
| dense, FLP + reranker, 2000 | 0.5518 | 0.5588 | 0.8410 | 0.7907 | 0.6533 | 0.5352 | 0.7775 |

## Hole filling

78 gold spans on 32 tuning queries were added by hole filling. The first column of numbers scores each config on the mined gold spans alone, which is how the held-out split is scored; the last counts the queries that are a hit only through an added gold span. 5 tuning queries have 5 or more gold spans: a query with that many answers in the corpus is a generic question.

| Config | recall@10, mined gold spans only | recall@10 | Queries gained from hole filling |
| --- | --- | --- | --- |
| keyword | 0.3182 | 0.5455 | 15 |
| dense, bge-small | 0.4545 | 0.6667 | 14 |
| dense, FLP modernbert | 0.5303 | 0.7121 | 12 |
| hybrid, FLP | 0.3939 | 0.5758 | 12 |
| hybrid, FLP + reranker | 0.6212 | 0.8182 | 13 |
| dense, FLP + reranker | 0.6364 | 0.8333 | 13 |
| dense, FLP + reranker, 500 | 0.4848 | 0.6818 | 13 |
| dense, FLP + reranker, 2000 | 0.7273 | 0.8636 | 9 |

## Steps

Each step is compared with an earlier one on the same queries. Gained are the queries that are a hit in the step and a miss in the config it is compared with; lost are the reverse. The interval is a paired bootstrap 95% interval of the difference: 10,000 resamples of the queries, seed 0, percentile method. A step whose interval includes zero reads "within noise: the interval includes zero", and no direction is claimed for it.

### Top 10 results (recall@10)

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 12 | 4 | +0.1212 | [+0.0000, +0.2424] | within noise: the interval includes zero |
| dense, FLP modernbert | keyword | 15 | 4 | +0.1667 | [+0.0455, +0.2879] | the interval excludes zero |
| hybrid, FLP | dense, FLP modernbert | 4 | 13 | -0.1364 | [-0.2576, -0.0152] | the interval excludes zero |
| hybrid, FLP + reranker | hybrid, FLP | 17 | 1 | +0.2424 | [+0.1364, +0.3636] | the interval excludes zero |
| dense, FLP + reranker | dense, FLP modernbert | 10 | 2 | +0.1212 | [+0.0303, +0.2273] | the interval excludes zero |
| dense, FLP + reranker | hybrid, FLP + reranker | 2 | 1 | +0.0152 | [-0.0303, +0.0606] | within noise: the interval includes zero |
| dense, FLP + reranker, 500 | dense, FLP + reranker | 1 | 11 | -0.1515 | [-0.2576, -0.0606] | the interval excludes zero |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | 5 | 3 | +0.0303 | [-0.0455, +0.1212] | within noise: the interval includes zero |

### Within 10,000 characters

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 12 | 4 | +0.1212 | [+0.0000, +0.2424] | within noise: the interval includes zero |
| dense, FLP modernbert | keyword | 15 | 4 | +0.1667 | [+0.0455, +0.2879] | the interval excludes zero |
| hybrid, FLP | dense, FLP modernbert | 4 | 13 | -0.1364 | [-0.2576, -0.0152] | the interval excludes zero |
| hybrid, FLP + reranker | hybrid, FLP | 17 | 1 | +0.2424 | [+0.1364, +0.3636] | the interval excludes zero |
| dense, FLP + reranker | dense, FLP modernbert | 10 | 2 | +0.1212 | [+0.0303, +0.2273] | the interval excludes zero |
| dense, FLP + reranker | hybrid, FLP + reranker | 2 | 1 | +0.0152 | [-0.0303, +0.0606] | within noise: the interval includes zero |
| dense, FLP + reranker, 500 | dense, FLP + reranker | 3 | 9 | -0.0909 | [-0.1970, +0.0000] | within noise: the interval includes zero |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | 3 | 4 | -0.0152 | [-0.0909, +0.0606] | within noise: the interval includes zero |

## Embeddings

Chunks over the input limit are truncated to it.

| Config | Embedding model | Cache key | Device | Chunks | Chunks over the input limit | Input limit (tokens) |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | `BAAI/bge-small-en-v1.5` | `66da1a61a53efe31` | mps:0 | 56,603 | 4 | 512 |
| dense, FLP modernbert | `freelawproject/modernbert-embed-base_finetune_512` | `77b9042ecb20db19` | mps:0 | 56,603 | 0 | 8,192 |
| hybrid, FLP | `freelawproject/modernbert-embed-base_finetune_512` | `77b9042ecb20db19` | mps:0 | 56,603 | 0 | 8,192 |
| hybrid, FLP + reranker | `freelawproject/modernbert-embed-base_finetune_512` | `77b9042ecb20db19` | mps:0 | 56,603 | 0 | 8,192 |
| dense, FLP + reranker | `freelawproject/modernbert-embed-base_finetune_512` | `77b9042ecb20db19` | mps:0 | 56,603 | 0 | 8,192 |
| dense, FLP + reranker, 500 | `freelawproject/modernbert-embed-base_finetune_512` | `3be4b83830d1df99` | mps:0 | 112,873 | 0 | 8,192 |
| dense, FLP + reranker, 2000 | `freelawproject/modernbert-embed-base_finetune_512` | `437768cdce6df0c6` | mps:0 | 28,472 | 0 | 8,192 |

## Reranker

The reranker scores each query with each of the top 50 chunks of the retrieval method. A pair is the query and one chunk together; a pair over the input limit is truncated to it, so the reranker does not see the end of that chunk. The last three columns count the queries whose top 10 the reranker changed, and those that became or stopped being hits.

| Config | Reranker | Pairs | Pairs over the input limit | Share over | Input limit (tokens) | Top 10 changed | Became hits | Stopped being hits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hybrid, FLP + reranker | `BAAI/bge-reranker-v2-m3` | 3,300 | 0 | 0.0% | 512 | 66 | 17 | 1 |
| dense, FLP + reranker | `BAAI/bge-reranker-v2-m3` | 3,300 | 0 | 0.0% | 512 | 66 | 10 | 2 |
| dense, FLP + reranker, 500 | `BAAI/bge-reranker-v2-m3` | 3,300 | 0 | 0.0% | 512 | 66 | 13 | 3 |
| dense, FLP + reranker, 2000 | `BAAI/bge-reranker-v2-m3` | 3,300 | 2,595 | 78.6% | 512 | 66 | 11 | 3 |

## Timing

Measured on the machine that wrote this file. On the same machine, the rows of this table are the only lines of the file that change from one run to the next. Latency is the median over the tuning queries of one search for the top 100 chunks (50 with a reranker), which is what filling the budget needs. For a dense or hybrid config it includes embedding the query. It does not count the index build or the reranker: reranker scores are cached, so the time the reranker took the first time is in its own column, and a query through a reranked config costs the latency plus the per-query scoring time.

| Config | Median query latency | Reranker scoring | Index build time |
| --- | --- | --- | --- |
| keyword | 18.0 ms |  | keyword index 3.4 s (built in this run) |
| dense, bge-small | 11.0 ms |  | embeddings 297 s (recorded when they were built and cached) |
| dense, FLP modernbert | 14.4 ms |  | embeddings 1,418 s (recorded when they were built and cached) |
| hybrid, FLP | 34.7 ms |  | keyword index 3.4 s (built in this run); embeddings 1,418 s (recorded when they were built and cached) |
| hybrid, FLP + reranker | 34.7 ms | 328 s for 66 queries, 5.0 s per query (recorded when they were scored) | keyword index 3.6 s (built in this run); embeddings 1,418 s (recorded when they were built and cached) |
| dense, FLP + reranker | 14.3 ms | 333 s for 66 queries, 5.0 s per query (recorded when they were scored) | embeddings 1,418 s (recorded when they were built and cached) |
| dense, FLP + reranker, 500 | 21.1 ms | 118 s for 66 queries, 1.8 s per query (recorded when they were scored) | embeddings 2,177 s (recorded when they were built and cached) |
| dense, FLP + reranker, 2000 | 11.5 ms | 321 s for 66 queries, 4.9 s per query (recorded when they were scored) | embeddings 1,436 s (recorded when they were built and cached) |
