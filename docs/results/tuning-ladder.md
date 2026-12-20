# The config ladder on the tuning split

Written by `exhibit report`. Do not edit it by hand: run the command again.

- **Split:** the tuning split, 66 of the 112 golden items of golden set v2. The held-out split is not scored here.
- **Corpus manifest hash:** `2ca28a8dc3f194a9aca17d309edd8317f671a85758d2664261a63c17bfecbd90`
- **Noise:** with 66 tuning queries, one query is 1.5 points of recall@10, so the intervals below are wide.
- **Metrics:** a query's gold spans are alternatives, so one relevant chunk in the top 10 is a hit. MRR@10 is 1 / rank of the first relevant chunk and nDCG@10 is 1 / log2(rank + 1) of that same chunk.
- **Characters retrieved:** the total length of a query's top 10 chunks, averaged over the queries.
- **Recall within 10,000 characters:** a query's ranked chunks are read in order until the next one would pass 10,000 characters, and the query is a hit if one of those is relevant. Each chunk counts its full length, so text shared by two overlapping chunks counts twice. This view does not reward a config for returning larger chunks. Without a reranker the chunks are read from the top 100 of the retrieval method. With a reranker they are read from the 50 chunks it re-sorted, in its order: about 20 chunks at chunk size 500, 10 at 1000 and 5 at 2000, where the top 10 holds about 5,000, 10,000 and 20,000 characters.
- **Best method:** at chunk size 1,000 the config with the highest recall@10, ties broken by MRR@10, is "dense, FLP + reranker". It is the only method run at other chunk sizes. This picks what to run at other sizes; it is not a recommendation. Its difference in recall@10 from "dense, FLP modernbert" is within noise: the interval includes zero. Its difference in recall@10 from "hybrid, FLP + reranker" is within noise: the interval includes zero.
- **Added step:** "dense, FLP + reranker" is not in the spec's ladder. The orchestrator added it because hybrid alone scores below dense alone here, so the spec's ladder would not show the reranker on the stronger retrieval method.

## Configs

| Config | Chunk size | recall@10 | MRR@10 | nDCG@10 | Characters retrieved | Recall within 10,000 characters |
| --- | --- | --- | --- | --- | --- | --- |
| keyword | 1000 | 0.3182 | 0.1308 | 0.1738 | 9,978 | 0.3182 |
| dense, bge-small | 1000 | 0.4545 | 0.1812 | 0.2461 | 9,972 | 0.4545 |
| dense, FLP modernbert | 1000 | 0.5303 | 0.2103 | 0.2863 | 9,976 | 0.5303 |
| hybrid, FLP | 1000 | 0.3939 | 0.2020 | 0.2480 | 9,985 | 0.3939 |
| hybrid, FLP + reranker | 1000 | 0.6212 | 0.3462 | 0.4120 | 9,992 | 0.6212 |
| dense, FLP + reranker | 1000 | 0.6364 | 0.3480 | 0.4180 | 9,989 | 0.6364 |
| dense, FLP + reranker, 500 | 500 | 0.4848 | 0.2489 | 0.3041 | 4,998 | 0.5606 |
| dense, FLP + reranker, 2000 | 2000 | 0.7273 | 0.4727 | 0.5346 | 19,914 | 0.6818 |

## Per category

The number after each category is its tuning queries.

### recall@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.3000 | 0.3571 | 0.2857 | 0.3077 | 0.3333 | 0.1250 | 0.5000 |
| dense, bge-small | 0.3000 | 0.2857 | 0.8571 | 0.4615 | 0.3333 | 0.6250 | 0.5000 |
| dense, FLP modernbert | 0.5000 | 0.5714 | 0.5714 | 0.4615 | 0.5000 | 0.5000 | 0.6250 |
| hybrid, FLP | 0.2000 | 0.5000 | 0.4286 | 0.4615 | 0.3333 | 0.1250 | 0.6250 |
| hybrid, FLP + reranker | 0.6000 | 0.5000 | 0.5714 | 0.6154 | 0.6667 | 0.7500 | 0.7500 |
| dense, FLP + reranker | 0.6000 | 0.5000 | 0.7143 | 0.6923 | 0.6667 | 0.6250 | 0.7500 |
| dense, FLP + reranker, 500 | 0.2000 | 0.5714 | 0.5714 | 0.6154 | 0.1667 | 0.5000 | 0.6250 |
| dense, FLP + reranker, 2000 | 0.4000 | 0.6429 | 1.0000 | 0.7692 | 0.6667 | 0.8750 | 0.8750 |

### MRR@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.1225 | 0.1399 | 0.0444 | 0.0880 | 0.2000 | 0.1250 | 0.2240 |
| dense, bge-small | 0.0944 | 0.1888 | 0.2667 | 0.1021 | 0.2083 | 0.2847 | 0.2062 |
| dense, FLP modernbert | 0.1917 | 0.2333 | 0.1408 | 0.3173 | 0.1583 | 0.1722 | 0.1573 |
| hybrid, FLP | 0.1250 | 0.2453 | 0.0873 | 0.2372 | 0.3333 | 0.1250 | 0.2437 |
| hybrid, FLP + reranker | 0.2052 | 0.3095 | 0.4490 | 0.3205 | 0.4722 | 0.4449 | 0.3449 |
| dense, FLP + reranker | 0.2326 | 0.3095 | 0.4929 | 0.3423 | 0.4722 | 0.3345 | 0.3625 |
| dense, FLP + reranker, 500 | 0.0310 | 0.4150 | 0.1395 | 0.3718 | 0.0208 | 0.1781 | 0.3688 |
| dense, FLP + reranker, 2000 | 0.2200 | 0.4345 | 0.7607 | 0.4769 | 0.5556 | 0.4283 | 0.5792 |

### nDCG@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.1605 | 0.1899 | 0.0983 | 0.1399 | 0.2311 | 0.1250 | 0.2894 |
| dense, bge-small | 0.1432 | 0.2117 | 0.4106 | 0.1852 | 0.2384 | 0.3665 | 0.2755 |
| dense, FLP modernbert | 0.2693 | 0.3159 | 0.2406 | 0.3521 | 0.2414 | 0.2433 | 0.2653 |
| hybrid, FLP | 0.1431 | 0.3057 | 0.1653 | 0.2917 | 0.3333 | 0.1250 | 0.3388 |
| hybrid, FLP + reranker | 0.2956 | 0.3588 | 0.4762 | 0.3937 | 0.5218 | 0.5150 | 0.4384 |
| dense, FLP + reranker | 0.3184 | 0.3588 | 0.5454 | 0.4292 | 0.5218 | 0.4025 | 0.4537 |
| dense, FLP + reranker, 500 | 0.0690 | 0.4524 | 0.2414 | 0.4312 | 0.0526 | 0.2489 | 0.4311 |
| dense, FLP + reranker, 2000 | 0.2649 | 0.4874 | 0.8146 | 0.5499 | 0.5833 | 0.5352 | 0.6470 |

## Steps

Each step is compared with an earlier one on the same queries. Gained are the queries that are a hit in the step and a miss in the config it is compared with; lost are the reverse. The interval is a paired bootstrap 95% interval of the difference: 10,000 resamples of the queries, seed 0, percentile method. A step whose interval includes zero reads "within noise: the interval includes zero", and no direction is claimed for it.

### Top 10 results (recall@10)

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 14 | 5 | +0.1364 | [+0.0152, +0.2576] | the interval excludes zero |
| dense, FLP modernbert | keyword | 17 | 3 | +0.2121 | [+0.0909, +0.3333] | the interval excludes zero |
| hybrid, FLP | dense, FLP modernbert | 3 | 12 | -0.1364 | [-0.2576, -0.0303] | the interval excludes zero |
| hybrid, FLP + reranker | hybrid, FLP | 16 | 1 | +0.2273 | [+0.1212, +0.3333] | the interval excludes zero |
| dense, FLP + reranker | dense, FLP modernbert | 10 | 3 | +0.1061 | [+0.0000, +0.2121] | within noise: the interval includes zero |
| dense, FLP + reranker | hybrid, FLP + reranker | 2 | 1 | +0.0152 | [-0.0303, +0.0606] | within noise: the interval includes zero |
| dense, FLP + reranker, 500 | dense, FLP + reranker | 2 | 12 | -0.1515 | [-0.2576, -0.0455] | the interval excludes zero |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | 10 | 4 | +0.0909 | [-0.0152, +0.1970] | within noise: the interval includes zero |

### Within 10,000 characters

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 14 | 5 | +0.1364 | [+0.0152, +0.2576] | the interval excludes zero |
| dense, FLP modernbert | keyword | 17 | 3 | +0.2121 | [+0.0909, +0.3333] | the interval excludes zero |
| hybrid, FLP | dense, FLP modernbert | 3 | 12 | -0.1364 | [-0.2576, -0.0303] | the interval excludes zero |
| hybrid, FLP + reranker | hybrid, FLP | 16 | 1 | +0.2273 | [+0.1212, +0.3333] | the interval excludes zero |
| dense, FLP + reranker | dense, FLP modernbert | 10 | 3 | +0.1061 | [+0.0000, +0.2121] | within noise: the interval includes zero |
| dense, FLP + reranker | hybrid, FLP + reranker | 2 | 1 | +0.0152 | [-0.0303, +0.0606] | within noise: the interval includes zero |
| dense, FLP + reranker, 500 | dense, FLP + reranker | 4 | 9 | -0.0758 | [-0.1818, +0.0303] | within noise: the interval includes zero |
| dense, FLP + reranker, 2000 | dense, FLP + reranker | 8 | 5 | +0.0455 | [-0.0606, +0.1515] | within noise: the interval includes zero |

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
| hybrid, FLP + reranker | `BAAI/bge-reranker-v2-m3` | 3,300 | 0 | 0.0% | 512 | 66 | 16 | 1 |
| dense, FLP + reranker | `BAAI/bge-reranker-v2-m3` | 3,300 | 0 | 0.0% | 512 | 66 | 10 | 3 |
| dense, FLP + reranker, 500 | `BAAI/bge-reranker-v2-m3` | 3,300 | 0 | 0.0% | 512 | 66 | 12 | 5 |
| dense, FLP + reranker, 2000 | `BAAI/bge-reranker-v2-m3` | 3,300 | 2,595 | 78.6% | 512 | 66 | 10 | 4 |

## Timing

Measured on the machine that wrote this file. On the same machine, the rows of this table are the only lines of the file that change from one run to the next. Latency is the median over the tuning queries of one search for the top 100 chunks (50 with a reranker), which is what filling the budget needs. For a dense or hybrid config it includes embedding the query. It does not count the index build or the reranker: reranker scores are cached, so the time the reranker took the first time is in its own column, and a query through a reranked config costs the latency plus the per-query scoring time.

| Config | Median query latency | Reranker scoring | Index build time |
| --- | --- | --- | --- |
| keyword | 18.0 ms |  | keyword index 3.5 s (built in this run) |
| dense, bge-small | 13.2 ms |  | embeddings 297 s (recorded when they were built and cached) |
| dense, FLP modernbert | 14.8 ms |  | embeddings 1,418 s (recorded when they were built and cached) |
| hybrid, FLP | 35.3 ms |  | keyword index 3.5 s (built in this run); embeddings 1,418 s (recorded when they were built and cached) |
| hybrid, FLP + reranker | 35.4 ms | 328 s for 66 queries, 5.0 s per query (recorded when they were scored) | keyword index 3.7 s (built in this run); embeddings 1,418 s (recorded when they were built and cached) |
| dense, FLP + reranker | 14.7 ms | 333 s for 66 queries, 5.0 s per query (recorded when they were scored) | embeddings 1,418 s (recorded when they were built and cached) |
| dense, FLP + reranker, 500 | 21.6 ms | 118 s for 66 queries, 1.8 s per query (recorded when they were scored) | embeddings 2,177 s (recorded when they were built and cached) |
| dense, FLP + reranker, 2000 | 11.7 ms | 321 s for 66 queries, 4.9 s per query (recorded when they were scored) | embeddings 1,436 s (recorded when they were built and cached) |
