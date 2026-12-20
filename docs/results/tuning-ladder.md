# The config ladder on the tuning split

Written by `exhibit report`. Do not edit it by hand: run the command again.

- **Split:** the tuning split, 66 of the 112 golden items of golden set v2. The held-out split is not scored here.
- **Corpus manifest hash:** `2ca28a8dc3f194a9aca17d309edd8317f671a85758d2664261a63c17bfecbd90`
- **Noise:** with 66 tuning queries, one query is 1.5 points of recall@10, so the intervals below are wide.
- **Metrics:** a query's gold spans are alternatives, so one relevant chunk in the top 10 is a hit. MRR@10 is 1 / rank of the first relevant chunk and nDCG@10 is 1 / log2(rank + 1) of that same chunk.
- **Characters retrieved:** the total length of a query's top 10 chunks, averaged over the queries.
- **Recall within 10,000 characters:** a query's ranked chunks are read in order until the next one would pass 10,000 characters, and the query is a hit if one of those is relevant. Each chunk counts its full length, so text shared by two overlapping chunks counts twice. This view does not reward a config for returning larger chunks.

## Configs

| Config | Chunk size | recall@10 | MRR@10 | nDCG@10 | Characters retrieved | Recall within 10,000 characters |
| --- | --- | --- | --- | --- | --- | --- |
| keyword | 1000 | 0.3182 | 0.1308 | 0.1738 | 9,978 | 0.3182 |
| dense, bge-small | 1000 | 0.4545 | 0.1812 | 0.2461 | 9,972 | 0.4545 |
| dense, FLP modernbert | 1000 | 0.5303 | 0.2103 | 0.2863 | 9,976 | 0.5303 |

## Per category

The number after each category is its tuning queries.

### recall@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.3000 | 0.3571 | 0.2857 | 0.3077 | 0.3333 | 0.1250 | 0.5000 |
| dense, bge-small | 0.3000 | 0.2857 | 0.8571 | 0.4615 | 0.3333 | 0.6250 | 0.5000 |
| dense, FLP modernbert | 0.5000 | 0.5714 | 0.5714 | 0.4615 | 0.5000 | 0.5000 | 0.6250 |

### MRR@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.1225 | 0.1399 | 0.0444 | 0.0880 | 0.2000 | 0.1250 | 0.2240 |
| dense, bge-small | 0.0944 | 0.1888 | 0.2667 | 0.1021 | 0.2083 | 0.2847 | 0.2062 |
| dense, FLP modernbert | 0.1917 | 0.2333 | 0.1408 | 0.3173 | 0.1583 | 0.1722 | 0.1573 |

### nDCG@10

| Config | civil-procedure (10) | commercial (14) | constitutional (7) | criminal (13) | labor-employment (6) | regulatory (8) | sentencing-postconviction (8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 0.1605 | 0.1899 | 0.0983 | 0.1399 | 0.2311 | 0.1250 | 0.2894 |
| dense, bge-small | 0.1432 | 0.2117 | 0.4106 | 0.1852 | 0.2384 | 0.3665 | 0.2755 |
| dense, FLP modernbert | 0.2693 | 0.3159 | 0.2406 | 0.3521 | 0.2414 | 0.2433 | 0.2653 |

## Steps

Each step is compared with an earlier one on the same queries. Gained are the queries that are a hit in the step and a miss in the config it is compared with; lost are the reverse. The interval is a paired bootstrap 95% interval of the difference: 10,000 resamples of the queries, seed 0, percentile method. A step whose interval includes zero reads "within noise: the interval includes zero", and no direction is claimed for it.

### Top 10 results (recall@10)

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 14 | 5 | +0.1364 | [+0.0152, +0.2576] | the interval excludes zero |
| dense, FLP modernbert | keyword | 17 | 3 | +0.2121 | [+0.0909, +0.3333] | the interval excludes zero |

### Within 10,000 characters

| Step | Compared with | Gained | Lost | Difference | 95% interval | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | keyword | 14 | 5 | +0.1364 | [+0.0152, +0.2576] | the interval excludes zero |
| dense, FLP modernbert | keyword | 17 | 3 | +0.2121 | [+0.0909, +0.3333] | the interval excludes zero |

## Embeddings

Chunks over the input limit are truncated to it.

| Config | Embedding model | Cache key | Device | Chunks | Chunks over the input limit | Input limit (tokens) |
| --- | --- | --- | --- | --- | --- | --- |
| dense, bge-small | `BAAI/bge-small-en-v1.5` | `66da1a61a53efe31` | mps:0 | 56,603 | 4 | 512 |
| dense, FLP modernbert | `freelawproject/modernbert-embed-base_finetune_512` | `77b9042ecb20db19` | mps:0 | 56,603 | 0 | 8,192 |

## Timing

Measured on the machine that wrote this file. On the same machine, the rows of this table are the only lines of the file that change from one run to the next. Latency is the median over the tuning queries of one search for the top 100 chunks, which is what filling the budget needs (for a dense config it includes embedding the query), not counting the index build.

| Config | Median query latency | Index build time |
| --- | --- | --- |
| keyword | 18.0 ms | 3.6 s (built in this run) |
| dense, bge-small | 12.6 ms | 297 s (recorded when the embeddings were built and cached) |
| dense, FLP modernbert | 14.9 ms | 1,418 s (recorded when the embeddings were built and cached) |
