# The config ladder on the held-out split

Written by `exhibit report --split held-out`. Do not edit it by hand: run the command again.

- **Split:** the held-out split, 46 of the 112 golden items of golden set v3.
- **Read this first:** the held-out split has mined gold spans only, because hole filling was done on the tuning split alone. The numbers here are comparable with the tuning ladder's "mined gold spans only" column, which is repeated beside them below, and not with the tuning ladder's other numbers, which also count the gold spans hole filling added. A held-out number is a lower bound: a config that finds a different passage that answers the query is scored as a miss.
- **Corpus manifest hash:** `2ca28a8dc3f194a9aca17d309edd8317f671a85758d2664261a63c17bfecbd90`
- **Noise:** with 46 held-out queries, one query is 2.2 points of recall@10, so the intervals below are wide.
- **Metrics:** a query's gold spans are alternatives, so one relevant chunk in the top 10 is a hit. MRR@10 is 1 / rank of the first relevant chunk and nDCG@10 is 1 / log2(rank + 1) of that same chunk.
- **Characters retrieved:** the total length of a query's top 10 chunks, averaged over the queries.
- **Recall within 10,000 characters:** a query's ranked chunks are read in order until the next one would pass 10,000 characters, and the query is a hit if one of those is relevant. Each chunk counts its full length, so text shared by two overlapping chunks counts twice. This view does not reward a config for returning larger chunks. Without a reranker the chunks are read from the top 100 of the retrieval method. With a reranker they are read from the 50 chunks it re-sorted, in its order: about 20 chunks at chunk size 500, 10 at 1000 and 5 at 2000, where the top 10 holds about 5,000, 10,000 and 20,000 characters.
- **Scored once:** the recommended config and the command that writes this file were committed before the held-out split was scored, and no config, rule or golden item was changed afterwards.
- **Added step:** "dense, FLP + reranker" is not in the spec's ladder. The orchestrator added it on the tuning split, where hybrid alone scores below dense alone, so that the ladder shows the reranker on the stronger retrieval method.

## Configs

The last two columns are only in this report. The interval is the bootstrap 95% interval of the config's own recall@10: 10,000 resamples of the 46 queries, seed 0, percentile method. The tuning column is the config's recall@10 on the tuning split scored on mined gold spans alone, the only tuning number these can be read against.

| Config | Chunk size | recall@10 | MRR@10 | nDCG@10 | Characters retrieved | Recall within 10,000 characters | recall@10, 95% interval | Tuning recall@10, mined gold spans only |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 1000 | 0.1957 | 0.0993 | 0.1225 | 9,986 | 0.1957 | [0.0870, 0.3261] | 0.3182 |
| dense, bge-small | 1000 | 0.3696 | 0.2430 | 0.2739 | 9,945 | 0.3696 | [0.2391, 0.5000] | 0.4545 |
| dense, FLP modernbert | 1000 | 0.4783 | 0.2343 | 0.2918 | 9,935 | 0.4783 | [0.3261, 0.6304] | 0.5303 |
| hybrid, FLP | 1000 | 0.3696 | 0.1621 | 0.2094 | 9,977 | 0.3696 | [0.2391, 0.5217] | 0.3939 |
| hybrid, FLP + reranker | 1000 | 0.5652 | 0.3365 | 0.3914 | 9,982 | 0.5652 | [0.4130, 0.6957] | 0.6212 |
| dense, FLP + reranker | 1000 | 0.6522 | 0.3441 | 0.4174 | 9,988 | 0.6522 | [0.5000, 0.7826] | 0.6364 |
| dense, FLP + reranker, 500 | 500 | 0.4130 | 0.2014 | 0.2509 | 4,993 | 0.5000 | [0.2826, 0.5652] | 0.4848 |
| dense, FLP + reranker, 2000 | 2000 | 0.7391 | 0.4664 | 0.5338 | 19,918 | 0.6739 | [0.6087, 0.8696] | 0.7273 |

## Per category

The number after each category is its held-out queries.

### recall@10

| Config | civil-procedure (5) | commercial (10) | constitutional (5) | criminal (10) | labor-employment (5) | regulatory (5) | sentencing-postconviction (6) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.0000 | 0.3000 | 0.0000 | 0.1000 | 0.4000 | 0.4000 | 0.1667 |
| dense, bge-small | 0.2000 | 0.4000 | 0.6000 | 0.3000 | 0.6000 | 0.4000 | 0.1667 |
| dense, FLP modernbert | 0.4000 | 0.5000 | 0.8000 | 0.4000 | 0.4000 | 0.6000 | 0.3333 |
| hybrid, FLP | 0.4000 | 0.5000 | 0.2000 | 0.2000 | 0.6000 | 0.6000 | 0.1667 |
| hybrid, FLP + reranker | 0.4000 | 0.5000 | 0.6000 | 0.6000 | 0.6000 | 0.8000 | 0.5000 |
| dense, FLP + reranker | 0.6000 | 0.7000 | 0.6000 | 0.7000 | 0.6000 | 0.8000 | 0.5000 |
| dense, FLP + reranker, 500 | 0.2000 | 0.6000 | 0.4000 | 0.5000 | 0.4000 | 0.4000 | 0.1667 |
| dense, FLP + reranker, 2000 | 0.8000 | 0.8000 | 0.2000 | 0.9000 | 0.8000 | 1.0000 | 0.5000 |

### MRR@10

| Config | civil-procedure (5) | commercial (10) | constitutional (5) | criminal (10) | labor-employment (5) | regulatory (5) | sentencing-postconviction (6) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.0000 | 0.1533 | 0.0000 | 0.0200 | 0.2500 | 0.2500 | 0.0556 |
| dense, bge-small | 0.1000 | 0.2533 | 0.4400 | 0.2500 | 0.2222 | 0.2667 | 0.1667 |
| dense, FLP modernbert | 0.0486 | 0.2643 | 0.3917 | 0.2417 | 0.2286 | 0.3500 | 0.1042 |
| hybrid, FLP | 0.0536 | 0.1972 | 0.0500 | 0.0500 | 0.4200 | 0.4400 | 0.0278 |
| hybrid, FLP + reranker | 0.2286 | 0.3125 | 0.3222 | 0.3417 | 0.2167 | 0.7000 | 0.2667 |
| dense, FLP + reranker | 0.2508 | 0.2622 | 0.3286 | 0.4200 | 0.2000 | 0.7000 | 0.2685 |
| dense, FLP + reranker, 500 | 0.2000 | 0.2079 | 0.3000 | 0.3125 | 0.1200 | 0.1667 | 0.0208 |
| dense, FLP + reranker, 2000 | 0.4619 | 0.4500 | 0.2000 | 0.5667 | 0.6667 | 0.7286 | 0.1667 |

### nDCG@10

| Config | civil-procedure (5) | commercial (10) | constitutional (5) | criminal (10) | labor-employment (5) | regulatory (5) | sentencing-postconviction (6) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.0000 | 0.1887 | 0.0000 | 0.0387 | 0.2861 | 0.2861 | 0.0833 |
| dense, bge-small | 0.1262 | 0.2887 | 0.4774 | 0.2631 | 0.3126 | 0.3000 | 0.1667 |
| dense, FLP modernbert | 0.1245 | 0.3226 | 0.4893 | 0.2787 | 0.2667 | 0.4123 | 0.1577 |
| hybrid, FLP | 0.1298 | 0.2664 | 0.0861 | 0.0856 | 0.4578 | 0.4774 | 0.0594 |
| hybrid, FLP + reranker | 0.2667 | 0.3577 | 0.3864 | 0.4049 | 0.3123 | 0.7262 | 0.3200 |
| dense, FLP + reranker | 0.3269 | 0.3638 | 0.3929 | 0.4911 | 0.2985 | 0.7262 | 0.3220 |
| dense, FLP + reranker, 500 | 0.2000 | 0.2968 | 0.3262 | 0.3577 | 0.1840 | 0.2262 | 0.0526 |
| dense, FLP + reranker, 2000 | 0.5379 | 0.5385 | 0.2000 | 0.6524 | 0.7000 | 0.7929 | 0.2487 |

## Steps

Each step is compared with an earlier one on the same queries. Gained are the queries that are a hit in the step and a miss in the config it is compared with; lost are the reverse. The interval is a paired bootstrap 95% interval of the difference: 10,000 resamples of the queries, seed 0, percentile method. A step whose interval includes zero reads "within noise: the interval includes zero", and no direction is claimed for it.

### Top 10 results (recall@10)

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 10 | 2 | +0.1739 | [+0.0435, +0.3043] | the interval excludes zero |
| dense, FLP modernbert | keyword | 13 | 0 | +0.2826 | [+0.1522, +0.4130] | the interval excludes zero |
| hybrid, FLP | dense, FLP modernbert | 1 | 6 | -0.1087 | [-0.2174, +0.0000] | within noise: the interval includes zero |
| hybrid, FLP + reranker | hybrid, FLP | 10 | 1 | +0.1957 | [+0.0652, +0.3261] | the interval excludes zero |
| dense, FLP + reranker | dense, FLP modernbert | 10 | 2 | +0.1739 | [+0.0435, +0.3261] | the interval excludes zero |
| dense, FLP + reranker | hybrid, FLP + reranker | 4 | 0 | +0.0870 | [+0.0217, +0.1739] | the interval excludes zero |
| dense, FLP + reranker, 500 | dense, FLP + reranker | 1 | 12 | -0.2391 | [-0.3696, -0.1087] | the interval excludes zero |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | 7 | 3 | +0.0870 | [-0.0435, +0.2174] | within noise: the interval includes zero |

### Within 10,000 characters

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 10 | 2 | +0.1739 | [+0.0435, +0.3043] | the interval excludes zero |
| dense, FLP modernbert | keyword | 13 | 0 | +0.2826 | [+0.1522, +0.4130] | the interval excludes zero |
| hybrid, FLP | dense, FLP modernbert | 1 | 6 | -0.1087 | [-0.2174, +0.0000] | within noise: the interval includes zero |
| hybrid, FLP + reranker | hybrid, FLP | 10 | 1 | +0.1957 | [+0.0652, +0.3261] | the interval excludes zero |
| dense, FLP + reranker | dense, FLP modernbert | 10 | 2 | +0.1739 | [+0.0435, +0.3261] | the interval excludes zero |
| dense, FLP + reranker | hybrid, FLP + reranker | 4 | 0 | +0.0870 | [+0.0217, +0.1739] | the interval excludes zero |
| dense, FLP + reranker, 500 | dense, FLP + reranker | 2 | 9 | -0.1522 | [-0.2826, -0.0217] | the interval excludes zero |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | 6 | 5 | +0.0217 | [-0.1087, +0.1522] | within noise: the interval includes zero |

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
| hybrid, FLP + reranker | `BAAI/bge-reranker-v2-m3` | 2,300 | 0 | 0.0% | 512 | 46 | 10 | 1 |
| dense, FLP + reranker | `BAAI/bge-reranker-v2-m3` | 2,300 | 0 | 0.0% | 512 | 46 | 10 | 2 |
| dense, FLP + reranker, 500 | `BAAI/bge-reranker-v2-m3` | 2,300 | 0 | 0.0% | 512 | 46 | 9 | 2 |
| dense, FLP + reranker, 2000 | `BAAI/bge-reranker-v2-m3` | 2,300 | 1,787 | 77.7% | 512 | 46 | 5 | 2 |

## Against the tuning split

Every step again, on both splits: the tuning split scored on mined gold spans alone, and the held-out split. "Same reading" means both intervals exclude zero in the same direction, or both include it. Two splits that are both within noise say nothing about direction, on either.

### Top 10 results (recall@10)

5 of 8 steps have the same reading on both splits; the others are marked in the last column.

| Step | Compared with | Tuning difference | Tuning 95% interval | Held-out difference | Held-out 95% interval | Held-out against tuning |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | +0.1364 | [+0.0152, +0.2576] | +0.1739 | [+0.0435, +0.3043] | same reading |
| dense, FLP modernbert | keyword | +0.2121 | [+0.0909, +0.3333] | +0.2826 | [+0.1522, +0.4130] | same reading |
| hybrid, FLP | dense, FLP modernbert | -0.1364 | [-0.2576, -0.0303] | -0.1087 | [-0.2174, +0.0000] | different: within noise on the held-out split only |
| hybrid, FLP + reranker | hybrid, FLP | +0.2273 | [+0.1212, +0.3333] | +0.1957 | [+0.0652, +0.3261] | same reading |
| dense, FLP + reranker | dense, FLP modernbert | +0.1061 | [+0.0000, +0.2121] | +0.1739 | [+0.0435, +0.3261] | different: within noise on the tuning split only |
| dense, FLP + reranker | hybrid, FLP + reranker | +0.0152 | [-0.0303, +0.0606] | +0.0870 | [+0.0217, +0.1739] | different: within noise on the tuning split only |
| dense, FLP + reranker, 500 | dense, FLP + reranker | -0.1515 | [-0.2576, -0.0455] | -0.2391 | [-0.3696, -0.1087] | same reading |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | +0.0909 | [-0.0152, +0.1970] | +0.0870 | [-0.0435, +0.2174] | same reading |

### Within 10,000 characters

4 of 8 steps have the same reading on both splits; the others are marked in the last column.

| Step | Compared with | Tuning difference | Tuning 95% interval | Held-out difference | Held-out 95% interval | Held-out against tuning |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | +0.1364 | [+0.0152, +0.2576] | +0.1739 | [+0.0435, +0.3043] | same reading |
| dense, FLP modernbert | keyword | +0.2121 | [+0.0909, +0.3333] | +0.2826 | [+0.1522, +0.4130] | same reading |
| hybrid, FLP | dense, FLP modernbert | -0.1364 | [-0.2576, -0.0303] | -0.1087 | [-0.2174, +0.0000] | different: within noise on the held-out split only |
| hybrid, FLP + reranker | hybrid, FLP | +0.2273 | [+0.1212, +0.3333] | +0.1957 | [+0.0652, +0.3261] | same reading |
| dense, FLP + reranker | dense, FLP modernbert | +0.1061 | [+0.0000, +0.2121] | +0.1739 | [+0.0435, +0.3261] | different: within noise on the tuning split only |
| dense, FLP + reranker | hybrid, FLP + reranker | +0.0152 | [-0.0303, +0.0606] | +0.0870 | [+0.0217, +0.1739] | different: within noise on the tuning split only |
| dense, FLP + reranker, 500 | dense, FLP + reranker | -0.0758 | [-0.1818, +0.0303] | -0.1522 | [-0.2826, -0.0217] | different: within noise on the tuning split only |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | +0.0455 | [-0.0606, +0.1515] | +0.0217 | [-0.1087, +0.1522] | same reading |

### Order of the configs

By recall@10, highest first, configs with equal recall in ladder order. The order is the same on both splits. An order is not a finding where the steps above are within noise.

- **Tuning, mined gold spans only:** dense, FLP + reranker, 2000 (0.7273), dense, FLP + reranker (0.6364), hybrid, FLP + reranker (0.6212), dense, FLP modernbert (0.5303), dense, FLP + reranker, 500 (0.4848), dense, bge-small (0.4545), hybrid, FLP (0.3939), keyword (0.3182)
- **Held-out:** dense, FLP + reranker, 2000 (0.7391), dense, FLP + reranker (0.6522), hybrid, FLP + reranker (0.5652), dense, FLP modernbert (0.4783), dense, FLP + reranker, 500 (0.4130), dense, bge-small (0.3696), hybrid, FLP (0.3696), keyword (0.1957)

### The recommended config

The recommended config is "dense, FLP + reranker". It was chosen on the tuning split before this split was scored, and these numbers do not change it. On held-out recall@10 it is not the highest: "dense, FLP + reranker, 2000" has 0.7391 against its 0.6522, a difference that reads "within noise: the interval includes zero". On held-out recall within 10,000 characters it is not the highest: "dense, FLP + reranker, 2000" has 0.6739 against its 0.6522, a difference that reads "within noise: the interval includes zero".

## Timing

Measured on the machine that wrote this file. On the same machine, the rows of this table are the only lines of the file that change from one run to the next. Latency is the median over the held-out queries of one search for the top 100 chunks (50 with a reranker), which is what filling the budget needs. For a dense or hybrid config it includes embedding the query. It does not count the index build or the reranker: reranker scores are cached, so the time the reranker took the first time is in its own column, and a query through a reranked config costs the latency plus the per-query scoring time.

| Config | Median query latency | Reranker scoring | Index build time |
| --- | --- | --- | --- |
| keyword | 17.6 ms |  | keyword index 3.5 s (built in this run) |
| dense, bge-small | 11.6 ms |  | embeddings 297 s (recorded when they were built and cached) |
| dense, FLP modernbert | 14.7 ms |  | embeddings 1,418 s (recorded when they were built and cached) |
| hybrid, FLP | 35.5 ms |  | keyword index 3.4 s (built in this run); embeddings 1,418 s (recorded when they were built and cached) |
| hybrid, FLP + reranker | 35.7 ms | 144 s for 46 queries, 3.1 s per query (recorded when they were scored) | keyword index 3.6 s (built in this run); embeddings 1,418 s (recorded when they were built and cached) |
| dense, FLP + reranker | 16.0 ms | 145 s for 46 queries, 3.1 s per query (recorded when they were scored) | embeddings 1,418 s (recorded when they were built and cached) |
| dense, FLP + reranker, 500 | 21.8 ms | 83 s for 46 queries, 1.8 s per query (recorded when they were scored) | embeddings 2,177 s (recorded when they were built and cached) |
| dense, FLP + reranker, 2000 | 12.4 ms | 223 s for 46 queries, 4.9 s per query (recorded when they were scored) | embeddings 1,436 s (recorded when they were built and cached) |
