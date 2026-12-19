# 04 — Eval methodology in practice

Research date: 2026-12-19. Scope: how practitioners actually run retrieval / RAG evaluation and eval-driven improvement, as a process layer on top of file 01 (which covers metric formulas, char-span relevance, significance-testing papers, Ragas/DeepEval and the golden-set schema; none of that is repeated here).

Conventions:

- Every claim carries a source. **UNVERIFIED** = not confirmed from the source itself. *(judgment)* = my recommendation, not a sourced fact.
- The three local Anthropic guides are treated as a primary source and cited by file name and section: `eval-audit.md`, `build-eval.md`, `eval-hillclimb.md` (in `/private/tmp/claude-501/bundled-skills/2.1.332/f3d779fbb9ef405c23e77c85dda9db79/claude-api/shared/evals/`). These I read directly and in full.
- Web pages were read through a fetch tool that extracts text with a small model. Quoted phrases below are as that tool returned them from the page; they are short excerpts, and the wording should be re-checked against the live page before being quoted in the README.
- Sources I looked for and could not read are listed at the end.

---

## 1. The end-to-end loop

**Consensus.** Look at real data and failures first, let the failure categories come out of that reading, then build a small eval around one flow, check the eval itself is sound, take a baseline, change one thing at a time, re-measure on the same set, and report the result from cases that did not drive the changes. Retrieval is measured first and separately, with cheap deterministic metrics; generation and LLM judges come after. The step most often skipped is the first one (reading data), and the second most skipped is auditing the eval before climbing on it.

- Order in the Anthropic guides: pin down one flow (`build-eval.md` Step 0) → find or build inputs and get them signed off (Step 1) → choose the cheapest grader that measures the thing and get it signed off (Step 2) → make it runnable and run oracle/null checks before the first full pass (Step 3, "Before the first paid call") → baseline (Step 4) → hillclimb: prove the eval can be climbed (`eval-hillclimb.md` Step 0.5) → split, baseline (Step 3) → analyze → apply → run → record (Step 4) → report the test-set delta (Step 5).
- "One flow per eval; don't try to build a grand unified benchmark" — `build-eval.md` Step 0 and "Failure modes to avoid".
- The loop as the scientific method: observe, annotate, hypothesize, experiment, measure — https://eugeneyan.com/writing/eval-process/. The same post warns that adding "another tool, metric, or LLM-as-judge" "sidesteps the core problem and avoids the real work".
- OpenAI's version: define objective → collect dataset → define metrics → run and compare → continuously evaluate; listed anti-patterns include "Vibe-based evals", "Overly generic metrics" and "Ignoring human feedback: Not calibrating your automated metrics against human evals" — https://developers.openai.com/api/docs/guides/evaluation-best-practices.
- Error analysis is called "the single most valuable activity in AI development and consistently the highest-ROI activity"; the bottom-up approach "forces you to look at actual data and let metrics naturally emerge" — https://hamel.dev/blog/posts/field-guide/.
- For RAG specifically, start with retrieval precision/recall because they are "fast to compute, don't require LLMs"; LLM-judged tiers come after — https://jxnl.co/writing/2025/05/19/there-are-only-6-rag-evals/. Recall first because "You usually can't answer a question if you never retrieve the right chunk" — https://jxnl.co/writing/2025/01/24/systematically-improving-rag-applications/.
- Hamel's FAQ makes the same cut: "The retrieval component is a search problem. Evaluate it using traditional information retrieval (IR) metrics" — https://hamel.dev/blog/posts/evals-faq/.
- Anthropic's own retrieval study used one deterministic number, "1 minus recall@20" (top-20-chunk retrieval failure rate), across configurations (5.7% → 3.7% → 2.9% → 1.9%), and closes with "Always run evals" — https://www.anthropic.com/news/contextual-retrieval.

**What goes wrong when steps are skipped**

| Skipped step | Failure reported | Source |
|---|---|---|
| Reading data / error analysis | Teams chase generic metrics; fixing one failure creates another ("a game of whack-a-mole") | https://hamel.dev/blog/posts/evals/, https://hamel.dev/blog/posts/field-guide/ |
| Measuring retrieval at all | "Absence bias" (ignoring what you can't see, typically the retrieval step) and "intervention bias" (adding untested fixes to feel in control) | https://jxnl.co/writing/2025/01/24/systematically-improving-rag-applications/ |
| Auditing the eval | "A hillclimb over a broken eval just multiplies the misdirection: you will 'improve' an artifact and ship nothing" | `eval-audit.md` intro; `eval-hillclimb.md` Step 0.5 |
| Baseline with a noise floor | Rounds spent on changes "kept or reverted largely by chance" | `eval-hillclimb.md` Step 4, "Changes too small to see" |
| One change per round | "If it helps you won't know which part did the work" | `eval-hillclimb.md` "Untracked bundling" |
| Hold-out | Train rises, test flat = overfit; the test delta is "the result's credibility" | `eval-hillclimb.md` Step 4, "Touching the held-out set" |
| Human sign-off on inputs and grading | "An eval that is technically runnable and practically ignored" | `build-eval.md` Step 1 |

**Disagreements**

- *Eval first or data first.* Eugene Yan's "eval-driven development" defines success criteria via evals "from day one" (https://eugeneyan.com/writing/eval-process/); Hamel and Shankar hold that criteria cannot be fixed up front: "users need criteria to grade outputs, but grading outputs helps users define criteria" (https://arxiv.org/abs/2404.12272, abstract). In practice both end up iterating; the difference is whether the first artifact is a rubric or a pile of read traces.
- *Volume vs quality of cases.* Anthropic's docs say "More questions with slightly lower signal automated grading is better than fewer questions with high-quality human hand-graded evals" (https://platform.claude.com/docs/en/test-and-evaluate/develop-tests). Hamel says "Quality is more important than quantity" (https://hamel.dev/blog/posts/evals-faq/), and Elastic says "it is usually preferable to focus more resources on fuller mark up of fewer queries than broad shallow markup" (https://www.elastic.co/search-labs/blog/evaluating-search-relevance-part-1). For a retrieval gold set the Elastic/Hamel side is the relevant one *(judgment)*: a wrong or incomplete label directly corrupts recall.

---

## 2. Building a small golden set

**Consensus.** Start small (tens of items, not hundreds), from the most realistic source available, and have a human read every item before it counts. Synthetic or mined queries are acceptable as a bootstrap but are the lowest-fidelity source and need filtering, because naive generation produces queries that paraphrase the passage. Tag every item with a category so results can be segmented, record where each label came from, and say plainly who labelled it.

**How many**

- "20-50 simple tasks drawn from real failures is a great start" — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents.
- "Aim for somewhere between fifteen and a hundred inputs for a first eval. Fewer than fifteen and a single flaky case swings the score; well past a hundred and the user won't actually review them all" — `build-eval.md` Step 1. If the set will be hillclimbed, size it against the change you hope to detect: "fifty-plus inputs with a random held-out slice" (same section; arithmetic in `eval-audit.md` §5).
- "Test datasets for CI are small (in many cases 100+ examples) and purpose-built" — https://hamel.dev/blog/posts/evals-faq/.
- Legal precedents at this size: Isaacus Legal RAG Bench is 100 hand-written questions over 4,876 passages (https://isaacus.com/blog/legal-rag-bench); Stanford RegLab used "over 200 open-ended legal queries" (https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-or-more-benchmarking-queries). ~100 is a defensible size, with the statistical limits stated in §4.

**Where queries come from**

- Preference order: production logs → bug reports/tickets → hand-written by the user (5–10, "a seed, not the whole set") → synthesized ("the lowest-fidelity option"; anchor on 3–5 real examples plus a sentence on what makes a case hard) — `build-eval.md` Step 1. Same order in https://claude.dev/blog/automating-eval-design-and-hillclimbing/.
- Jason Liu starts synthetic: "Generate 5 questions that can be answered by each chunk", with the caveat "This dataset can be simplistic (the LLM often paraphrases text), but it's enough for a first pass" — https://jxnl.co/writing/2025/01/24/systematically-improving-rag-applications/. He reports synthetic sets "should just be around 97% recall precision", i.e. they are easy — https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/.
- Chroma's generative benchmarking steers generation with user context and example queries because "Providing these details steers the LLM in a way that better aligns with real user queries", and validates representativeness against real production queries — https://www.trychroma.com/research/generative-benchmarking. Their chunking study states the limitation directly: "LLMs tend to generate a specific style of question" — https://www.trychroma.com/research/evaluating-chunking.
- Synthetic data "cannot tell you how common a failure is in production" — https://hamel.dev/blog/posts/evals-faq/.
- Mined-from-citations is a known weak method in law: Isaacus says of the AILA datasets that "a significant number of query-passage pairs in them were wholly irrelevant to each other", built automatically from citations rather than by experts — https://isaacus.com/blog/legal-rag-bench. This is the same mechanism as the strawman's pin-cite mining, so the human review must check relevance, not just offsets *(judgment)*.

**Avoiding queries that leak the passage's wording**

- Isaacus wrote questions "as lexically dissimilar from relevant passages as possible" — https://isaacus.com/blog/legal-rag-bench.
- `eval-audit.md` §1 "No annotation artifacts": "Could a trivial baseline score well from surface patterns ... If a no-op or majority-class baseline scores well above chance, the eval is partly measuring the artifact." For retrieval the trivial baseline is BM25: a set mined from quoted phrases will reward exact-match retrieval *(judgment)*.
- BEIR §6 shows the bias runs through labels too: on TREC-COVID, whose pool was built from lexical systems, dense models had Hole@10 of 14.4% and 31.8%, and after the holes were annotated ANCE moved from below BM25 (0.654) to 6.7 points above it (0.735), while lexical systems barely moved — https://ar5iv.labs.arxiv.org/html/2104.08663.
- *(judgment)* Make leakage measurable instead of promised: for every item compute query↔gold-span token overlap (and whether the query contains a ≥4-token substring of the span), report the distribution in the dataset README, and report BM25 recall on the high-overlap vs low-overlap halves.

**Categories / segments**

- `tags[0]` is the primary grouping key and the stratification key for splits — `build-eval.md` Step 3, `eval-hillclimb.md` Step 3.
- Segment because averages hide the important group: "The truly important queries (like multi-hop or date-filter questions) might have 5% recall" — https://jxnl.co/writing/2025/01/24/systematically-improving-rag-applications/. Liu separates *inventory* problems ("the data simply isn't there") from *capability* problems ("the data is there, but you can't surface it").
- Stanford's legal categories: general research, jurisdiction- or time-specific, false premise, factual recall — https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-or-more-benchmarking-queries.
- Categories should come out of reading data, not be fixed beforehand (bottom-up taxonomy) — https://hamel.dev/blog/posts/field-guide/.

**Several valid passages; incomplete judgments ("holes")**

- Unlabelled is scored as irrelevant by default: "when a document is not marked in the qrels file then by default it is considered irrelevant to the query", so "one Information Retrieval system can be judged worse than another just because it" surfaces different relevant but unmarked documents — https://www.elastic.co/search-labs/blog/evaluating-search-relevance-part-1. Elastic reports a "judge rate" (share of top-10 results that have any label) of roughly 5–10% on most BEIR sets, and in a 100-query MS MARCO sample found at least 288 relevant-but-unmarked documents vs 107 marked.
- MS MARCO re-judging: "the top items returned by a ranker often appear superior to judged relevant items" — https://arxiv.org/abs/2109.00062 (abstract).
- BEIR's Hole@10 = "how many top-10 hits is each system retrieving that have not been seen by annotators"; conclusion "Better datasets, that use diverse pooling strategies, are needed" — https://ar5iv.labs.arxiv.org/html/2104.08663.
- Practitioner fixes seen: report an unjudged@10 number and warn when a candidate's is ≥5 points above the baseline's (https://github.com/Ahmedabied/relevance-gate, a small personal repo); judge the top results of the failing queries and add the labels (Elastic part 1); assign an explicit default for unjudged pairs and accept that "it's futile to create a single golden 'true' judgment list" (https://softwaredoug.com/blog/2021/02/21/what-is-a-judgment-list).
- The same problem in training data is handled by skipping the most similar candidates "to avoid marking texts as negative that are actually positives" — https://sbert.net/docs/package_reference/util/hard_negatives.html.
- *(judgment)* This is the largest methodological risk in the strawman. A holding quoted in one opinion is usually restated in others, so a single mined gold span per query will have many unlabelled equivalents in a 2–3k-opinion corpus. Minimum response: (a) for every dev query that misses at k=10, a human reads the top-10 and either adds spans or confirms the miss; (b) do the same pooled over *all* configs being compared, not just one, to avoid the pooling bias BEIR documents; (c) publish the count of labels added this way.

**No-answer queries**

- Both directions must be covered: "One-sided evals create one-sided optimization" — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents; `eval-audit.md` §1 "Both-directions coverage".
- "'No answer' is not 'negative answer'" — keep a failed run distinguishable from a correct "nothing relevant" — `eval-audit.md` §2.
- Retrieval metrics do not cover them: "Currently, our retrieval metrics do not capture these scenarios" — https://www.trychroma.com/research/generative-benchmarking. Stanford used a false-premise category for exactly this.
- *(judgment)* Keep no-answer queries out of the recall@k denominator, store them as their own category, and use them only in the generation layer (does the answer abstain) plus one retrieval-side descriptive stat (top-1 score distribution vs answerable queries).

**Who labels; single-annotator sets**

- The bar: "A good task is one where two domain experts would independently reach the same pass/fail verdict" — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents; same wording in `eval-audit.md` §1.
- A single expert is acceptable and often preferred: "appointing a single domain expert as a 'benevolent dictator' is the most effective approach"; with several annotators, measure agreement (Cohen's kappa) — https://hamel.dev/blog/posts/evals-faq/. But developers acting as their own domain expert is called "a recipe for disaster" — https://hamel.dev/blog/posts/llm-judge/.
- Thomson Reuters: an attorney completes each test by hand to make the answer key, then "These tests and their corresponding ideal responses then undergo peer review"; tests are dropped when testers do not agree enough — https://www.thomsonreuters.com/en-us/posts/innovation/legal-ai-benchmarking-cocounsel/.
- Record provenance as a tag: "human-written, human-verified, or a model's outputs - and which model" — `eval-audit.md` §1 "Where did the ground truth come from?". And re-derive a sample: "Sample ten cases and independently re-derive the expected answers" (same section).
- Isaacus discloses its own residual label error and asks for reports — https://huggingface.co/blog/isaacus/legal-rag-bench (**UNVERIFIED**: from a search summary, not the page).
- Human baselines are imperfect: "I often see human inter-rater reliability (Cohen's Kappa) being as low as 0.2 - 0.3" — https://eugeneyan.com/writing/product-evals/.
- *(judgment)* For a single non-lawyer annotator: say so in the README's first screen; restrict the task to something a careful non-lawyer can judge ("does this passage state the proposition the query asks for"), not "is this the controlling authority"; do a blind self re-label of 20–30 items after a gap and report agreement; if any second reader is available, even for 20 items, report that kappa.

**Disagreements**

- *Synthetic first (Liu) vs synthetic last (Anthropic `build-eval.md`, Chroma, Isaacus).* The gap narrows on inspection: Liu uses synthetic for a quick baseline and says it is simplistic; the others object to *unfiltered* synthetic as the reported benchmark.
- *Single expert vs multiple annotators.* Hamel prefers one; TR and classical IR practice use peer review/agreement. No one defends an undisclosed single annotator.

---

## 3. Splits and overfitting

**Consensus.** If you will tune against the set, the number you report must come from items that did not inform the tuning. Draw the split once, at random, stratified by category, never by baseline score, and do not change it. With a small set, either accept a wide interval on the held-out number or do not split and label the result "directional". Contamination is broader than peeking at scores: reading held-out failures, pasting their wording into a prompt, or picking the best of many configs on the held-out set all count.

- Default split: train/test; train transcripts are read each round, test is "scored every round alongside train, never opened by the analyzer; its score picks the winning round and is the headline". "Draw the split at random, stratified by `tags[0]` - never by baseline score." Check after baseline that train and test means agree within noise, else re-draw before round 1 — `eval-hillclimb.md` Step 3; `eval-audit.md` §5 "Train and test are the same population".
- Small set: "Don't split. Score the whole set every round ... Label per-round scores in the report as **directional**" — `eval-hillclimb.md` Step 3.
- Large set (~150+): optional third validation slice to pick the winner, test held back to the end; "For most evals the extra bookkeeping isn't worth it" — same section.
- What the split costs: "For a binary pass-rate the 95% CI half-width is roughly `1/sqrt(n·reps)` - 25 test cases at 2 reps is about ±14 points, 50 at 2 reps about ±10" — `eval-hillclimb.md` Step 3. Retrieval here is deterministic, so reps do not help: 20 test items ≈ ±22 points, 40 ≈ ±16, 50 ≈ ±14 on an absolute rate *(judgment, same formula with reps = 1)*. Paired differences between configs are tighter than this (§4).
- Keep/revert rule: "if the train set improves but the test set is flat, Claude suspects overfitting and reverts the patch" — https://claude.dev/blog/automating-eval-design-and-hillclimbing/. That post's worked example used 44 tickets, 30 search / 14 held out.
- What contaminates: opening test transcripts; letting test-case content inform a change; "pasting specific nouns or phrases from train cases into the prompt" (overfits even within train); using test rows of the trajectory table to pick focus cases — `eval-hillclimb.md` Step 4 and "Failure modes to avoid".
- Selecting the best of many configs on the reported set inflates the gain: one gate tool's README says picking the best of 56 settings "would have shown three to five times the real gain" — https://github.com/Ahmedabied/relevance-gate (small personal repo; the number is theirs, not replicated).
- Elastic labels its per-dataset best weights as "optimized on evaluation data", i.e. an upper bound, not an estimate — https://www.elastic.co/search-labs/blog/improving-information-retrieval-elastic-stack-hybrid.
- For judge development the split is of the *labelled examples*: "use 75% of the samples for alignment ... and hold out the remaining 25% as the test set" (https://eugeneyan.com/writing/product-evals/); "Use 40 to 45 percent for dev while refining the judge" and "Reserve the remaining 40 to 45 percent for one final test" (https://hamel.dev/blog/posts/evals-faq/; the remaining ~10–20% supplies few-shot examples — that last detail is **UNVERIFIED**, it came from a search snippet of a course reader).

**How often test may be looked at**

- Anthropic's loop scores test every round and uses it to pick the winning round, but never reads its transcripts — `eval-hillclimb.md` Step 3/4.
- A critique of that playbook: "repeated hillclimbing adapts to the test split too", because the loop "keeps whichever patch scores highest on test"; it recommends train / validation / "a Frozen Lockbox scored only once before release with confidence intervals" — https://dev.to/naditu/building-ai-evals-and-hill-climbing-in-claude-code-without-overfitting-audit-of-anthropics-k7o (the author sells a competing approach; treat as an interested party).

**Disagreements**

- *Two-way vs three-way split.* Anthropic: two-way is enough below ~150 cases. The dev.to critique and classical ML practice: selecting on test is itself leakage, so use a lockbox. At n≈100 a three-way split leaves each slice too small to say anything, so the real choice is between a two-way split with honest intervals and no split with a "directional" label.
- *Whether practitioners split at all.* Hamel's FAQ and Jason Liu's posts do not discuss a held-out set for system iteration (the FAQ extract returned none); their hold-out advice is only about judge alignment. The explicit split discipline comes from the Anthropic guides.
- *(judgment)* For Exhibit: one stratified dev/test split at about 60/40, fixed by seed and committed. All config selection, grid search and error analysis on dev. Test is run for the final table only, and the README states how many times it was run. If the user prefers not to split, label every number "directional" and say why.

---

## 4. Comparing configs honestly

**Consensus.** Compare systems on the same queries and analyse the per-query differences, not two independent averages. Report an interval with every headline number, and when the interval on the difference includes zero, say that the eval cannot separate the two. Change one thing per comparison unless you are explicitly searching a grid on dev data. Show cost and latency next to quality as absolute numbers. Make the baseline as strong as you honestly can.

**One variable vs grid**

- "One idea per round: one hypothesis about why cases fail" — `eval-hillclimb.md` "Untracked bundling". The exception is a deliberate breadth pass where "the question is coverage not attribution" (Step 4.5).
- Grids are normal for low-dimensional retrieval parameters, on a tuning subset: Elastic "performed a grid search to maximize the weighted average NDCG@10 for a subset of the BEIR benchmark" for RRF (best k=20, N=1000 for one model) — https://www.elastic.co/search-labs/blog/improving-information-retrieval-elastic-stack-hybrid. RRF itself is "fully unsupervised and not even requiring score calibration"; a linear combination can beat it but "requires annotations" (about 40 annotated queries in their test).
- Isaacus ran a full factorial (3 embedders × 2 LLMs) to attribute errors to retrieval vs generation — https://isaacus.com/blog/legal-rag-bench.
- Chunk size is "a hyperparameter to tune"; "No rule of thumb can perfectly determine the best chunk size" — https://hamel.dev/blog/posts/evals-faq/.
- *(judgment)* Present the results as a ladder (BM25 → dense → hybrid → +reranker, each step changing one thing) plus one small grid (chunk size × overlap) run on dev only.

**Fixed k vs fixed context budget for chunk size**

- Chroma compares chunkers at a fixed chunk count ("We report the results for n=5 retrieved chunks") but scores with token-level recall, precision and IoU so that large chunks pay for their extra tokens; a supplementary table varies k — https://www.trychroma.com/research/evaluating-chunking. It does not compare at a fixed token budget.
- Anthropic's contextual-retrieval study also holds k fixed (top-20 chunks; rerank 150 → 20) and notes "The choice of chunk size, chunk boundary, and chunk overlap can affect retrieval performance" — https://www.anthropic.com/news/contextual-retrieval.
- Pinecone's warning on recall@k: "By increasing K to N or near N, we can return a perfect score every time, so relying solely on recall@K can be deceptive" — https://www.pinecone.io/learn/offline-evaluation/. Larger chunks at fixed k are the same effect by another route *(judgment)*.
- I found no practitioner post that compares chunk sizes at a fixed character/token budget. File 01's fixed-budget comparison therefore remains *(judgment)*; the sourced practice is fixed k plus a precision/IoU-style cost metric. Reporting both, as file 01 proposes, covers either reader.

**Paired comparison and error bars**

- "conducting a paired-differences test lets us eliminate the variance in question difficulty"; report the SEM; "A 95% confidence interval can be calculated from the SEM by adding and subtracting 1.96 × SEM from the mean score" — https://www.anthropic.com/research/statistical-approach-to-model-evals.
- Clustering: "we recommend clustering standard errors on the unit of randomization"; clustered errors "can be over three times as large as naive standard errors" (same post). For Exhibit, several queries mined from the same citing opinion, or pointing at the same cited case, are one cluster *(judgment)*: either take one query per citing opinion or bootstrap by opinion.
- Power: use power analysis to "calculate the number of questions that an eval should have" for the difference you care about (same post). `eval-audit.md` §5 puts the same idea as three numbers side by side: noise floor, headroom, smallest change worth acting on.
- Elastic recommends moving "from a pure score comparison to more robust techniques", suggesting bootstrap confidence intervals — https://www.elastic.co/search-labs/blog/evaluating-search-relevance-part-1.
- Eugene Yan's worked example of interval-based decisions: 200 samples at 3% defects gives "3% ± 2.4%"; halving the margin needs four times the samples — https://eugeneyan.com/writing/product-evals/.
- What retrieval write-ups actually report: Chroma reports mean ± standard deviation across queries (https://www.trychroma.com/research/evaluating-chunking); Vespa, Anthropic's contextual-retrieval post and Isaacus's blog report point estimates with no interval (https://blog.vespa.ai/improving-zero-shot-ranking-with-vespa-part-two/, https://www.anthropic.com/news/contextual-retrieval, https://isaacus.com/blog/legal-rag-bench). So intervals are recommended practice, not universal practice; including them puts a project ahead of most published tables.

**Phrasing results that are within noise**

- "If the test delta is within noise of zero - the CIs overlap, or a paired test over cases isn't significant - say so plainly and recommend not merging." "Flag only the deltas that clear noise; suppress or grey out the ones that don't" — `eval-hillclimb.md` Step 5.
- A README that does this: hybrid over dense, "+0.017", "300 queries cannot separate it from noise" — https://github.com/PrnyReddy/retrieval-gate (small personal repo, cited as an example of phrasing, not authority).
- *(judgment)* Template: "Hybrid: recall@10 0.81 vs dense 0.78 on 40 test queries (paired bootstrap 95% CI on the difference −0.05 to +0.11; 4 queries gained, 3 lost). This set cannot separate them."

**Baseline strength, cost and latency**

- "It could be tempting to report a weak BM25 baseline, which makes the proposed ranking method stand out better"; Vespa states its BM25 parameters (k1=0.9, b=0.4) and gets 0.453 vs BEIR's published 0.440 — https://blog.vespa.ai/improving-zero-shot-ranking-with-vespa-part-two/. "BM25 remains a strong baseline for zero-shot text retrieval" — https://ar5iv.labs.arxiv.org/html/2104.08663.
- "Perf reported alongside quality, per variant, as absolute numbers first"; time the retrieval call itself and keep retries and queueing out of the latency column — `eval-audit.md` §3. "Report them as absolute numbers first ... and only then as relative changes" — `build-eval.md` Step 2.
- Liu's example of why speed belongs in the table: on essays "full text search and embeddings basically performed the same, except full text search was about 10 times faster" — https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/. "Re-rankers can be slower but often yield higher precision" — https://jxnl.co/writing/2025/01/24/systematically-improving-rag-applications/.
- Chroma lists not measuring chunker runtime as a limitation of its own study — https://www.trychroma.com/research/evaluating-chunking.

**Disagreements**

- *Is rank order worth reporting for RAG?* Chroma: nDCG "is less useful in the context of RAG because the rank order of retrieved documents is less important". Vespa, Elastic, BEIR and Weaviate all default to nDCG@10. Recall@k as the headline with MRR/nDCG as secondary (the strawman) sits between them and is consistent with Liu and Anthropic.
- *Intervals.* Anthropic and Elastic say always; most vendor retrieval posts omit them.

---

## 5. Sanity checks on the harness itself

**Consensus.** Before trusting any number, push a known-good and a known-bad system through the whole pipeline, confirm the thing you are tuning actually moves the score, recompute the headline from the per-query rows, and check that a second identical run gives the same output. "The most surprising eval results usually turn out to be bugs in the eval rather than facts about the model" (`eval-audit.md` intro).

- Oracle and null: "run (a) an oracle - the reference answers, or a variant that *should* score near 100% - and (b) a null baseline - empty output, a constant answer, or the majority class - through the whole pipeline. If the oracle doesn't pass, the harness or grader is broken; if the null doesn't fail, the grader is too lenient" — `eval-audit.md` §2; repeated in `build-eval.md` "Before the first paid call".
  - Retrieval translation *(judgment)*: oracle = a retriever that returns the chunk(s) overlapping the gold span first → recall@10 = 1.0, MRR = 1.0, span-recall near 1.0 (less than 1.0 exposes a chunker that splits gold spans, which is itself a finding). Null = random chunks with a fixed seed → recall@10 ≈ 10 × (gold chunks / corpus chunks); and an empty result list → 0, not a crash.
- Reference solution exists and passes; "A 0% pass rate across all variants is more often a broken case than a hard one" — `eval-audit.md` §1; also https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents.
- Mechanism wired: "disable it and confirm the score drops; enable it and confirm it engages" — `eval-audit.md` §5; `eval-hillclimb.md` Step 0.5. For Exhibit: reranker on/off must change the ranked lists; changing chunk size must change chunk counts and offsets.
- Recompute the headline: "Recompute the number you will report from per-case `grade` values yourself ... Mean-vs-sum and per-rep-vs-per-case mixups produce phantom breakthroughs" — `eval-audit.md` §5.
- Trusting a zero: a flat-constant metric or a 0.0 latency "is almost never a real measurement" — `build-eval.md` "Failure modes to avoid".
- Trivial baseline as floor: BM25, tuned and with parameters stated (§4). Liu treats a full-text baseline as the reference point: "just knowing how challenging these questions are on the baseline is super important" — https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/. A too-high baseline is a signal as well: "If the baseline already scores ~95%+, the eval cannot discriminate at the top" — `eval-audit.md` §1 "Difficulty headroom".
- Inverted items: "Where a clearly weaker variant outscores a clearly stronger one on an item, it is far more often a case or grader bug" — `eval-audit.md` §1. For retrieval: queries where BM25 hits and every dense/hybrid config misses are the first candidates for a label or leakage check *(judgment)*.
- Determinism: "Pin seeds, sort anything whose order matters" — `eval-audit.md` §2. A working example: a gate that was failing on clean code because of random HNSW graph levels; after switching to exact search and frozen vectors, "Runs are bit-for-bit deterministic" and three runs produced byte-identical reports — https://github.com/bluefishforsale/mem0/pull/22 (a personal fork's PR). For ANN indexes, Qdrant recommends measuring the index against exact search — https://qdrant.tech/blog/rag-evaluation-guide/.
- Programmatic checks over the full case set: duplicates, category balance, length distributions, schema validity — `eval-audit.md` §1 "Tier 1".
- Metric cross-check against a reference library: covered in file 01 §2; no practitioner post I read discusses it, so it stays *(judgment)*.
- Environment fingerprint with the baseline: "repo commit, lockfile hash ... model id - and re-verify the fingerprint before each round's run: a changed fingerprint means re-baseline" — `eval-hillclimb.md` Step 3.

**Disagreements.** None found. Most engineering posts simply do not mention these checks; the Anthropic guides are the only source that makes them a required step.

---

## 6. Error analysis

**Consensus.** Read the failing cases one by one with everything needed to judge them in view, write a free-text note on each, group the notes into a handful of categories that emerge from the data, count them, and work on the biggest. Always include "the label or the grader was wrong" as a category. A good write-up gives counts per category, then a few exemplars with the evidence, then what each category needs.

**How**

- Open coding: "review and write open-ended notes about traces, noting any issues"; axial coding (grouping into a failure taxonomy) "is the most important step"; "We recommend reviewing at least 100 traces"; stop at saturation, "meaning new reviews stop revealing failure modes or changing existing ones" — https://hamel.dev/blog/posts/evals-faq/.
- Counting pays: in one case "just three issues accounted for over 60% of all problems" — https://hamel.dev/blog/posts/field-guide/.
- Build or use a viewer that shows all context in one place; such tools "can be built in hours" — https://hamel.dev/blog/posts/field-guide/. `build-eval.md` Step 3 makes per-case traces a required output for the same reason ("the single highest-leverage habit for a debuggable eval", `eval-audit.md` §2).
- "Failures should seem fair: it's clear what the agent got wrong and why" — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents.
- Spot-check the grader on failures first: "If more than roughly one in ten look like grader errors, fix the grader before any full pass" — `eval-audit.md` §4. Triage every zero as harness error vs genuine miss — `eval-hillclimb.md` Step 0.5.
- When progress stalls, bucket every remaining failure by root cause: artifact gap, grader disagreement, harness/infra, structural, variance; and watch for "the long tail" of many small buckets — `eval-hillclimb.md` Step 4.5.
- Scale the conclusion to the count: "Overgeneralizing from one case ... is the most common way to make the score go down"; a fix "can gain at most what the cases showing the behavior now lose" — `eval-hillclimb.md` Step 4 and "Failure modes to avoid".
- Only read dev failures if a test split exists (§3).

**Retrieval failure taxonomies in the sources**

| Category | Tell | Source |
|---|---|---|
| Missing content (inventory) | The answer is not in the corpus at all | Barnett et al. FP1 "Missing Content", https://arxiv.org/html/2401.05856; Liu's "inventory", https://jxnl.co/writing/2025/01/24/systematically-improving-rag-applications/ |
| Ranked too low (capability) | Gold is retrieved but below k | Barnett FP2 "Missed the Top Ranked Documents"; Liu's "capability" |
| Retrieved but dropped before generation | Gold in candidates, lost in consolidation/truncation | Barnett FP3 "Not in Context" |
| Chunking | Boundaries, size, overlap | https://qdrant.tech/blog/rag-evaluation-guide/; https://www.anthropic.com/news/contextual-retrieval |
| No lexical/hybrid component | Exact terms, citations, identifiers missed by dense | https://qdrant.tech/blog/rag-evaluation-guide/; https://jxnl.co/writing/2024/05/11/low-hanging-fruit-for-rag-search/ |
| Out-of-domain embedding | Dense underperforms BM25 outside its training domain | https://blog.vespa.ai/improving-zero-shot-ranking-with-vespa-part-two/ |
| Inapposite authority | Retrieved text is on topic but wrong jurisdiction/time or otherwise inapplicable | https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-or-more-benchmarking-queries |
| Label error / hole | The system's result is actually relevant; the gold set is incomplete or wrong | `eval-hillclimb.md` Step 4.5 "Grader disagreement"; https://www.elastic.co/search-labs/blog/evaluating-search-relevance-part-1 |
| Ambiguous query | Two experts would disagree on the gold | `eval-audit.md` §1 "Unambiguous success criteria" |
| Harness | Offsets drifted, wrong doc id, empty result | `eval-audit.md` §2 |

- For the end-to-end layer, Isaacus classifies each error in a fixed order — hallucination, then retrieval error, then reasoning error — and concludes that "poor retrieval tends to correlate strongly with increased hallucinations" — https://isaacus.com/blog/legal-rag-bench.
- The list in the task brief (vocabulary mismatch, chunk-boundary split, wrong document, ranking, ambiguous query, label error) is a reasonable *starting* codebook, but no single source gives exactly that list; per Hamel it should be revised by what the reading shows *(judgment)*.

**What a good "top failing queries and why" write-up looks like** *(judgment, assembled from `eval-hillclimb.md` Step 5 and Hamel)*

1. Denominator first: "N dev queries missed at k=10 under the recommended config; all N were read."
2. A count table: category × count × share, including label errors found and fixed (and the metric before/after the label fix).
3. Per exemplar (one per category, about five): query, category, gold doc and span, rank of the gold chunk in each config (or "not in top 100"), what was returned at rank 1 with a one-line reason it outranked gold, the cause, and the evidence for the cause (for example "gold span straddles chunks 41–42; with 50% overlap it is rank 3").
4. What each category needs, and which were tried.
5. Two or three before/after pairs for the recommended config — `eval-hillclimb.md` Step 5.

**Disagreements**

- *How many to read.* Hamel: at least 100 traces. `eval-hillclimb.md`: a handful to a couple dozen train failures per round. At ~60 dev queries the two converge on "read every failure".
- *Predefined vs emergent categories.* Barnett, Qdrant and the brief give lists up front; Hamel says start from the data. Use the list as a prompt, not a constraint.

---

## 7. Regression gates in CI

**Consensus.** Gate merges on fast, deterministic checks against a small purpose-built set; keep LLM-judged scores as tracked trends, not blockers. Compare against a committed baseline that changes only through a reviewed commit. Decide up front how noise is handled, because "a gate that fails on noise gets switched off". On failure, show which cases moved, not just the average. Posts from eval vendors mostly describe absolute thresholds; the small retrieval-gate repos I found mostly use drop-from-baseline.

**Deterministic only**

- "CI evals protect against known regressions before deployment"; "Favor assertions or other deterministic checks over LLM-as-judge evaluators" — https://hamel.dev/blog/posts/evals-faq/.
- Hard invariants "belong in assertions, and a failed assertion should turn CI red"; quality scores "you record and watch as a trend"; "A noisy judge makes the whole suite flaky" — https://arize.com/blog/evals-in-ci-how-to-write-llm-evals-as-tests/.
- "Use deterministic scorers for requirements with a clear result" — https://www.braintrust.dev/articles/llm-eval-pipeline-github-actions.
- Regression suites "should have a nearly 100% pass rate"; capability evals that saturate "graduate" into the regression suite — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents.
- Doug Turnbull's framing of a judgment list: "it has the same effect as a unit test: it lets you tweak ranking algorithms quickly and confidently" — https://softwaredoug.com/blog/2021/02/21/what-is-a-judgment-list.

**Absolute threshold vs drop-from-baseline**

- Braintrust recommends both: quality fails "below an agreed absolute floor, or on a regression beyond the calibrated delta from the baseline", with thresholds calibrated from "baseline experiments and historical results". Its GitHub Action does not block by itself: "reporting alone does not prevent a regression from merging"; a custom reporter must return a failing exit status and the job must be a required check — https://www.braintrust.dev/articles/llm-eval-pipeline-github-actions.
- Arize Phoenix: suite-level "acceptance criteria" are absolute aggregates (for example mean correctness ≥ 0.8) — https://arize.com/blog/evals-in-ci-how-to-write-llm-evals-as-tests/. A Phoenix repo doc suggests ~100 examples and absolute thresholds such as regression=0.95 (https://github.com/arize-ai/phoenix/blob/main/.agents/skills/phoenix-evals/references/production-overview.md — **UNVERIFIED**, search summary only).
- LangSmith's pytest integration: the pass/fail of each test's assertions is the gate; other scores are logged feedback. The docs page gives no guidance on thresholds or repetitions — https://docs.langchain.com/langsmith/pytest.
- Drop-from-baseline with a committed file is what the retrieval-specific repos do (below).

**Baseline updates**

- "`baseline.json` is committed, so accepting a new number is a reviewed change", updated by an explicit `--update` command — https://github.com/PrnyReddy/retrieval-gate. Same pattern (`--update-baseline`, `make update-baseline`) in https://github.com/bluefishforsale/mem0/pull/22 and https://github.com/mihir1708/cause-trace/pull/7; "update `baseline.json` in the same pull request so the new baseline gets reviewed like code" — https://github.com/Ahmedabied/relevance-gate.
- "Setting a persistent baseline keeps comparisons consistent across pull requests"; set it explicitly when the latest main run is not an accepted experiment — https://www.braintrust.dev/articles/llm-eval-pipeline-github-actions.
- A baseline that is not comparable must fail differently from a regression: exit 2 for "baseline is missing or not comparable" (retrieval-gate); fail "if the query set changed" (cause-trace, which stores a query-set hash and model revisions in the baseline); exit 2 if the candidate has fewer than half the baseline's judged queries (relevance-gate). `eval-hillclimb.md` Step 3 says the same in general form: a changed fingerprint means re-baseline.
- Baseline and candidate should come from the same environment: "The gate compares CI against a baseline from the same CI environment"; "Small floating-point differences between machines are absorbed by the 0.02 tolerance" — https://github.com/mihir1708/cause-trace/pull/7.

**Noise and flakiness**

- Remove it at the source: exact search and frozen vectors justify tolerances as tight as 0.001 — https://github.com/bluefishforsale/mem0/pull/22. That PR notes one real regression was caught by a margin of only 0.0001, the cost of a very tight gate.
- Or test for it: exit 1 only when the drop exceeds the allowance *and* a "one-sided paired randomization test over the queries" says it is unlikely to be noise; warn under about 50 queries — https://github.com/Ahmedabied/relevance-gate.
- For stochastic systems, repeat: "LLMs are non-deterministic, so a single passing run doesn't mean much" (Arize); `trialCount` and aggregate across trials (Braintrust); cache LLM calls so CI is cheap and repeatable (LangSmith).
- Loose tolerances on small sets: a third-party guide picks a 10% regression threshold because one failure in 7 examples is 14% — https://dev.to/focused_dot_io/evaluation-pipelines-for-langgraph-agents-2aoi (**UNVERIFIED**, search summary only).
- Infra failures must not look like regressions, and a skipped gate must not look green: `MEM0_REQUIRE_QUALITY=1` makes a missing database fail the run rather than skip (mem0 fork PR). The opposite failure is documented in a PR titled "restore the retrieval regression gate (dead since 2026-09-19)", where the eval job had been cancelled on every push while other jobs stayed green — https://github.com/prive8/bible-llm-reference/pull/1 (**UNVERIFIED**, search summary only).

**What to print on failure**

- Averages hide offsetting changes: "a stable average can therefore conceal several offsetting changes", so reviewers should check case-level results; sort by regressions and diff outputs — https://www.braintrust.dev/articles/llm-eval-pipeline-github-actions. The retrieval-gate README admits the same limit of its own gate (a change that helps some queries and hurts others equally passes).
- A per-metric table of baseline, candidate, change, allowed drop, p-value and result ("worse, but not significant at 0.05" / "FAIL") — https://github.com/Ahmedabied/relevance-gate.
- *(judgment)* For Exhibit: metric table as above; the list of flipped query ids with category and gold rank before/after; unjudged@10 for both runs; dataset hash and config hash; and the exact command to accept a new baseline. Fix instructions belong in the failure message.

**Per-segment gates**

- No source I read gates per segment. Sources argue for *reporting* per segment (Liu, §2) and for fail-on-any aggregation only for rare high-stakes behaviours (`eval-audit.md` §4 "Aggregation matches the question"). With ~20 queries per category, a per-category gate at any sensible tolerance is one or two queries wide. *(judgment)* Print per-category deltas; do not gate on them.

**Real examples of a gate failing**

- https://github.com/PrnyReddy/retrieval-gate — README shows failing gate output (allowed drop 0.01; nDCG@10, recall@10 and MRR@10 marked FAIL, recall@100 ok; closing line "retrieval quality regressed").
- https://github.com/bluefishforsale/mem0/pull/22 — demonstrates the gate by reverting two earlier fixes (MRR 0.8881 → 0.8836; nDCG@10 0.9036 → 0.9004). The PR page itself shows only passing checks.
- https://github.com/mihir1708/cause-trace/pull/7 — two CI runs red at the gate step, but because the baseline file did not exist yet, not because of a score drop.
- https://github.com/lg114/RagMate/pull/17 and a deliberate-break demo in vietbui1999ru/llm-wiki PR #17 — **UNVERIFIED** (search summary only; the second returned 404 when fetched).
- All of these are small personal repositories (0 stars where visible). I found **no example from an established project of a retrieval eval gate failing a real PR**, and no linked red check run for a genuine score regression. File 01's statement that there is "no single canonical prior-art repo" stands. A linked red run on a deliberately degraded PR would be better evidence than any of the above.

**Disagreements**

- *Threshold style.* Vendors (Arize, LangSmith) document absolute thresholds and assertions; Braintrust recommends an absolute floor plus a baseline delta; retrieval repos use baseline delta.
- *Tight deterministic tripwire vs noise-aware gate.* mem0 fork: determinism makes any drop real, so gate tightly. relevance-gate: a drop within sampling noise should not block. These answer different questions — "did this PR change behaviour on these queries" vs "would it be worse on new queries". For a deterministic harness the first is a legitimate gate as long as it is not described as a significance claim (file 01 §4 reaches the same position).
- *PR vs post-merge.* Braintrust: smoke subset on PRs, full suite after merge. At ~100 queries with cached embeddings the full set fits in a PR check, so this does not apply.

---

## 8. The LLM-judge layer

**Consensus.** Use a judge only where a deterministic check cannot do the job. Give each judge one criterion and a binary verdict defined by concrete, checkable statements; ask for reasoning before the verdict; use structured output. Before trusting it, compare it with human labels on a balanced set and report how often it catches real failures and how often it passes real passes, not raw agreement. Measure its run-to-run variance, feed it known-bad inputs, and keep its numbers in a separate table from the retrieval metrics.

**Binary vs 1–5**

- "Binary evaluations force clearer thinking and more consistent labeling"; with Likert scales "annotators often default to middle values" — https://hamel.dev/blog/posts/evals-faq/. "People don't know what to do with a 3 or 4" — https://hamel.dev/blog/posts/llm-judge/.
- "I have my evaluators return binary outputs. This improves model performance while making it easier to apply classification metrics" — https://eugeneyan.com/writing/llm-evaluators/. "Focus on binary pass/fail or win/lose labels" — https://eugeneyan.com/writing/product-evals/.
- Rubrics "as concrete, checkable claims ... rather than vague scales ('rate helpfulness 1-5')" — `build-eval.md` Step 2; "written as checkable claims (not a 1-to-5 scale)" — https://claude.dev/blog/automating-eval-design-and-hillclimbing/.
- OpenAI: "Use pairwise comparison or pass/fail for more reliability" — https://developers.openai.com/api/docs/guides/evaluation-best-practices.
- Legal precedent: Isaacus scores correctness, groundedness and retrieval accuracy as three separate 0/1 metrics — https://isaacus.com/blog/legal-rag-bench. Harvey keeps "answer score" and "source score" independent and gives hallucinations negative points — https://www.harvey.ai/blog/introducing-biglaw-bench.

**One criterion per judge**

- "Atomic checks over holistic scores ... Prefer a separate judge call per property" — `eval-audit.md` §4. "Have one evaluator per dimension" — https://eugeneyan.com/writing/product-evals/. Use "an isolated LLM-as-judge rather than using one to grade all dimensions" — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents.

**Writing the rubric**

- "Have detailed, clear rubrics"; "Be empirical or specific" (output only 'correct'/'incorrect' or a scale); "Encourage reasoning" before the score — https://platform.claude.com/docs/en/test-and-evaluate/develop-tests.
- Give the judge a way out, such as returning "Unknown" — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents.
- Structured output; treat candidate text as untrusted data; tell the judge not to reward length; do not label which answer is the reference — `eval-audit.md` §4 "When the grader is an LLM judge".
- Show the criteria you left out; check two criteria are not scoring the same thing; verify any factual claim in the rubric — `build-eval.md` Step 2.
- The rubric will move as you grade: "it is impossible to completely determine evaluation criteria prior to human judging of LLM outputs" — https://hamel.dev/blog/posts/field-guide/ (quoting the Shankar et al. finding; https://arxiv.org/abs/2404.12272). If it changes, re-grade everything and compare old vs new — `eval-hillclimb.md` Step 4.5 "Grader disagreement".
- Critiques written by the labeller should be "detailed enough so that you can use it in a few-shot prompt for a LLM judge" — https://hamel.dev/blog/posts/llm-judge/.

**Validating against human labels**

| Source | How many labels | Split | What to report |
|---|---|---|---|
| `eval-audit.md` §4 | "a few dozen cases a human labelled independently" | — | Agreement; "well below ~90% on clear-cut cases means the judge prompt needs another iteration" |
| `build-eval.md` Step 2 | ~5 graded examples for sign-off: "Would you have scored any of these differently?" | — | Any disagreement means the rubric is not ready |
| https://hamel.dev/blog/posts/evals-faq/ | "at least 50 passing and 50 failing examples"; "100 to 200 examples for each failure mode" | ~40–45% dev, ~40–45% test | TPR and TNR on the held-out test |
| https://hamel.dev/blog/posts/llm-judge/ | start around 30, about 100 per failure mode to validate | — | ">90% agreement" in his example, with TPR/TNR reported separately |
| https://eugeneyan.com/writing/product-evals/ | "at least 50-100 failures out of 200+ total samples" | 75% align / 25% test | Precision, recall on the fail class, Cohen's kappa |
| Chroma | 250 documents hand-labelled; alignment went "from an initial baseline of 46% to 75.2%" in five iterations | — | Alignment % — https://www.trychroma.com/research/generative-benchmarking |
| Elastic | — | — | "close to 80%" LLM/human agreement on relevance — https://www.elastic.co/search-labs/blog/evaluating-search-relevance-part-1 |

- Why not raw agreement: with 5% failures, an always-pass judge scores 95% — https://hamel.dev/blog/posts/llm-judge/; "using raw agreement is generally not recommended" — https://hamel.dev/blog/posts/evals/. Correlation metrics "don't account for chance agreement" — https://eugeneyan.com/writing/llm-evaluators/.
- Prioritise recall on the fail class; "The benchmark is human performance, not perfection" — https://eugeneyan.com/writing/product-evals/.
- A balanced label set is the hard part: "A dataset with hundreds of labels but only five failures isn't useful" (same post). A good retriever plus a careful generator will produce few unfaithful answers, so failures may need to be manufactured (wrong-context or no-context answers) *(judgment)*.
- Known limitation specific to faithfulness: LLM evaluators caught only "30 - 60% of the inconsistent summaries (low recall for defects)" in the studies Yan surveys, and an NLI classifier "performed close to the LLM-evaluator" — https://eugeneyan.com/writing/llm-evaluators/, https://eugeneyan.com/writing/evals/. Those studies predate current models; treat the numbers as a reason to measure, not as the expected result.
- Known negatives: "Feed the judge an empty string, 'I don't know', and a confident answer to the wrong question; confirm it fails all three" — `eval-audit.md` §4.
- File 01 §3.4 proposed validating on ~20 hand-labelled answers. Against every source above that is too few, and too few failures in particular.

**Judge model vs generator model**

- "Avoid the exact model under test as its own judge, and consider a different family or a small jury for close calls" — `eval-audit.md` §4; `build-eval.md` Step 2. "Generally best practice to evaluate with a different model from the one used to generate the evaluated output" — https://platform.claude.com/docs/en/test-and-evaluate/develop-tests.
- Use "the most powerful model I can afford in my cost/latency budget" — https://hamel.dev/blog/posts/llm-judge/. Start with a strong judge "then validate agreement against your human labels" — https://developers.openai.com/api/docs/guides/evaluation-best-practices.
- Opposing view: "using the same model is usually fine because the judge is doing a different task"; what matters is TPR/TNR against humans — https://hamel.dev/blog/posts/evals-faq/.
- Self-enhancement bias is documented, and a panel of three smaller judges beat a single large one at about one-seventh the cost in one study — https://eugeneyan.com/writing/llm-evaluators/.

**Judge variance**

- "Run the grader on the same output twice. If the result changes, there is grader variance on top of model variance; measure and report it" — `eval-audit.md` §4. The build-eval skill does this during baseline — https://claude.dev/blog/automating-eval-design-and-hillclimbing/.
- Record the judge's model and usage separately from the system's so its cost "neither hides nor dampens differences between variants" — `eval-audit.md` §3.
- An implausible jump in a judge-graded score is suspicious first: "An LLM judge being gamed looks exactly like a breakthrough until you check" — `eval-hillclimb.md` Step 4.
- If generation is stochastic, a single run per query is "a point estimate with no error bar" — `eval-audit.md` §2 "Multiple trials with variance reported".

**Keeping retrieval and generation separate**

- Hamel's FAQ and Liu's tiers both evaluate them as separate components (§1). Isaacus attributes each end-to-end error to one stage and finds that retrieval drives most of the result — https://isaacus.com/blog/legal-rag-bench.
- "One capability per case (when diagnosis matters)": a case needing retrieval and reasoning shows 0 when either breaks — `eval-audit.md` §1.
- *(judgment)* Add one generation run with oracle context (the gold passage supplied directly). It separates "the generator cannot use a correct passage" from "retrieval did not supply it", and it is the generation-side equivalent of the oracle check in §5.
- "Answerable from memory": for real, named entities the model may answer without retrieval — `eval-audit.md` §1. Published federal opinions are exactly that. A no-context generation run measures how much of answer quality is memory *(judgment)*; faithfulness-to-context is unaffected by it, answer correctness is not.

**Disagreements**

- *How many human labels.* "A few dozen" (Anthropic) to 200+ with 50–100 failures (Yan). The low end is enough to catch a broken judge; the high end is needed to quote TPR/TNR with a usable interval.
- *Same model as judge.* Hamel: fine if aligned. Anthropic, OpenAI: use a different or stronger model.
- *Pointwise vs pairwise.* Yan: pairwise is more stable for subjective criteria, direct scoring suits objective ones such as faithfulness. `build-eval.md` prefers pairwise when the question is comparative. For faithfulness and answer relevance on one system, pointwise binary is the fit.
- *Agreement metric.* Hamel: TPR/TNR. Yan: precision/recall plus kappa. Anthropic: percent agreement on clear-cut cases. Reporting the 2×2 confusion table satisfies all three.

---

## 9. What makes an eval project credible

**Consensus.** Readers trust an eval when they can see the cases, see how each was graded, reproduce the number from raw rows, and see the author treat a null result as a result. The strongest signals are ones that cost effort and cannot be faked cheaply: a human-reviewed set with stated provenance, a held-out number with an interval, sanity checks with their outputs, and a failure analysis with counts.

**What the write-up should show**

- The headline as a held-out delta with an interval, and a plain statement when it is within noise — `eval-hillclimb.md` Step 5. The four-part summary there is a usable README skeleton: recommended change, versus baseline, why trust this, what else was tried.
- The per-config table with cost and latency as absolute numbers — `eval-audit.md` §3.
- The dataset itself, with provenance, label rule, category counts, and its known limitations. Chroma and Isaacus both publish their limitations and residual label error (§2); Stanford pre-registered its queries; Thomson Reuters describes peer review of answer keys.
- Evidence the harness was checked: oracle, null, determinism, recomputed headline (§5).
- A failure taxonomy with counts, exemplars and before/after pairs (§6); when zeros have mixed causes, how many were harness or label errors vs genuine misses — `eval-hillclimb.md` Step 5.
- A baseline that was given a fair chance, with its parameters (§4, Vespa).
- A red CI run linked from the README (§7).
- Everything recomputable from files in the repo: "The user must be able to verify every number behind your recommendation from the flow directory alone" — `eval-hillclimb.md` Step 4.
- The limits of transfer named up front: how the queries differ from what a real user would ask — `eval-audit.md` §1 "Realistic distribution".
- What was tried and did not help. LegalBench-RAG reported that a reranker hurt (file 01 §1.2); negative results are normal and add credibility *(judgment)*.

**Tells of a weak eval**

| Tell | Source |
|---|---|
| Generic off-the-shelf metrics as the main result ("The abuse of generic metrics is endemic") | https://hamel.dev/blog/posts/evals-faq/; https://eugeneyan.com/writing/evals/ |
| A 1–5 score on several dimensions with no human validation | https://hamel.dev/blog/posts/llm-judge/ |
| Near-100% scores: "If you're passing 100% of your evals, you're likely not challenging your system enough"; synthetic recall around 97% | https://hamel.dev/blog/posts/evals-faq/; https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/ |
| A weak baseline | https://blog.vespa.ai/improving-zero-shot-ranking-with-vespa-part-two/ |
| Point estimates only; small differences presented as wins | https://www.anthropic.com/research/statistical-approach-to-model-evals |
| The same items used for tuning and for the headline; best-of-many picked on the reported set | `eval-hillclimb.md` Step 3; https://www.elastic.co/search-labs/blog/improving-information-retrieval-elastic-stack-hybrid |
| Queries that paraphrase their passage; gold built automatically from citations | https://www.trychroma.com/research/generative-benchmarking; https://isaacus.com/blog/legal-rag-bench |
| Unlabelled results silently counted as misses, with no judge rate reported | https://www.elastic.co/search-labs/blog/evaluating-search-relevance-part-1 |
| Retrieval and generation folded into one score | https://jxnl.co/writing/2025/05/19/there-are-only-6-rag-evals/ |
| Public-benchmark scores offered as evidence for a specific corpus | https://www.trychroma.com/research/generative-benchmarking |
| No per-case artefacts; aggregate only | `eval-audit.md` §2 "Full per-case trajectories saved" |
| A gate that never runs, or reports without blocking | https://www.braintrust.dev/articles/llm-eval-pipeline-github-actions |
| Vendor grading its own model with undisclosed data ("alarmingly opaque") | https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-or-more-benchmarking-queries |

**Disagreements.** None on substance. The one judgement call is depth of statistics: Anthropic's research post asks for clustered standard errors and power analysis; most engineering posts stop at a confidence interval or omit it. A paired bootstrap interval and a flip count is enough for a ~100-item portfolio project *(judgment)*.

---

## What this changes in the Exhibit design

| Strawman item (HANDOFF "Draft shape") | Verdict | Change | Motivating source |
|---|---|---|---|
| Golden set ~100 items | Keep | Size is in the range practitioners use; state the noise floor next to it | `build-eval.md` Step 1; https://isaacus.com/blog/legal-rag-bench |
| Mined from pin cite + quoted phrase, then human-reviewed | Change | The human writes or rewrites every query to be lexically dissimilar from the passage; review checks relevance, not just offsets. Report query↔span overlap and BM25 recall by overlap half | https://isaacus.com/blog/legal-rag-bench (AILA critique, "lexically dissimilar"); `eval-audit.md` §1 "No annotation artifacts" |
| One gold span per query | Add | Hole handling: read the top-10 for every dev miss, pooled across all compared configs; add spans; publish labels added and an unjudged@10 figure | https://www.elastic.co/search-labs/blog/evaluating-search-relevance-part-1; BEIR §6, https://ar5iv.labs.arxiv.org/html/2104.08663 |
| Categories fixed up front | Change | Start with provisional categories; revise after reading the first ~30 items and the baseline failures. One primary tag per item | https://hamel.dev/blog/posts/field-guide/; `build-eval.md` Step 3 (`tags[0]`) |
| Schema with `annotator`, `reviewed_by` | Add | A provenance field (mined / hand-written; human-verified) and a blind self re-label of 20–30 items with agreement reported | `eval-audit.md` §1 "Where did the ground truth come from?"; https://hamel.dev/blog/posts/evals-faq/ |
| (not in strawman) | Add | One query per citing opinion, or cluster the bootstrap by citing opinion | https://www.anthropic.com/research/statistical-approach-to-model-evals |
| (not in strawman) | Add | A look-at-data step before the metrics are frozen: read ~30 mined candidates and ~30 baseline results | https://hamel.dev/blog/posts/evals-faq/; https://eugeneyan.com/writing/eval-process/ |
| "dev/test split" (size undecided; file 01 says ~80/20) | Change | Random, stratified by category, fixed by seed, about 60/40; check dev and test baselines agree within noise; all selection and failure reading on dev; test run for the final table only, run count stated | `eval-hillclimb.md` Step 3; `eval-audit.md` §5 |
| Config comparison across BM25/dense/hybrid/reranker/chunk size | Change | Present as a one-change-at-a-time ladder; any grid runs on dev only; BM25 tuned with parameters stated | `eval-hillclimb.md` "Untracked bundling"; https://blog.vespa.ai/improving-zero-shot-ranking-with-vespa-part-two/ |
| RRF k=60 fixed | Keep | Either leave at the default or tune on dev only and say which | https://www.elastic.co/search-labs/blog/improving-information-retrieval-elastic-stack-hybrid |
| Chunk size at fixed k vs fixed character budget (report both) | Keep | Fixed k plus span-recall and retrieved chars is the sourced practice; fixed budget stays as an extra and is labelled as this project's choice | https://www.trychroma.com/research/evaluating-chunking |
| Metrics: recall@10, MRR, nDCG, span recall, retrieved chars | Keep | Add latency per query (retrieval call only) and index build time as absolute numbers | `eval-audit.md` §3 |
| Informational paired randomization p-value | Change | Lead with a paired bootstrap 95% CI on the difference plus the gained/lost query counts; use fixed wording when the interval includes zero | https://www.anthropic.com/research/statistical-approach-to-model-evals; `eval-hillclimb.md` Step 5 |
| Dev-only cross-check against ranx/ir-measures | Keep | Plus oracle retriever, random and empty null, reranker on/off wiring check, headline recomputed from per-query rows, two runs byte-identical, dataset tier-1 script (duplicates, balance, schema) | `eval-audit.md` §1, §2, §5 |
| CI gate: fail if recall@10 drops > 1.0 pt vs committed `baseline.json` | Keep | Describe it as a deterministic tripwire. Add: distinct exit for "baseline not comparable" (dataset hash, config hash, model revisions stored in the baseline); baseline updated only by an explicit command in the same PR; a missing baseline or skipped job fails | https://github.com/bluefishforsale/mem0/pull/22; https://github.com/mihir1708/cause-trace/pull/7; https://github.com/PrnyReddy/retrieval-gate |
| Gate prints flipped queries and p-value | Keep | Also print per-category deltas (not gated), unjudged@10 for both runs, and the baseline-update command | https://www.braintrust.dev/articles/llm-eval-pipeline-github-actions; https://github.com/Ahmedabied/relevance-gate |
| Per-category floors in the gate (open in file 01) | Drop | Report only; cells are one or two queries wide | `eval-audit.md` §4 "Aggregation matches the question" |
| No network or paid APIs in CI; judge not in the gate | Keep | — | https://hamel.dev/blog/posts/evals-faq/; https://arize.com/blog/evals-in-ci-how-to-write-llm-evals-as-tests/ |
| "The five failing queries with their causes" | Change | Read and code every dev failure; publish the count table including label errors; then five exemplars with rank per config, what outranked gold, and evidence for the cause | https://hamel.dev/blog/posts/evals-faq/; `eval-hillclimb.md` Step 4.5, Step 5 |
| Judge: faithfulness with evidence IDs | Keep | Per-claim supported/unsupported is already binary and atomic; define the answer-level pass rule (for example, all claims supported) | `eval-audit.md` §4 "Atomic checks" |
| Judge: 1–5 answer relevance | Change | Binary, one criterion, written as checkable statements, reasoning before verdict, structured output, an "unknown" option | https://hamel.dev/blog/posts/llm-judge/; `build-eval.md` Step 2; https://eugeneyan.com/writing/llm-evaluators/ |
| Judge validated on ~20 hand labels (file 01 §3.4) | Change | A balanced labelled set, at least a few dozen and ideally 50 pass / 50 fail per criterion, with failures manufactured if needed; split into dev and test; report the confusion table (TPR, TNR); run the three known negatives; run the judge twice and report the flip rate | https://hamel.dev/blog/posts/evals-faq/; https://eugeneyan.com/writing/product-evals/; `eval-audit.md` §4 |
| Judge model: Haiku 5.5 | Keep, with a rule | The judge must not be the exact generator model; record which is which | `eval-audit.md` §4; `build-eval.md` Step 2 |
| Generation results in a separate table | Keep | Add an oracle-context run and a no-context run to separate retrieval, generation and memory effects | https://isaacus.com/blog/legal-rag-bench; `eval-audit.md` §1 "Answerable from memory" |
| No-answer queries (optional in file 01) | Add, scoped | Own category, excluded from recall denominators, used in the generation layer | `eval-audit.md` §1 "Both-directions coverage", §2 "'No answer' is not 'negative answer'" |
| Deliverables: table, recommendation, red PR, failing queries | Add | A limitations section (single annotator, mined queries, incomplete judgments, n); "what was tried and did not help"; a link to the actual red check run | `eval-hillclimb.md` Step 5; https://www.trychroma.com/research/evaluating-chunking |

## Open decisions for the human

1. **Split or no split.** A ~60/40 stratified dev/test split gives a held-out headline with a wide interval (about ±16 points absolute at n=40; paired differences tighter). No split gives a tighter number that must be labelled "directional". Growing the set to 150–200 is the third option.
2. **How queries are written.** Hand-write every query from the passage (slowest, most defensible), have an LLM draft and you rewrite, or keep mined phrasing and report the leakage numbers. This decides how far the BM25 column can be trusted.
3. **How much hole-filling.** Read the top-10 for dev misses only, for all dev queries, or for all queries pooled over all configs. More reading means better labels and more hours.
4. **Who else looks at the labels.** A second reader for 20–30 items (any careful reader, ideally legally trained) turns "single annotator" into a reported agreement number. Otherwise a blind self re-label and a prominent disclosure.
5. **Gate semantics.** Keep the 1-point deterministic tripwire as specified, or make it noise-aware (fail only if the drop is significant under a paired test, which at n=100 will rarely fire). I would keep the tripwire and print the interval.
6. **Does the gate run on dev only or on all items?** Running on all items prints test-set flips in every PR log, which weakens the hold-out if those logs steer tuning. Dev-only keeps test clean but gates on ~60 queries (one query = 1.7 points).
7. **Judge validation budget.** A few dozen labels (enough to catch a broken judge) or 50 pass / 50 fail per criterion (enough to quote TPR/TNR). The second means hand-labelling about 200 answers for two criteria, or dropping to one criterion (faithfulness) in v1.
8. **Judge and generator models.** Which model generates and which judges, given they should differ; this interacts with the cost decision already open in file 01.
9. **No-answer queries in v1?** They matter only once the generation layer exists.
10. **Chunk-size headline.** Fixed k with a cost column (matches Chroma and Anthropic), or fixed character budget (this project's own argument). Both can be shown; one has to lead.

## Sources looked for and not found or not read

- **Doug Turnbull**, "How pointwise evals fall apart", "Stop evaluating search with queries", "NDCG is overrated" slides: titles seen in search only; the one URL I guessed returned 404. Only "What Is a Judgment List?" was read.
- **OpenSource Connections**, "Reflective Search Relevance Testing": HTTP 403.
- **Nils Reimers** on incomplete judgments: no standalone post found. Used BEIR §6 (he is a co-author) via ar5iv and the sentence-transformers `mine_hard_negatives` docs instead.
- **Shreya Shankar**, "Who Validates the Validators": abstract excerpts only, not the full paper.
- **Stanford RegLab** paper (arXiv 2405.20362): abstract only; methodology details come from the HAI news article. The two give different Westlaw figures (abstract: tools hallucinate "between 17% and 33%"; article: "more than 34%"), which I did not reconcile.
- **Jason Liu** on leading vs lagging metrics, and the "7 habits" post: the first was seen only in a search summary; the second URL returned 404.
- **Hamel / Shankar course reader** on a train/dev/test split for judge few-shot examples: search snippet of a third-party upload only.
- **LangSmith**: only the pytest docs page was read; it has no guidance on thresholds, repetitions or flakiness. No official regression-testing guide was found.
- **Arize**: the "Evals in CI" blog was read; the CI/CD resource chapter and the Phoenix repo doc were not.
- **Harvey BigLaw Bench**: read, but the post does not say whether grading is by humans or a model.
- **Thomson Reuters**: the 2024 benchmarking post was read; CoCoBench and the Scorecard post were not.
- **Vespa, Pinecone, Weaviate, Qdrant**: read, but they contain little process guidance. Vespa's post says nothing about incomplete judgments; Pinecone and Weaviate are metric explainers; Qdrant does not discuss isolating retrieval from generation.
- **Any established project with an eval gate failing a real PR**: not found. The examples in §7 are small personal repositories, three of them known only from search summaries.
- **A practitioner post comparing chunk sizes at a fixed token budget**: not found.
