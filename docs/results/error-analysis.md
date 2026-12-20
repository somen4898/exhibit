# Error analysis of the recommended config

Written by `exhibit error-analysis`. Do not edit it by hand: run the command again.

The recommended config (chunk_size 1000, retrieval dense, chunk_overlap 0.15, embedding_model freelawproject/modernbert-embed-base_finetune_512, reranker BAAI/bge-reranker-v2-m3) fails **11 of the 66 tuning-split queries** of golden set v3: none of its top 10 chunks is relevant to any of the query's gold spans. This file says why, one cause per failure. The held-out split is not looked at here.

**What is computed and what is recorded.** The failures, the ranks, the other facts, the label the rule gives, the tables and the choice of the five write-ups are computed by the command from the cached embeddings and reranker scores, and come out the same on every run. The cause labels and their justifications are recorded in `golden/error_labels.jsonl`, and the section "Reading the counts" is recorded in `golden/error_notes.md`. Every label was given by a model, not a person: a first pass by `claude-fable-5-2`, then a separate pass by the reviewer `claude-opus-5-5` in a fresh context that saw the query, the gold spans, the retrieved chunks, the facts and the definitions, and not the first label. [`error-listing.md`](error-listing.md) is exactly what both read.

## Counts per cause

A failure gets the first cause in this order that applies. The first cause is a judgment; the other five follow from the computed facts.

| Cause | Failures | Definition |
| --- | --- | --- |
| golden-set error | 3 | The fault is in the golden set, not the search: the passage at the gold span does not answer the query, or a chunk in the top 10 answers the query and is not recorded as a gold span (a hole that hole filling missed), or the query is too generic to have one answer. |
| gold span split across chunks | 0 | No chunk contains at least half of any of the query's gold spans, so no chunk could be relevant. |
| ranking | 5 | A relevant chunk was among the 50 chunks dense retrieval passed to the reranker, and the reranker left it below rank 10. |
| right opinion but wrong passage | 3 | No relevant chunk was among the 50, and a chunk in the top 10 comes from an opinion that holds a gold span: the search found the opinion and not the place in it. |
| vocabulary mismatch | 0 | No relevant chunk was among the 50, no chunk in the top 10 comes from an opinion that holds a gold span, and the query shares no stemmed term with its mined gold span. |
| wrong opinion | 0 | No relevant chunk was among the 50 and no chunk in the top 10 comes from an opinion that holds a gold span, although the query shares at least one stemmed term with its mined gold span. |

**Agreement between the two passes:** they agreed on 10 of 11 failures. Where they differ the reviewer's label stands, and both are in the table below. The reviewer's label is the one the rule gives from the facts for 8 of 11; any other is a judgment that departs from the rule.

## Every failure

Dense rank is the rank of the best relevant chunk in dense retrieval, looked for down to 1,000; the reranker saw the top 50. Word overlap is the share of the query's stemmed terms that appear in its mined gold span.

| Query | Category | Cause | First pass | Rule | Dense rank | After reranking | Gold opinion in top 10 | Word overlap | Gold spans | Reviewer's justification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| q-4340497 | commercial | right opinion but wrong passage | right opinion but wrong passage | right opinion but wrong passage | 71 | not among the 50 | yes | 0.0000 | 2 | The gold spans state the infringer's burden of going forward with evidence of anticipating prior art and no top-10 chunk states it (rank 1 covers only the burden of persuasion), the best relevant chunk sat at dense rank 71 outside the 50, and five top-10 chunks come from the gold opinion. |
| q-4340888 | civil-procedure | right opinion but wrong passage | right opinion but wrong passage | right opinion but wrong passage | 170 | not among the 50 | yes | 0.1000 | 1 | The gold span gives abuse of discretion as the standard and no retrieved chunk states any review standard for that choice, the best relevant chunk was at dense rank 170, and rank 1 comes from the gold opinion. |
| q-4341388 | commercial | ranking | ranking | ranking | 14 | 24 | yes | 0.0000 | 1 | The gold span answers with 'actual and imminent, rather than remote or speculative' harm and no top-10 chunk states that standard (rank 7 lists general harm factors), while a relevant chunk was at rank 24 of the 50 the reranker saw. |
| q-4342334 | labor-employment | right opinion but wrong passage | right opinion but wrong passage | right opinion but wrong passage | 155 | not among the 50 | yes | 0.0000 | 2 | The gold spans state that the FRSA burden-shifting scheme is easier for the plaintiff than McDonnell Douglas and no top-10 chunk makes that comparison, the best relevant chunk was at dense rank 155, and rank 9 comes from the gold opinion. |
| q-4345377 | commercial | ranking | ranking | ranking | 2 | 18 | yes | 0.0625 | 1 | The gold span answers directly that taking tax consequences into account is no reason to disallow them, while rank 1 states only the general multi-part test for honoring a leaseback (and rank 2 is the dissent), and a relevant chunk was at rank 18 of the 50. |
| q-4345528 | commercial | ranking | ranking | ranking | 20 | 13 | yes | 0.0000 | 1 | The gold span answers that no pleading can bring a non-CBM patent within the PTAB's section 18 authority, the top-10 chunks are dissent passages about reviewability that do not say this, and a relevant chunk was at rank 13 of the 50. |
| q-4346144 | regulatory | ranking | ranking | ranking | 24 | 18 | yes | 0.0667 | 1 | The gold span holds that the BIA's interpretation gets no Chevron deference because it makes scant sense, rank 4 describes the anomaly but stops before that holding, and a relevant chunk was at rank 18 of the 50. |
| q-4346232 | commercial | golden-set error | golden-set error | ranking | 14 | 11 | yes | 0.0667 | 1 | Rank 2 explains that a disclosure can be adequate to anticipate yet inadequate to support a claim, because section 112 requires enabling the use of the invention and section 102 does not, which answers that the two tests differ, and it is not recorded as a gold span. |
| q-4346372 | civil-procedure | golden-set error | right opinion but wrong passage | right opinion but wrong passage | 51 | not among the 50 | yes | 0.0000 | 2 | Rank 10 states the Joiner holding that a district court may, within its discretion, exclude experts when the studies they rely on are not sufficient to support their conclusions, which answers the query, and it is not recorded as a gold span. |
| q-4346915 | regulatory | golden-set error | golden-set error | ranking | 50 | 18 | yes | 0.0000 | 1 | Rank 4 lists the elements of a subscription (payment of money, registration of information, periodic delivery and the privilege to view restricted content), which is what the query asks for, and it is not recorded as a gold span. |
| q-4347492 | commercial | ranking | ranking | ranking | 5 | 20 | yes | 0.0476 | 1 | The gold span says a CPA's preparation of a return does not mean the CPA opined on its items, no top-10 chunk says this (ranks 1 and 2 give the general three-prong reliance test), and a relevant chunk was at rank 20 of the 50. |

## Five failures written up

Chosen by the command to cover the causes: one failure of each cause in turn, in the order of the table of counts. The full text of every gold span and retrieved chunk is in [`error-listing.md`](error-listing.md).

### q-4346232: golden-set error

**Query:** In patent law, is the test for whether an earlier publication teaches enough to anticipate a claim the same as the test for whether a patent's own specification adequately teaches the invention?

**Gold span** (opinion 8973747, marked between `[[` and `]]`): by a prior art reference if the allegedly anticipatory disclosures cited as prior art are not enabled.” Elan Pharm., Inc. v. Mayo Found. for Med. Educ. & Research, 346 F.3d 1051, 1054 (Fed.Cir.2003). [[The standard for what constitutes proper enablement of a prior art reference for purposes of anticipation under section 102, however, differs from the enablement standard under section 112]]. In In re Hafner, 56 C.C.P.A. 1424, 410 F.2d 1403 (Cust. & Pat.App.1969), the court stated that “a disclosure lacking a teaching of how to use a fully disclosed compound for a specific, substantial u

**What ranked instead:**

1. Opinion 8973747, which holds a gold span elsewhere: "in providing anti-tumor effects, while the patent contained data purporting to show the opposite. The court decided that the negative results reported in the article did not prevent the article from anticipating the patent given that “[n]ewly discovered results of known processes directed to the sam..."
2. Opinion 8973747, which holds a gold span elsewhere; the reviewer says this chunk answers the query: "osed compound for a specific, substantial utility or of how to use for such purpose a compound produced by a fully disclosed process is, under the present state of the law, entirely adequate to anticipate a claim to either the product or the process and, at the same time, entirely inadequate to supp..."
3. Opinion 3547224: "logic circuitry.” '034 Patent, col. 171. 22-col. 18 1. 3. Defendants argue that claim 9 of the '034 would have been anticipated or obvious at the time of invention in view of a 1995 article by Douglas Arduini (Arduini). Alternatively, Defendants assert the '034 Patent is not entitled to a priority d..."

**Cause:** golden-set error. Rank 2 explains that a disclosure can be adequate to anticipate yet inadequate to support a claim, because section 112 requires enabling the use of the invention and section 102 does not, which answers that the two tests differ, and it is not recorded as a gold span. The best relevant chunk was at rank 14 in dense retrieval and rank 11 after reranking.

### q-4341388: ranking

**Query:** When a party asks for a stay pending appeal of a bankruptcy court order, how concrete and how near in time must the injury it claims it would suffer be?

**Gold span** (opinion 4348493, marked between `[[` and `]]`): ants Will Not Suffer Irreparable Harm in the Absence of a Stay With respect to this factor, the “ ‘principal prerequisite for the issuance of a stay,’ ” the Court must consider whether the movant has [[demonstrated the potential for an actual and imminent, rather than remote or speculative, irreparable harm.]] In re Richmond, No. 14-41678, 2014 WL 5100705, at *4 (Bankr.E.D.N.Y. Oct. 10, 2014) (citations omitted). Here, in arguing that irreparable harm will result in the absence of a stay, the 365(h) Appell

**What ranked instead:**

1. Opinion 4348493, which holds a gold span elsewhere: "s that governs the pending emergent motions. Bankruptcy Rule of Procedure 8007 generally requires that a party seeking “a stay of a judgment, order, or decree of the bankruptcy court pending appeal” first seek such relief in the bankruptcy court. Fed. R. Bank P. 8007(a)(1)(A). In the event the bankr..."
2. Opinion 4348493, which holds a gold span elsewhere: "l)-(5); and third, Appellants assert that the Bankruptcy Court permitted a sale free and clear under section 363(f), without providing the Appellants’ adequate protection, as required under section 363(e). Appellants now move, on an emergent basis, to stay paragraphs 5 and 14 of the Sale Order pendi..."
3. Opinion 4348493, which holds a gold span elsewhere: "parties requesting a stay pending appeal, the 365(h) Appellants bear the burden of demonstrating a legitimate and compelling public interest in support of a stay, In re Am. Land Acquisition Corp., No. 12-76440, 2013 WL 2481534, at *10 (Bankr.E.D.N.Y. June 10, 2013) (citing In re Taub, 470 B.R. 273,..."

**Cause:** ranking. The gold span answers with 'actual and imminent, rather than remote or speculative' harm and no top-10 chunk states that standard (rank 7 lists general harm factors), while a relevant chunk was at rank 24 of the 50 the reranker saw. The best relevant chunk was at rank 14 in dense retrieval and rank 24 after reranking.

### q-4340497: right opinion but wrong passage

**Query:** In a patent infringement suit, once the patentee makes its initial showing, what must the accused infringer produce to support a defense that an earlier reference already disclosed the claimed invention?

**Gold span** (opinion 3859536, marked between `[[` and `]]`; the first of 2): forward with evidence to support its allegation that Gen-num infringes claim 33. Gennum, having the ultimate burden of proving its defense of invalidity based on anticipating prior art, then has the [[burden of going forward with evidence that there is such anticipating prior art]], which in Gennum’s view means art that is prior to the 1995 application date of the '250 patent. See Ralston, 772 F.2d at 1573. At that point TLC has the burden of going forward with evidence either

**What ranked instead:**

1. Opinion 3859536, which holds a gold span elsewhere: "3 of the '250 patent, Gennum raises the affirmative defense that claim 33 is invalid because it is anticipated by the prior art. When an alleged infringer attacks the validity of an issued patent, our well-established law places the burden of persuasion on the attacker to prove invalidity by clear a..."
2. Opinion 4126204: "that “the jury’s finding of no damages cannot be supported” because “the statute requires that damages to a successful claimant in a patent infringement suit shall not be less than a reasonable royalty”); Riles, 298 F.3d at 1311 (“The statute guarantees patentees a reasonable royalty even when they..."
3. Opinion 3859536, which holds a gold span elsewhere: "PLAGER, Circuit Judge. This is a patent case. It is not unusual for a patent case on appeal to turn more on a question of law or legal procedure than on the complexities of the particular technology that underlies the dispute. This is not such a case. This case has both legal issues and technical is..."

**Cause:** right opinion but wrong passage. The gold spans state the infringer's burden of going forward with evidence of anticipating prior art and no top-10 chunk states it (rank 1 covers only the burden of persuasion), the best relevant chunk sat at dense rank 71 outside the 50, and five top-10 chunks come from the gold opinion. The best relevant chunk was at rank 71 in dense retrieval and not among the 50 after reranking.

### q-4346372: golden-set error

**Query:** When may a trial judge exclude a scientific expert's testimony because the conclusion does not follow closely enough from the underlying studies?

**Gold span** (opinion 11471033, marked between `[[` and `]]`; the first of 2): either Daubert or the Federal Rules of Evidence requires a district court to admit opinion evidence that is connected to existing data only by the ipse dixit of the expert. A court may conclude that [[there is simply too great an analytical gap between the data and the opinion proffered.]] See Turpin v. Merrell Dow Pharmaceuticals, Inc., 959 F. 2d 1349, 1360 (CA6), cert. denied, 506 U. S. 826 (1992). That is what the District Court did here, and we hold that it did not abuse its discre

**What ranked instead:**

1. Opinion 9345637: "The trial court acts as a ‘gatekeeper’ to exclude expert testimony that is irrelevant or does not result from the application of reliable methodologies or theories to the facts of the case. Id. at 589-92, 113 S.Ct. 2786. In Daubert, the Supreme Court set forth a non-exclusive list of factors that di..."
2. Opinion 3902577: "ony is the product of reliable principles and methods; and (d) the expert has reliably applied the principles and methods to the facts of the case.” Fed.R.Evid. 702. A district court’s exclusion of expert testimony is reviewed for abuse of discretion, and “[a] decision to admit or exclude expert sci..."
3. Opinion 4071059: "itted). A. The Exclusion of Khrushchev’s Testimony Federal Rule of Evidence 702 provides that “[a] witness who is qualified as an expert by knowledge, skill, experience, training, or education may testify in the form of an opinion” if his “scientific, technical, or other specialized knowledge will h..."
10. Opinion 11471033, which holds a gold span elsewhere; the reviewer says this chunk answers the query: "d we hold that it did not abuse its discretion in so doing. We hold, therefore, that abuse of discretion is the proper standard by which to review a district court’s decision to admit or exclude scientific evidence. We further hold that, because it was within the District Court’s discretion to concl..."

**Cause:** golden-set error. Rank 10 states the Joiner holding that a district court may, within its discretion, exclude experts when the studies they rely on are not sufficient to support their conclusions, which answers the query, and it is not recorded as a gold span. The best relevant chunk was at rank 51 in dense retrieval and not among the 50 after reranking. The first pass said "right opinion but wrong passage": Rank 10 is the paragraph after the gold span and gives only the case's own holding that exclusion was within discretion, which hole filling's confirmation pass already rejected as an answer; the chunk with the analytical-gap rule was at dense rank 51, one place outside the 50.

### q-4345377: ranking

**Query:** In a sale-and-leaseback dispute, may the IRS deny deductions merely because the taxpayer considered the tax benefits when structuring the deal?

**Gold span** (opinion 2991, marked between `[[` and `]]`): ns it would have as the owner of the building, those deductions would have been equally available to Worthen had it retained title to the building. The Government so concedes. Tr. of Oral Arg. 22-23. [[The fact that favorable tax consequences were taken into account by Lyon on entering into the transaction is no reason for disallowing those consequences]]. We cannot ignore the reality that the tax laws affect the shape of nearly every business transaction. See Commissioner v. Brown, 380 U. S. 563, 579-580 (1965) (Harlan, J., concurring). Lyon is not a

**What ranked instead:**

1. Opinion 2991, which holds a gold span elsewhere: "here is a genuine multiple-party transaction with economic substance which is compelled or encouraged by business or regulatory realities, is imbued with tax-independent considerations, and is not shaped solely by tax-avoidance features that have meaningless labels attached, the Government should ho..."
2. Opinion 2991, which holds a gold span elsewhere: "of the other arrangments being promoted at the time. See, e. g., Zeitlin, Tax Planning in Equipment-Leasing Shelters, 1969 So. Cal. Tax Inst. 621; Marcus, Real Estate Purchase-Leasebacks as Secured Loans, 2 Real Estate L. J. 664 (1974). See generally Commissioner v. Danielson, 378 F. 2d 771 (CA3), c..."
3. Opinion 2991, which holds a gold span elsewhere: "F. 2d 1194, 1198 (CA4 1974). Lyon’s consolidated balance sheet on December 31, 1968, showed assets of $12,225,612, and total stockholders’ equity of $3,818,671 Of the assets, the sum of $2,674,290 represented its then investment in the Worthen building. App. 587-588. Thus, the facts of this case st..."

**Cause:** ranking. The gold span answers directly that taking tax consequences into account is no reason to disallow them, while rank 1 states only the general multi-part test for honoring a leaseback (and rank 2 is the dissent), and a relevant chunk was at rank 18 of the 50. The best relevant chunk was at rank 2 in dense retrieval and rank 18 after reranking.

## Failures on mined gold spans only

Scored on mined gold spans only, the way the held-out split is scored, the config fails 24 of 66 tuning-split queries: the 11 above and 13 that are a hit only through a gold span added by hole filling. For those 13 the search returned a passage that answers the query, and not the one the citing opinion quoted. The ranks in this table are of the mined gold span's chunk.

| Query | Category | Gold spans | Rank of the hit | Mined span, dense rank | Mined span, after reranking |
| --- | --- | --- | --- | --- | --- |
| q-4340230 | criminal | 5 | 2 | 199 | not among the 50 |
| q-4340248 | labor-employment | 2 | 6 | 212 | not among the 50 |
| q-4340435 | constitutional | 5 | 1 | 5 | 31 |
| q-4340450 | criminal | 3 | 2 | below 1,000 | not among the 50 |
| q-4340844 | sentencing-postconviction | 20 | 1 | 124 | not among the 50 |
| q-4340954 | civil-procedure | 3 | 2 | 178 | not among the 50 |
| q-4341324 | criminal | 4 | 3 | 276 | not among the 50 |
| q-4342317 | constitutional | 5 | 1 | 25 | 18 |
| q-4346641 | sentencing-postconviction | 2 | 1 | 24 | 14 |
| q-4346987 | criminal | 2 | 2 | 60 | not among the 50 |
| q-4347195 | regulatory | 2 | 9 | 62 | not among the 50 |
| q-6054922 | civil-procedure | 2 | 1 | 43 | 49 |
| q-6055281 | commercial | 3 | 1 | 17 | 26 |

## Generic queries

5 tuning-split queries have 5 or more gold spans, which marks them as generic: many passages answer them. 5 of those 5 are hits, against 50 of the other 61. On mined gold spans only the count is 1 of the 5. They stay in the golden set.

| Query | Gold spans | Hit | Hit on the mined span only |
| --- | --- | --- | --- |
| q-4340230 | 5 | yes | no |
| q-4340435 | 5 | yes | no |
| q-4340844 | 20 | yes | no |
| q-4342317 | 5 | yes | no |
| q-4347153 | 10 | yes | yes |

## Reading the counts

Recorded, not computed: written by `claude-fable-5-2`, the model of the first pass, after reading the counts above.

**What the counts suggest, and what they cannot tell.** In all 11 failures a chunk in the top 10 comes from an opinion that holds a gold span, so this config never failed by going to the wrong opinion, and no gold span was lost to chunking. Six of the 11 queries share no term with their mined gold span and the search still found the opinion, so different wording did not keep it from the right opinion; the rule can give "vocabulary mismatch" only when the opinion is not found, so the zero in that row says that and no more. What is left is finding the place inside the opinion. In the 5 ranking failures the relevant chunk was among the 50 the reranker read and it ranked it 13th to 24th; in two of those (q-4345377, q-4347492) dense retrieval had it 2nd and 5th and the reranker moved it down. That points at the reranker's ordering as the first thing to try: a second reranker, or mixing the dense rank into the reranker's score. In the 3 failures labelled right opinion but wrong passage the relevant chunk was at dense rank 71, 155 and 170, so reranking 200 chunks would at least let the reranker see them, at four times its cost. In at least 3 failures (q-4340888, q-4345377, q-4346144) a top-10 chunk stops or starts within 160 characters of the gold span, so returning a chunk's neighbours would put the answer in front of a reader even though this metric counts a miss. None of this was tried here. The counts cannot rank these ideas: 11 failures is few, each cause has 3 to 5, one query is 1.5 points of recall, and any fix that moves 2 or 3 of them would be within noise on 66 queries. The labels come from two models of one family, and the order of precedence shapes them: "ranking" is checked before "right opinion but wrong passage", and all 5 ranking failures also had a gold-opinion chunk in the top 10.

**The three golden-set errors.** All three are holes that hole filling missed: a retrieved chunk of the gold opinion, close to the gold span, answers the query. Two of them (q-4346232 at rank 2, q-4346915 at rank 4) were never shown to the hole reviewer: the hole listing merges overlapping chunks into one passage and leaves out any passage that holds a gold span, so text next to a gold span was not read. The third (q-4346372, rank 10) was read: the hole review accepted it and the confirmation pass rejected it as a holding about one case, not a rule. Here the reviewer accepted it and the first pass did not, which is the one disagreement. So the count is 3 on this reviewer's reading and 2 on the stricter one, and the config's recall on the tuning split would be 0.8788 or 0.8636 instead of 0.8333 if those queries counted as hits. The golden set stays at version 3; nothing was added. The same blind spot can hide holes next to the gold spans of other queries; it changes a score only when the chunk with the gold span is itself missing from the top 10.

**The generic queries.** The 5 tuning-split queries with 5 or more gold spans are all hits, against 50 of the other 61 (82%). They are 5 of the 55 hits (9%) and 5 of the 66 queries (8%), so they are barely over-represented, and without them recall would be 0.8197, a difference of less than one query. Where they do matter is in how they are hits: 4 of the 5 are hits only through a gold span added by hole filling, and on mined gold spans only 1 of the 5 is a hit, against 41 of the other 61. A generic query is easy to answer with some passage and hard to answer with the one passage the citing opinion happened to quote. Five queries are too few to say more, and they stay in the golden set.
