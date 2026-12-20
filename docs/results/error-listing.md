# Failures of the recommended config on the tuning split

Written by `exhibit error-listing`. Do not edit it by hand: run the command again.

A search engine runs over about 1,000 United States federal court opinions cut into chunks of 1,000 characters.
Each section below is one query the search failed: none of its top 10 chunks contains at least half of a gold
span, a passage recorded as answering the query. A section has the query, facts computed from the run, every gold
span marked between `[[` and `]]` in 200 characters of context each side, and the top 10 chunks that were
retrieved instead. Chunks are cut at fixed positions, so they can start or stop in the middle of a word.

## How to label

Give every failure exactly one cause. The causes are in order of precedence: go down the list and take the first
one that applies.

1. **golden-set error**: The fault is in the golden set, not the search: the passage at the gold span does not answer the query, or a chunk in the top 10 answers the query and is not recorded as a gold span (a hole that hole filling missed), or the query is too generic to have one answer.
2. **gold span split across chunks**: No chunk contains at least half of any of the query's gold spans, so no chunk could be relevant.
3. **ranking**: A relevant chunk was among the 50 chunks dense retrieval passed to the reranker, and the reranker left it below rank 10.
4. **right opinion but wrong passage**: No relevant chunk was among the 50, and a chunk in the top 10 comes from an opinion that holds a gold span: the search found the opinion and not the place in it.
5. **vocabulary mismatch**: No relevant chunk was among the 50, no chunk in the top 10 comes from an opinion that holds a gold span, and the query shares no stemmed term with its mined gold span.
6. **wrong opinion**: No relevant chunk was among the 50 and no chunk in the top 10 comes from an opinion that holds a gold span, although the query shares at least one stemmed term with its mined gold span.

Cause 1 needs your judgment: read the query, the gold spans and all 10 retrieved chunks. Be strict about it. A
retrieved chunk on the subject of the query is not an answer: it must state what the query asks for. A gold span
that marks a fragment is fine when the sentence it sits in answers the query. Causes 2 to 6 follow from the
computed facts.

Write one line of JSON per failure, with the keys in this order:

{"id": "q-1234567", "justification": "One sentence on what decides this failure.", "label": "ranking"}

When the label is "golden-set error" because retrieved chunks answer the query, add `"answered_by": [3]`, the
ranks of those chunks.

## q-4340497

**Query:** In a patent infringement suit, once the patentee makes its initial showing, what must the accused infringer produce to support a defense that an earlier reference already disclosed the claimed invention?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 71 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: not among the 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 2. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0000.

### Gold span 1 of 2: opinion 3859536, characters 24700 to 24779, mined

 forward with evidence to support its allegation that Gen-num infringes claim 33. Gennum, having the ultimate burden of proving its defense of invalidity based on anticipating prior art, then has the [[burden of going forward with evidence that there is such anticipating prior art]], which in Gennum’s view means art that is prior to the 1995 application date of the '250 patent. See Ralston, 772 F.2d at 1573.
At that point TLC has the burden of going forward with evidence either 

### Gold span 2 of 2: opinion 3859536, characters 29013 to 29466, added by hole filling

theless, Gennum is not alone in reading PowerOasis to have modified the traditional burdens rule so that the patentee has the burden of persuasion to prove it was entitled to the earlier filing date. [[Carefully read, however, PowerOa- sis says nothing more than, and should be understood to say, that once a challenger (the alleged infringer) has introduced sufficient evidence to put at issue whether there is prior art alleged to anticipate the claims being asserted, prior art that is dated earlier than the apparent effective date of the asserted patent claim, the pat-entee has the burden of going forward with evidence and argument to the contrary.]] As we noted earlier, it is a longstanding rule of patent law that, because an issued patent is by statute presumed valid, a challenger has the burden of persuasion to show by clear and convincing evi

### Retrieved, rank 1: opinion 3859536, characters 22950 to 23950; this opinion holds a gold span

<<<
3 of the '250 patent, Gennum raises the affirmative defense that claim 33 is invalid because it is anticipated by the prior art. When an alleged infringer attacks the validity of an issued patent, our well-established law places the burden of persuasion on the attacker to prove invalidity by clear and convincing evidence. See Hybritech Inc. v. Monoclonal Antibodies, Inc., 802 F.2d 1367, 1375 (Fed.Cir.1986); Ralston Purina Co. v. Far-Mar-Co, Inc., 772 F.2d 1570, 1573 (Fed.Cir.1985); Am. Hoist, 725 F.2d at 1360. Neither TLC’s burden to prove infringement nor Gennum’s burden to prove invalidity, both ultimate burdens of persuasion, ever shifts to the other party — the risk of decisional uncertainty stays on the proponent of the proposition. See Hybritech, 802 F.2d at 1375; Ralston, 772 F.2d at 1574; Am. Hoist, 725 F.2d at 1360.
A quite different burden is that of going forward with evidence — sometimes referred to as the burden of production — a shifting burden the allocation of which dep
>>>

### Retrieved, rank 2: opinion 4126204, characters 106250 to 107250

<<<
that “the jury’s finding of no damages cannot be supported” because “the statute requires that damages to a successful claimant in a patent infringement suit shall not be less than a reasonable royalty”); Riles, 298 F.3d at 1311 (“The statute guarantees patentees a reasonable royalty even when they are unable to prove entitlement to lost profits or an established royalty rate.”); Lindemann Maschinenfabrik GmbH v. Am. Hoist & Derrick Co., 895 F.2d 1403, 1406 (Fed.Cir.1990) (“In patent law, the fact of infringement establishes the fact of damage because the patentee’s right to exclude has been violated.”); Annotated Patent Digest, § 30:7 (“When a patentee shows infringement, a presumption arises that the patentee is entitled to some form of damages. The Federal Circuit has explained that this presumption arises from the statute once infringement is admitted or proven.”).
If a patentee’s evidence fails to support its specific royalty estimate, the fact finder is still required to determin
>>>

### Retrieved, rank 3: opinion 3859536, characters 0 to 1000; this opinion holds a gold span

<<<
PLAGER, Circuit Judge.
This is a patent case. It is not unusual for a patent case on appeal to turn more on a question of law or legal procedure than on the complexities of the particular technology that underlies the dispute. This is not such a case. This case has both legal issues and technical issues in roughly equal measure. There is, among other issues, a complex, though ultimately not difficult, question of allocation of the burdens of proof between the patentee and the alleged infringer when entitlement to an earlier filing date is at issue. And there is, among other issues, a complex, and rather difficult, question of whether the written description of the earlier application supports the later-claimed technology. As the reader will see, in the course of deciding the case the court had to parse the terms of the four applications that led to the two patents governing the particular aspect of video technology at issue.
After weighing carefully the findings and judgment of the tri
>>>

### Retrieved, rank 4: opinion 4070743, characters 4250 to 5250

<<<
sue. Additionally, the district court precluded the following evidence related to anticipation: 1) U.S. Patent No. 6,071,693 (the Cha patent) on the grounds that Abbott did not disclose the patent as an anticipating prior art reference until the last day of discovery and 2) any testimony beyond the actual words and content of the Cha PCT application from Dr. Cha, the inventor of the Cha patent and the Cha PCT application, on the grounds that he had not been tendered as an expert witness and that an expert report had not been submitted.
Because Abbott conceded that its entire noninfringement argument had been predicated on a construction of the claims that the court had not adopted, the district court entered judgment as a matter of law of literal infringement against Abbott for literal infringement of claims 1, 2, and 3 of the '704 patent. The ease then proceeded to a bifurcated jury trial with only Abbott’s affirmative defense of anticipation tried during the liability phase. At trial
>>>

### Retrieved, rank 5: opinion 3859536, characters 22100 to 23100; this opinion holds a gold span

<<<
r establishing that a patent, otherwise presumed valid, is invalid, see 35 U.S.C. § 282; Am. Hoist & Derrick Co. v. Sowa & Sons, Inc., 725 F.2d 1350, 1360 (Fed.Cir. 1984). Failure to prove the matter as required by the applicable standard means that the party with the burden of persuasion loses on that point — thus, if the fact trier of the issue is left uncertain, the party with the burden loses. See generally Christopher B. Mueller & Laird C. Kirkpatrick, Evidence § 3.1 (1995); 21B Charles Alan Wright & Kenneth W. Graham, Jr., Federal Practice & Procedure § 5122 (2d ed.2005).
In the case before us, plaintiff/patentee TLC, alleging infringement by Gennum, has the burden of persuasion that Gennum infringes, under the usual civil law standard of preponderance of the evidence. In response to the argument by TLC that Gennum infringes claim 33 of the '250 patent, Gennum raises the affirmative defense that claim 33 is invalid because it is anticipated by the prior art. When an alleged infri
>>>

### Retrieved, rank 6: opinion 4036702, characters 87550 to 88550

<<<
lity patent on claims 36 through 41, Nordock submitted the '137 application and, subsequently, obtained the '754 patent. Nordock did what the law permits. Despite construing the facts before the Court in the light most favorable to Systems, there is no basis for concluding that Nordock is tainted with inequitableness or bad faith. Consequently, Nordock is granted summary judgment as to the unclean hands defense.
Infringement
“Design patent infringement is a question of fact, which a patentee must prove by a preponderance of the evidence.” Richardson, 597 F.3d at 1295. The “ordinary observer” test should be the sole test for determining whether a design patent has been infringed. Egyptian Goddess, 543 F.3d at 678. Under that test, infringement will not be found unless the accused article “embodies] the patented design or any colorable imitation thereof.” Id. (quoting Goodyear Tire & Rubber Co., 162 F.3d at 1116-17; and citing Arminak & Assocs., Inc. v. Saint-Gobain Calmar, Inc., 501 F.3
>>>

### Retrieved, rank 7: opinion 5879292, characters 3400 to 4400

<<<
erarchically, the invention of the '798 patent uses a series of pre-defined rules to generate one or more hierarchical indexes that serve as templates for the data to be collected from all of the components of the project. Id. col.3 11.59-64. The invention then discloses selectively “instantiating” those hierarchical indexes — i.e., populating the index fields with data from the project — and comparing the results of these instantiations. Id. col.3 1.65-eol.4 1.5.
Predicate brought suit against Distributive in 2001 alleging infringement of the '798 patent. Jan. 25 Op. at 1. At Distributive’s request, the United States Patent and Trademark Office initiated reexamination of the '798 patent, and the district court stayed the infringement action pending the outcome of the reexamination. Id. at 2. During reexamination, the examiner initially found all claims anticipated by the reference that was the basis for Distributive’s reexamination request, as well as obvious in light of that referenc
>>>

### Retrieved, rank 8: opinion 3547224, characters 28050 to 29050

<<<
t on the date it issued, nor did any Defendant admit it had actual knowledge of the '190 Patent. Such direct evidence of knowledge is not required to support a finding of inducement. Broadcom Corp. v. Qualcomm, Inc., 543 F.3d 683, 700 (Fed.Cir.2008).
SynQor presented specific evidence for each Defendant that allowed the jury to infer actual pre-suit knowledge of the '190 Patent. The district court recounted this evidence in detail and found it sufficient to support the jury’s verdict. SynQor, Inc. v. Artesyn Techs., Inc., No. 07-CV-0497, 2011 U.S. Dist. LEXIS 91668, at *11-35 (E.D.Tex. Aug. 17, 2011). Among other evidence, SynQor showed that each of the Defendants possessed SynQor datasheets or products marked with SynQor’s earlier patents, including U.S. Patent No. 5,999,-417, to which the patents in suit claim priority. SynQor’s expert, Dr. Leeb, gave his opinion that “there was a significant effort by the Defendants in this case to cross/imitate SynQor’s products,” and that those ef
>>>

### Retrieved, rank 9: opinion 3859536, characters 27200 to 28200; this opinion holds a gold span

<<<
 the earlier effective filing date.
In PowerOasis, the alleged infringer, T-Mobile, argued that the claims asserted against it by the patentee, PowerOasis, were anticipated by the MobileStar Network, a system that was in public use more than one year before the date of the CIP application from which the asserted claims arose. Since PowerOasis conceded that the MobileStar Network included all the limitations of the asserted claims, Power-Oasis countered T-Mobile’s position by arguing that the claims were entitled to the benefit of the filing date of an earlier application. As in this case, the issue then before the trial court was whether the earlier written description provided sufficient support for the asserted claims. The judgment of the trial court was that Pow-erOasis was not entitled to the benefit of the earlier filing date.
In affirming the trial court’s judgment, this court’s opinion noted that the trial court “held that PowerOasis had the burden of proving that it is entitled
>>>

### Retrieved, rank 10: opinion 3859536, characters 11900 to 12900; this opinion holds a gold span

<<<
a method that adds a fixed amount of current is not within the scope of the claim because a fixed amount of current cannot be “responsive” to another signal.
The remaining pieces of prior art relied on by Gennum were the EL4581C and EL4583C sync separator chips made by Elantec, which are described in data sheets published in May 1993 and November 1993, respectively. TLC did not dispute that the Elantec chips met all the limitations of the asserted claims of the '250 patent. Thus the issue before the trial court was whether the Elantec chips were indeed prior art, a question that turned on the ‘priority’ date, or more accurately the effective filing date, of the asserted claims.
As discussed in more detail later, a patent must contain a written description of the claimed invention in “full, clear, concise, and exact” terms. 35 U.S.C. § 112, ¶ 1. In a situation like the one here, in which a patentee seeks the benefit of the filing date of an earlier filed application, compliance with the
>>>

## q-4340888

**Query:** Once issue preclusion is found to be legally permissible, what standard governs appellate review of a trial judge's choice to bind a party to a local administrative tribunal's findings?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 170 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: not among the 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.1000.

### Gold span 1 of 1: opinion 10544892, characters 4832 to 5021, mined

ation.
STANDARD OF REVIEW
The availability of collateral estoppel is a mixed question of law and fact which this court reviews de novo. Davis & Cox v. Summa Corp., 751 F.2d 1507, 1519 (9th Cir.1985). [[If collateral estoppel is available, this court reviews the district court’s decision giving preclusive effect to the determination of the municipal hearing officer for abuse of discretion.]] See Plaine v. McCabe, 797 F.2d 713, 718 (9th Cir.1986).
DISCUSSION
I. THE AVAILABILITY OF COLLATERAL ESTOPPEL
Collateral estoppel, or “issue preclusion”, requires that “[w]hen an issue of fact or law

### Retrieved, rank 1: opinion 10544892, characters 5100 to 6100; this opinion holds a gold span

<<<
LABILITY OF COLLATERAL ESTOPPEL
Collateral estoppel, or “issue preclusion”, requires that “[w]hen an issue of fact or law is actually litigated and determined by a valid and final judgment, and the determination is essential to the judgment, the determination is conclusive in a subsequent action between the parties, whether on the same or a different claim.” Restatement (Second) of Judgments § 27 (1982). Federal courts must give preclu-sive effect to state court reviewed administrative determinations under 28 U.S.C. § 1738, Marrese v. American Academy of Orthopaedic Surgeons, 470 U.S. 373, 105 S.Ct. 1327, 84 L.Ed.2d 274 (1985), and to unreviewed administrative findings under federal common law rules of preclusion. University of Tennessee v. Elliott, 478 U.S. 788, 106 S.Ct. 3220, 3224, 92 L.Ed.2d 635 (1986). In Elliott, the Court held that state administrative proceedings must be given the same preclusive effect they would be given in that state when an administrative agency, “acting in
>>>

### Retrieved, rank 2: opinion 12587403, characters 26350 to 27350

<<<
cCarthy that issue preclusion applies where "the issues in the two cases are indeed identical and the other rules of collateral estoppel are carefully observed." 6 McCarthy § 32:99, at 32-244; see also 3 Gilson § 11.08[4][i][iii][B], p. 11-319 ("Ultimately, Board decisions on likelihood of confusion ... should be given preclusive effect on a case-by-case basis").
A
The Eighth Circuit's primary objection to issue preclusion was that the TTAB considers different factors than it does. Whereas the TTAB employs some or all of the DuPontfactors to assess likelihood of confusion, the Eighth Circuit looks to similar, but not identical, factors identified in SquirtCo v. Seven-Up Co.,628 F.2d 1086, 1091 (C.A.8 1980). The court's instinct was sound: "[I]ssues are not identical if the second action involves application of a different legal standard, even though the factual setting of both suits may be the same." 18 C. Wright, A. Miller, & E. Cooper, Federal Practice & Procedure § 4417, p. 449 (2d 
>>>

### Retrieved, rank 3: opinion 12587403, characters 56100 to 57100

<<<
 that a civil action in district court would entail de novoreview of the TTAB's decision. Ante, at 1300 - 1301. Although under ordinary preclusion principles "the failure to pursue an appeal does not undermine issue preclusion," ante, at 1305, the availability of de novojudicial review of an administrative decision does. That is true both because the judicial review afforded by the Act marks the first opportunity for consideration of the issue by an Article III court and because Congress has deviated from the usual practice of affording deference to the factfindings of an initial tribunal in affording de novoreview of the TTAB's decisions.
The decision to provide this de novoreview is even more striking in light of the historical background of the choice: Congress passed the Lanham Act the same year it passed the Administrative Procedure Act, following a lengthy period of disagreement in the courts about what deference administrative findings of fact were entitled to receive on direct 
>>>

### Retrieved, rank 4: opinion 12587403, characters 17000 to 18000

<<<
lso Hayfield Northern R. Co. v. Chicago & North Western Transp. Co.,467 U.S. 622, 636, n. 15, 104 S.Ct. 2610, 81 L.Ed.2d 527 (1984)(noting Utah Construction); Kremer v. Chemical Constr. Corp.,456 U.S. 461, 484-485, n. 26, 102 S.Ct. 1883, 72 L.Ed.2d 262 (1982)(characterizing Utah Construction's discussion of administrative preclusion as a holding); Restatement (Second) of Judgments § 83(1), at 266(explaining that, with some limits, "a valid and final adjudicative determination by an administrative tribunal has the same effects under the rules of res judicata, subject to the same exceptions and qualifications, as a judgment of a court").
Although apparently accepting Astoriaand Utah Construction,Hargis argues that we should not read the Lanham Act (or, presumably, many other federal statutes) as authorizing issue preclusion. Otherwise, Hargis warns, the Court would have to confront " 'grave and doubtful questions' as to the Lanham Act's consistency with the Seventh Amendment and Article 
>>>

### Retrieved, rank 5: opinion 11471321, characters 47600 to 48600

<<<
endant was in no way a party to the record is sufficient answer to the contention that the holding of the circuit judge in that [prior injunctive] case is a controlling determination of the present”).
The opinion of the Court of Appeals suggests the Michigan court which issued the injunction intended to bind third parties in litigation in other States. 86 F. 3d 811, 820 (CA8 1996). The question, however, is not what a trial court intended in a particular ease but the preclusive effect its judgment has under the controlling legal principles of its own State. Full faith and credit measures the effect of a judgment by all the laws of the rendering State, including authoritative ridings of that State’s highest court on questions of issue preclusion and jurisdiction over third parties. See Kremer, 456 U. S., at 466; Matsushita, supra, at 375.
The fact that other Michigan trial courts refused to reconsider the injunction but instead required litigants to return to the trial court which issue
>>>

### Retrieved, rank 6: opinion 12587403, characters 22100 to 23100

<<<
ars the application of issue preclusion in such cases.
The Lanham Act's text certainly does not forbid issue preclusion. Nor does the Act's structure. Granted, one can seek judicial review of a TTAB registration decision in a de novodistrict court action, and some courts have concluded from this that Congress does not want unreviewed TTAB decisions to ground issue preclusion. See, e.g.,American Heritage Life Ins. Co. v. Heritage Life Ins. Co.,494 F.2d 3, 9-10 (C.A.5 1974). But that conclusion does not follow. Ordinary preclusion law teaches that if a party to a court proceeding does not challenge an adverse decision, that decision can have preclusive effect in other cases, even if it would have been reviewed de novo. See Restatement (Second) of Judgments § 28, Comment aand Illustration 1 (explaining that the failure to pursue an appeal does not undermine issue preclusion and including an example of an apparently unappealed district court's dismissal for failure to state a claim); cf. F
>>>

### Retrieved, rank 7: opinion 12587403, characters 51000 to 52000

<<<
y" statute; and that "[d]ecisions of a similar type long have been recognized as decisions of the executive department, and cannot constitute res judicatain a technical sense." Ibid.
Other courts likewise declined to apply general preclusion principles to decisions of administrative agencies. For example, as late as 1947, the D.C. Circuit would rely on the "well settled doctrine that res judicataand equitable estoppel do not ordinarily apply to decisions of administrative tribunals." Churchill Tabernacle v. F.C.C.,160 F.2d 244, 246 (1947).
The Restatement of Judgments also reflected this practice: It contained no provision for administrative preclusion and explained that it would not address "the effect of the decisions of administrative tribunals." Restatement of Judgments, Scope Note, at 2. It rejected the idea of any consistent practice in favor of administrative preclusion, noting that "the question whether the decisions of a particular tribunal are binding in subsequent controvers
>>>

### Retrieved, rank 8: opinion 12587403, characters 18700 to 19700

<<<
n its appellee brief to the Eighth Circuit. Moreover, although Hargis pressed an Article III argument below, in its opposition to certiorari in this Court, Hargis seemingly conceded that TTAB decisions can sometimesground issue preclusion, though it now protests otherwise. See Supplemental Brief in Opposition 2. To the extent, if any, that there could be a meritorious constitutional objection, it is not before us. See Plaut v. Spendthrift Farm, Inc.,514 U.S. 211, 231-232, 115 S.Ct. 1447, 131 L.Ed.2d 328 (1995).
We reject Hargis' statutory argument that we should jettison administrative preclusion in whole or in part to avoid potential constitutional concerns. As to the Seventh Amendment, for instance, the Court has already held that the right to a jury trial does not negate the issue-preclusive effect of a judgment, even if that judgment was entered by a juryless tribunal. See Parklane Hosiery Co. v. Shore,439 U.S. 322, 337, 99 S.Ct. 645, 58 L.Ed.2d 552 (1979). It would seem to follow 
>>>

### Retrieved, rank 9: opinion 12587403, characters 52700 to 53700

<<<
 patent, in a court of law, is conclusive as to all matters properly determined by the Land Department"). Commentators explained that these cases could not truly be understood to involve an application of res judicata or collateral estoppel-for, after all, administrative agencies are not courts-but rather a "species of equitable estoppel." Cooper, supra,at 242; see also 2 A. Freeman, Law of Judgments § 633, p. 1335 (5th ed. rev. 1925) (explaining that "the immunity from judicial review" for certain administrative decisions was "not based upon the doctrine of res judicata nor ... governed by exactly the same rules"). As one commentator put it, res judicata could "not apply, in any strict or technical sense, to the decisions of administrative agencies." Cooper, supra,at 241.
This history undercuts any suggestion in Utah Constructionthat administrative preclusion was widely accepted at common law. Accordingly, at least for statutes passed before Astoria,I would reject the presumption of a
>>>

### Retrieved, rank 10: opinion 6119948, characters 25500 to 26500

<<<
erdict and later to enter final judgment pursuant to Rule 54(b) of the Federal Rules of Civil Procedure. Furthermore, a final judgment is not a prerequisite for issue preclusion when a jury has rendered a conclusive verdict. See Restatement (Second) of Judgments § 13 (1982) (“The rules of res judicata are applicable only when a final judgment is rendered. However, for purposes of issue preclusion, ... ‘final judgment’ includes any prior adjudication of an issue in another action that is determined to be sufficiently firm to be accorded conclusive effect.”); see also id. § 13 cmt. g, illus. 3 (illustrating that jury verdict rendered before entry of final judgment is conclusive for purposes of issue preclusion); see also Davenport v. DeRobertis, 844 F.2d 1310, 1313-14 (7th Cir.), cert. denied, 488 U.S. 908, 109 S.Ct. 260, 102 L.Ed.2d 248 (1988) (noting that the “jury’s verdict would bind the judge under the doctrine of collateral estoppel (thus demonstrating that the doctrine does not re
>>>

## q-4341388

**Query:** When a party asks for a stay pending appeal of a bankruptcy court order, how concrete and how near in time must the injury it claims it would suffer be?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 14 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: rank 24 of 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0000.

### Gold span 1 of 1: opinion 4348493, characters 49112 to 49219, mined

ants Will Not Suffer Irreparable Harm in the Absence of a Stay
With respect to this factor, the “ ‘principal prerequisite for the issuance of a stay,’ ” the Court must consider whether the movant has [[demonstrated the potential for an actual and imminent, rather than remote or speculative, irreparable harm.]] In re Richmond, No. 14-41678, 2014 WL 5100705, at *4 (Bankr.E.D.N.Y. Oct. 10, 2014) (citations omitted). Here, in arguing that irreparable harm will result in the absence of a stay, the 365(h) Appell

### Retrieved, rank 1: opinion 4348493, characters 23800 to 24800; this opinion holds a gold span

<<<
s that governs the pending emergent motions.
Bankruptcy Rule of Procedure 8007 generally requires that a party seeking “a stay of a judgment, order, or decree of the bankruptcy court pending appeal” first seek such relief in the bankruptcy court. Fed. R. Bank P. 8007(a)(1)(A). In the event the bankruptcy court denies the party’s request to stay pending appeal, as here, the party may then move before the district court for a stay pending appeal.
However, a stay constitutes an “extraordinary remedy,” to be granted in only limited circumstances. In re W.R. Grace & Co., 475 B.R. 34, 205 (D.Del.2012). Consequently, in order to qualify for a stay of an Order of the Bankruptcy Court, the party seeking a stay pending appeal must demonstrate the same factors required of a party seeking a preliminary injunction. Namely, the movant bears the burden of showing the following four factors: (1) a likelihood of success on the merits of the appeal; (2) that the movant will suffer substantial irreparabl
>>>

### Retrieved, rank 2: opinion 4348493, characters 5100 to 6100; this opinion holds a gold span

<<<
l)-(5); and third, Appellants assert that the Bankruptcy Court permitted a sale free and clear under section 363(f), without providing the Appellants’ adequate protection, as required under section 363(e).
Appellants now move, on an emergent basis, to stay paragraphs 5 and 14 of the Sale Order pending appeal, in order to prevent the purportedly irrevocable dispossession of their contracted-for property interests, claims, and/or liens, and to prevent a consummated sale under the Sale Order from rendering their claims on appeal statutorily moot under section 363(m). The Debtors, by contrast, assert that none of the applicable factors militate in favor of a stay, particularly because the harm derived from such a stay would purportedly far outweigh any incidental benefit preserved for appeal.
The principal issues before the Court are whether the Appellants demonstrate a likelihood of success on the merits; whether, in the absence of a stay, Appellants will likely suffer an irreparable inju
>>>

### Retrieved, rank 3: opinion 4348493, characters 56100 to 57100; this opinion holds a gold span

<<<
 parties requesting a stay pending appeal, the 365(h) Appellants bear the burden of demonstrating a legitimate and compelling public interest in support of a stay, In re Am. Land Acquisition Corp., No. 12-76440, 2013 WL 2481534, at *10 (Bankr.E.D.N.Y. June 10, 2013) (citing In re Taub, 470 B.R. 273, 277 (E.D.N.Y. 2012) (citation omitted)). In considering a request for - a stay pending appeal, courts consider an array of public interest concerns, including “ ‘the expeditious administration of bankruptcy cases’ ” and whether the stay would impair and obstruct the debtor’s “ ‘efforts to collect, liquidate and distribute assets to creditors of the estate.’ ” Id. (citations omitted).
The 365(h) Appellants have not identified any significant public interest that will be furthered by the issuance of a stay. Rather, the 365(h) Appellants hinge their discussion of this factor upon the purportedly “strong public policy in favor of [the] correct application of the law,” (Amenity Tenants’ Br. at 1
>>>

### Retrieved, rank 4: opinion 11938586, characters 8500 to 9500

<<<
nterest lies.
The Court noted that “the traditional stay factors contemplate individualized judgments in each case.” Id. at 777, 107 S.Ct. at 2119. Therefore, we will proceed to analyze each of the four factors enunciated by the Supreme Court in light of the individualized considerations relevant here.
III.
Irreparable Injury
At the outset, we note that Westinghouse argues that it will suffer serious, irreparable injury because the purpose of the appeal would be mooted if the unsealing order is not stayed and confidential discovery materials are made available for public consumption. Westinghouse argues “[tjhat loss of an appellate right is in and of itself irreparable injury.” Appellants’ Memorandum of Law at 16. Certainly the fact that the decision on the stay may be dispositive of the appeal in some cases is a factor that an appellate court must consider, but that alone does not justify preter-mitting an examination of the nature of the irreparable injury alleged and the particular 
>>>

### Retrieved, rank 5: opinion 4348493, characters 5950 to 6950; this opinion holds a gold span

<<<
the Appellants demonstrate a likelihood of success on the merits; whether, in the absence of a stay, Appellants will likely suffer an irreparable injury; whether the imposition of a stay would result in substantial injury to Debtors; and whether the public interest favors, or weighs against, the requested stay.
For the reasons that follow, the Court will deny the Appellants’ motions for a partial stay pending appeal.
II. BACKGROUND
A. Factual and Procedural Background
For the purposes of the pending motion, the Court need not retrace every facet of the parties’ lengthy history. Rather, for present purposes, it suffices to note that, on June 19, 2014, each of the Debtors filed voluntary petitions for relief under chapter 11 of the United States Bankruptcy Code, 11 U.S.C. §§ 101, et seq., and continued to manage their properties as debtors in possession. In connection with their initial filings, the Debtors moved for (i) authorization to implement certain bid procedures in connection wit
>>>

### Retrieved, rank 6: opinion 4348493, characters 62900 to 63900; this opinion holds a gold span

<<<
 interest and the substantial injury to other parties in the event the Court issues a stay, the Court will deny IGT’s motion to stay pending appeal.
V. CONCLUSION
For all of these reasons, the Appellants’ motions to stay the Bankruptcy Court’s January 8, 2015 Order pending appeal will be denied. An accompanying Order will be entered.
. The IGT Appellant, as a secured creditor, make no argument under section 365(h).
. The motions for stay pending appeal were filed on January 16, 2015 by all appellants. The “Amenity Tenants” initially filed their motion in the IDEA Boardwalk action [Docket Item 7 in 15-299], in light of the fact that an individual appeal docket had not yet been opened by the Clerk of Court, and such opening did not, in light of an intervening Court holiday, occur until January 20, 2015. Nevertheless, briefing by all parties to the appeals was completed on January 19, 2015. Additional submissions were made by Wells-Fargo as Debtor-in-Possession Agent and by the prospectiv
>>>

### Retrieved, rank 7: opinion 10521320, characters 7650 to 8650

<<<
 merits.” DeLorean, 755 F.2d at 1229 (quoting Friendship Materials, Inc. v. Michigan Brick, Inc., 679 F.2d 100, 105 (6th Cir.1982)).
In evaluating the harm that will occur depending upon whether or not the stay is granted, we generally look to three factors: (1) the substantiality of the injury alleged; (2) the likelihood of its occurrence; and (3) the adequacy of the proof provided. Ohio ex rel. Celebrezze, 812 F.2d at 290 (citing Cuomo, 772 F.2d at 977). In evaluating the degree of injury, it is important to remember that
[t]he key word in this consideration is irreparable. Mere injuries, however substantial, in terms of money, time and energy necessarily expended in the absence of a stay, are not enough. The possibility that adequate compensatory or other corrective relief will be available at a later date, in the ordinary course of litigation, weighs heavily against a claim of irreparable harm.
Sampson v. Murray, 415 U.S. 61, 90, 94 S.Ct. 937, 953, 39 L.Ed.2d 166 (1974) (quoting Vi
>>>

### Retrieved, rank 8: opinion 4348493, characters 24650 to 25650; this opinion holds a gold span

<<<
of showing the following four factors: (1) a likelihood of success on the merits of the appeal; (2) that the movant will suffer substantial irreparable injury if the stay is denied; (3) substantial harm will not- be suffered by other parties if the stay is granted; and (4) that issuance of the stay would not harm the public interest. See Rep. of Philippines v. Westinghouse Elec. Corp., 949 F.2d 653, 658 (3d Cir.1991) (citing Hilton v. Braunskill, 481 U.S. 770, 107 S.Ct. 2113, 95 L.Ed.2d 724 (1987)); In re Scarborough, 389 Fed.Appx. 184 (3d Cir. 2010); Ferrone v. Cardiello, 516 B.R. 765, 766 (W.D.Pa.2014).
These stay factors require individualized judgments and weighing based upon the circumstances of each particular case and, accordingly, should not be applied rigidly. See In re LCI Holding Co., Inc., 519 B.R. 461, 465 (D.Del.2014) (citing In re Calabria, 407 B.R. 671, 678 (Bankr. W.D.Pa.2009) (“[F]ailure to satisfy any one of the four factors ... might not necessarily be fatal to a mo
>>>

### Retrieved, rank 9: opinion 11403902, characters 9350 to 10350

<<<
ding appeal, nor does it apply to our consideration of the motion to lift the stay. We therefore proceed to consider Mohammed’s entitlement to such a stay under traditional standards.
II. The Standards for a Stay Pending Appeal
Four criteria are relevant in considering whether to issue a stay of an order of a district court or an administrative agency pending appeal: the likelihood of success on the merits, irreparable injury if a stay is denied, substantial injury to the party opposing a stay if one is issued, and the public interest. See Hilton v. Braunskill, 481 U.S. 770, 776, 107 S.Ct. 2113, 95 L.Ed.2d 724 (1987). Although courts have discussed and applied these four criteria on numerous occasions, some uncertainty has developed as to the first factor because of the various formulations used to describe the degree of likelihood of success that must be shown.
Borrowing a component of the standard for issuing a preliminary injunction, some courts require “a probability of success,” o
>>>

### Retrieved, rank 10: opinion 6470898, characters 0 to 1000

<<<
JON 0. NEWMAN, Chief Judge:
On this motion to dismiss an appeal involving a bankruptcy sale, we write to alert district judges to a major and perhaps unappreciated significance of their action, after denying a stay pending appeal, in denying even a one-day stay to permit a party to seek a stay pending appeal from the Court of Appeals. This matter arises on a motion to stay a bankruptcy sale order pending appeal and a cross-motion to dismiss the appeal as moot. The motion to dismiss presents the issue of whether and to what extent our appellate jurisdiction remains to review a bankruptcy court order for the sale of a debtor’s assets when the district court has denied an application to stay the sale pending appeal and the sale has closed before the appeal is heard. We hold that pursuant to Bankruptcy Code § 363(m) we have no jurisdiction to review an unstayed sale order once the sale occurs, except on the limited issue of whether the sale was made to a good faith purchaser.
Facts
On Octo
>>>

## q-4342334

**Query:** How does the proof scheme for railroad employee whistleblower retaliation claims compare in difficulty for the worker with the usual three-step test for employment discrimination?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 155 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: not among the 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 2. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0000.

### Gold span 1 of 2: opinion 3542188, characters 17262 to 17398, mined

of its factual contentions are highly probable.” Colorado v. New Mexico, 467 U.S. 310, 316, 104 S.Ct. 2433, 81 L.Ed.2d 247 (1984) (internal quotation omitted).
It is worth emphasizing that the AIR-21 [[burden-shifting framework that is applicable to FRSA cases is much easier for a plaintiff to satisfy than the McDonnell Douglas standard]]. As the Eleventh Circuit noted in a case under the Energy Reorganization Act, 42 U.S.C. § 5851, a statute that uses a similar burden-shifting framework, “[f]or employers, this is a tough standard, an

### Gold span 2 of 2: opinion 3542188, characters 14523 to 14674, added by hole filling

Ct. 2326, 60 L.Ed.2d 931 (1979)) (internal quotations omitted). This Court must give effect to the intent of Congress by giving these words their “ordinary meaning.” Id. (internal quotation omitted). [[Considering the plain meaning of the statute, FRSA burden-shifting is much more protective of plaintiff-employees than the McDonnell Douglas framework.]] The plaintiff-employee need only show that his protected activity was a “contributing factor” in the retaliatory discharge or discrimination, not the sole or even predominant cause. See 49 U.S.C. § 4

### Retrieved, rank 1: opinion 3500335, characters 38250 to 39250

<<<
 But the majority’s concern is misplaced.
First, an employer who wishes to retaliate against an employee for engaging in protected conduct is much more likely to do so on the job. There are far more opportunities for retaliation in that setting, and many forms of retaliation off the job constitute crimes and are therefore especially risky.
Second, the materially adverse employment action test is not limited to on-the-job retaliation, as Rochon, one of the cases cited by the majority, illustrates. There, a Federal Bureau of Investigation agent claimed that the Bureau had retaliated against him by failing to provide the off-duty security that would otherwise have been furnished. See 438 F. 3d, at 1213-1214. But, for an FBI agent whose life may be threatened during off-duty hours, providing security easily qualifies as a term, condition, or privilege of employment. Certainly, if the FBI had a policy of denying protection to agents of a particular race, such discrimination would be actiona
>>>

### Retrieved, rank 2: opinion 11385842, characters 10200 to 11200

<<<
) an adverse employment action; and (iv) circumstances surrounding that action giving rise to an inference of discrimination. See Norville v. Staten Island Univ. Hosp., 196 F.3d 89, 95 (2d Cir.1999); Chambers, 43 F.3d at 37.
A plaintiff raising a claim of retaliatory discharge has a similar burden of initially establishing a prima facie case of retaliation. See Wanamaker v. Columbian Rope Co., 108 F.3d 462, 465 (2d Cir.1997). “To make out a prima facie case of retaliation, an employee must show that the employee was engaged in protected activity; that the employer was aware of that activity; that the employee suffered adverse employment decisions; and that there was a causal connection between the protected activity and the adverse employment action.” Manoharan v. Columbia Univ. Coll. of Physicians & Surgeons, 842 F.2d 590, 593 (2d Cir.1988).
Generally speaking, a plaintiffs burden of establishing a prima facie case in the context of employment discrimination law is “minimal.” McGuinne
>>>

### Retrieved, rank 3: opinion 3732472, characters 20400 to 21400

<<<
 opposition to summary judgment). The dismissal of the hostile work environment claim is therefore affirmed.
B. Retaliation Claims
To prevail on a retaliation claim, “the plaintiff need not prove that her underlying complaint of discrimination had merit,” Lore v. City of Syracuse, 670 F.3d 127, 157 (2d Cir.2012), .but only that it was motivated by a “good faith, reasonable belief that the underlying employment practice was unlawful,” Reed v. A.W. Laurrence & Co., 95 F.3d 1170, 1178. (2d Cir.1996) (citation and internal quotation marks omitted). 23 The good faith and reasonableness of Kwan’s belief that she was subjected to discrimination are not at issue on this appeal.
Federal and state law retaliation claims are reviewed under the burden-shifting approach of McDonnell Douglas, 411 U.S. at 802-04, 93 S.Ct. 1817. See Hicks v. Baines, 593 F.3d 159, 164 (2d Cir.2010); Dawson, 398 F.3d at 216-17; Reed, 95 F.3d at 1177.
1.
Under the first step of the McDonnell Douglas framework, the plaint
>>>

### Retrieved, rank 4: opinion 1537717, characters 22100 to 23100

<<<
ve v. Sears, Roebuck & Co., 9 F.3d 1038, 1039 (2d Cir.1993). “To establish a prima facie case of retaliation, an employee must show ‘[1] participation in a protected activity known to the defendant; [2] an employment action disadvantaging the plaintiff; and [3] a causal connection between the protected activity and the adverse employment action.’ ” Quinn v. Green Tree Credit Corp., 159 F.3d 759, 769 (2d Cir.1998) (quoting Tomka v. Seiler Corp., 66 F.3d 1295, 1308 (2d Cir.1995)). The McDonnell Douglas burden shifting analysis used in claims of discrimination in violation of Title VII also applies to retaliation claims brought pursuant to Title VII. See Reed v. A.W. Lawrence & Co., 95 F.3d 1170, 1178 (2d Cir.1996). The same standards and burdens apply to claims of retaliation in violation of the ADEA. Schnabel, 232 F.3d at 87 (stating that ADEA claims are analyzed under the same framework as claims brought pursuant to Title VII).
Terry contends that his retaliation claim is supported by 
>>>

### Retrieved, rank 5: opinion 2922917, characters 51850 to 52850

<<<
on claim need not prove the merits of the underlying discrimination complaint, but only that a reasonable person in these circumstances would have concluded that the employer was engaging in discriminatory conduct. Id. at 344. Here, LeBoon's belief was not clearly unreasonable, although the terminated co-worker had taken an unauthorized day off immediately before being fired.
LeBoon also claims that she complained to Featherman and others about six months before her termination about the firing of an employee who may have had a speech impediment, custodian Troy Rollman. There is no support for this in the record beyond Le-Boon’s own testimony; in any event, any claim of retaliation based on this alleged complaint would fail for the same reasons as the claim related to the termination of LeBoon's African-American coworker.
. Although an examination of the employer’s proffered legitimate reason for the adverse action is frequently delayed until the second and third parts of the familiar 
>>>

### Retrieved, rank 6: opinion 3784653, characters 10200 to 11200

<<<
parently did nothing more to indicate to the district court that she was pursuing the direct method of establishing her retaliation claim. Because we find that Weber has waived her discrimination and retaliation arguments under the direct method of proof, we do not address these arguments on appeal. Weber does not argue on appeal her retaliation claim under the indirect method, so the only claim left for us to consider is her discrimination claim under the indirect method of proof.
B. Discrimination
Under the indirect method of proof, Weber must establish a prima facie case of sex discrimination by producing competent evidence that (1) she is a woman, (2) she suffered an adverse employment action, (3) she was meeting URA’s legitimate business expectations, and (4) a similarly situated man was treated more favorably. See LaFary v. Rogers Group, Inc., 591 F.3d 903, 907 (7th Cir.2010). If she establishes a prima facie case, the burden shifts to URA to show a legitimate, non-discriminatory
>>>

### Retrieved, rank 7: opinion 2922917, characters 51000 to 52000

<<<
ing of her coworkers, LeBoon need not prove that retaliation was the sole reason for the LJCC’s decision; she must prove, however, that it was a determinative factor of the employment decision, meaning that she would not have been terminated but for her protected activity. Watson v. SEPTA, 207 F.3d 207, 215 (3d Cir.2000); Caver v. City of Trenton, 420 F.3d 243, 267 (3d Cir.2005).
. Protected activity for purposes of a prima facie case of retaliation does not mean a formal action against the employer. “Opposition” to discrimination under the retaliation provision "can take the form of informal protests of discriminatory employment practices, including making complaints to management.” Moore v. City of Philadelphia, 461 F.3d 331, 343 (3d Cir.2006) (internal citation and quotation marks omitted.) In addition, the plaintiff making a retaliation claim need not prove the merits of the underlying discrimination complaint, but only that a reasonable person in these circumstances would have con
>>>

### Retrieved, rank 8: opinion 3732472, characters 46750 to 47750

<<<
lt with an age discrimination claim, this approach applies to retaliation claims as well. In conducting this “case-by-case” analysis, “[t]he relevant factors ... ‘include the strength of the plaintiffs prima facie case, the probative value of the proof that the employer’s explanation is false, and any other evidence that supports [or undermines] the employer’s case.’ ” James v. N.Y. Racing Ass’n, 233 F.3d 149, 156 (2d Cir.2000) (third alteration in original) (quoting Reeves, 530 U.S. at 148-49, 120 S.Ct. 2097).
First, Kwan’s prima facie case was particularly weak. To establish a prima facie case of retaliation under Title VII, she was obligated to demonstrate that: (1) she was engaged in an activity protected under Title VII; (2) her employer was aware of her participation in the protected activity; (3) the employer took adverse action against her; and (4) a causal connection existed between the protected activity and the adverse action. See Gordon v. New York City Bd. of Educ., 232 F.
>>>

### Retrieved, rank 9: opinion 3542188, characters 24650 to 25650; this opinion holds a gold span

<<<
nt, Araujo’s evidence is entirely circumstantial, and he does not provide any evidence about NJT’s motive. But direct evidence is not required. See Desert Palace, Inc. v. Costa, 539 U.S. 90, 100, 123 S.Ct. 2148, 156 L.Ed.2d 84 (2003) (noting, in the context of Title YII employment discrimination cases, that “[cjircumstantial evidence is not only sufficient, but may also be more certain, satisfying and persuasive than direct evidence”). Thus, Araujo is not required to provide evidence of motive. See Marano, 2 F.3d at 1141 (noting, in a case under the Whistleblower Protection Act, that an employee “need not demonstrate the existence of a retaliatory motive on the part of the employee taking the alleged prohibited personnel action in order to establish that his disclosure was a contributing factor to the personnel action” (emphasis in original)).
Viewing the facts favorably to Araujo, a reasonable jury could find that Meade decided not to drug test Araujo on February 25, 2008 because he d
>>>

### Retrieved, rank 10: opinion 1537717, characters 21250 to 22250

<<<
for being quarrelsome. Defendants, however, have not come forward with evidence as to what about the other employees made them better qualified; whether or not Terry had a reputation for being quarrelsome is disputed. Accordingly, a reasonable fact-finder could conclude that defendants’ stated reason was a pretext for unlawful discrimination. Therefore, summary judgment should not have been granted to defendants.
B. Retaliation Claims
Title VII makes it unlawful for an employer to discriminate against an employee “because he has made a charge, testified, assisted, or participated in any manner in an investigation, proceeding, or hearing under this subchapter.” 42 U.S.C. § 2000e-3(a). Title VII is violated when “a retaliatory motive plays a part in adverse employment actions toward an employee, whether or not it was the sole cause.” Cosgrove v. Sears, Roebuck & Co., 9 F.3d 1038, 1039 (2d Cir.1993). “To establish a prima facie case of retaliation, an employee must show ‘[1] participation
>>>

## q-4345377

**Query:** In a sale-and-leaseback dispute, may the IRS deny deductions merely because the taxpayer considered the tax benefits when structuring the deal?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 2 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: rank 18 of 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0625.

### Gold span 1 of 1: opinion 2991, characters 28314 to 28467, mined

ns it would have as the owner of the building, those deductions would have been equally available to Worthen had it retained title to the building. The Government so concedes. Tr. of Oral Arg. 22-23. [[The fact that favorable tax consequences were taken into account by Lyon on entering into the transaction is no reason for disallowing those consequences]]. We cannot ignore the reality that the tax laws affect the shape of nearly every business transaction. See Commissioner v. Brown, 380 U. S. 563, 579-580 (1965) (Harlan, J., concurring). Lyon is not a

### Retrieved, rank 1: opinion 2991, characters 34000 to 35000; this opinion holds a gold span

<<<
here is a genuine multiple-party transaction with economic substance which is compelled or encouraged by business or regulatory realities, is imbued with tax-independent considerations, and is not shaped solely by tax-avoidance features that have meaningless labels attached, the Government should honor the allocation of rights and duties effectuated by the parties. Expressed another way, so long as the lessor retains significant and genuine attributes of the traditional lessor status, the form of the transaction adopted by the parties governs for tax purposes. What those attributes are in any particular case will necessarily depend upon its facts. It suffices to say that, as here, a sale-and-leaseback, in and of itself, does not necessarily operate to deny a taxpayer’s claim for deductions.
The judgment of the Court of Appeals, accordingly, is reversed.
It is so ordered.
Mr. Justice White dissents and would affirm the judgment substantially for the reasons stated in the opinion in the 
>>>

### Retrieved, rank 2: opinion 2991, characters 45050 to 46050; this opinion holds a gold span

<<<
of the other arrangments being promoted at the time. See, e. g., Zeitlin, Tax Planning in Equipment-Leasing Shelters, 1969 So. Cal. Tax Inst. 621; Marcus, Real Estate Purchase-Leasebacks as Secured Loans, 2 Real Estate L. J. 664 (1974).
See generally Commissioner v. Danielson, 378 F. 2d 771 (CA3), cert. denied, 389 U. S. 858 (1967), on remand, 50 T. C. 782 (1968); Levinson v. Commissioner, 45 T. C. 380 (1966); World Publishing Co. v. Commissioner, 299 F. 2d 614 (CA8 1962); Northwest Acceptance Corp. v. Commissioner, 58 T. C. 836 (1972), aff’d, 500 F. 2d 1222 (CA9 1974); Cubic Corp. v. United States, 541 F. 2d 829 (CA9 1976).
Mr. Justice Stevens,
dissenting.
In my judgment the controlling issue in this case is the economic relationship between Worthen and petitioner, and matters such as the number of parties, their reasons for structuring the transaction in a particular way, and the tax benefits which may result, are largely irrelevant. The question whether a leasehold has been created 
>>>

### Retrieved, rank 3: opinion 2991, characters 44200 to 45200; this opinion holds a gold span

<<<
 F. 2d 1194, 1198 (CA4 1974).
Lyon’s consolidated balance sheet on December 31, 1968, showed assets of $12,225,612, and total stockholders’ equity of $3,818,671 Of the assets, the sum of $2,674,290 represented its then investment in the Worthen building. App. 587-588.
Thus, the facts of this case stand in contrast to many others in which the form of the transaction actually created tax advantages that, for one reason or another, could not have been enjoyed had the transaction taken another form. See, e. g., Sun Oil Co. v. Commissioner, 562 F. 2d 258 (CA3 1977) (sale-and-leaseback of land between taxpayer and tax-exempt trust enabled the taxpayer to amortize, through its rental deductions, the cost of acquiring land not otherwise depreciable). Indeed, the arrangements in this case can hardly be labeled as tax-avoidance techniques in light of the other arrangments being promoted at the time. See, e. g., Zeitlin, Tax Planning in Equipment-Leasing Shelters, 1969 So. Cal. Tax Inst. 621; Mar
>>>

### Retrieved, rank 4: opinion 4028824, characters 82450 to 83450

<<<
ecting actual economic consequences and that the purported losses were not allowable for federal tax purposes.
Killingsworth v. Commissioner of Internal Revenue
Killingsworth v. Commissioner of Internal Revenue, 864 F.2d 1214 (5th Cir.1989), involved a foreign metal commodities straddle designed to produce ordinary losses for use against unrelated ordinary income. The Fifth Circuit agreed with the IRS, observing that the transactions at issue “ ‘consisted of nothing more than the sale for a fee of tax deductions to American taxpayers. An examination of the record likewise leads us to the conclusion that the transactions had no real economic effect on the taxpayers other than the conferenee of tax advantages.’ ” Id., at 1218-19.
Killingsworth demonstrates that the IRS has a history of rejecting tax deductions from transactions which are entered into for the purpose of generating losses for use against gains from other, unrelated transactions, or against unrelated ordinary income. In the
>>>

### Retrieved, rank 5: opinion 2991, characters 27200 to 28200; this opinion holds a gold span

<<<
ecoup its investment before it must negotiate again with Worthen regarding the ground lease. There are simply too many contingencies, including variations in the value of real estate, in the cost of money, and in the capital structure of Worthen, to permit the conclusion that the parties intended to enter into the transaction as structured in, the audit and according to- which the Government now urges they be taxed.
It is not inappropriate to note that the Government is likely to lose little revenue, if any, as a result of the shape given the transaction by the parties. No deduction was created that is not either matched by an item of income or that would not have been available to one of the parties if the transaction had been arranged differently. While it is true that Worthen paid Lyon less to induce it to enter into the transaction because Lyon anticipated the benefit of the' depreciation deductions it would have as the owner of the building, those deductions would have been equall
>>>

### Retrieved, rank 6: opinion 2991, characters 11050 to 12050; this opinion holds a gold span

<<<
 that the sale-and-leaseback arrangement was a financing transaction in which Lyon loaned Worthen $500,000 and acted as a conduit for the transmission of principal and interest from Worthen to New York Life.
All this resulted in a total increase of $497,219.18 over Lyon’s reported income for 1969, and a deficiency in Lyon’s federal income tax for that year in the amount of $236,596.36. The Commissioner assessed that amount, together with interest of $43,790.84, for a total of $280,387.20
Lyon paid the assessment and filed a timely claim for its refund. The claim was denied, and this suit, to recover the amount so paid, was instituted in the United States District Court, for the Eastern District of Arkansas within the time allowed by 26 U. S. C. § 6532 (a) (1).
After trial without a jury, the District Court, in a memorandum letter-opinion setting forth findings and conclusions, ruled in Lyon’s favor and held that its claimed deductions were allowable. 75-2 USTC ¶[ 9545 (1975), 36 AFTR 2
>>>

### Retrieved, rank 7: opinion 4028824, characters 41650 to 42650

<<<
eps with no Title 26 U.S.C. § 754 election in effect at any relevant time. The transaction described in this Notice, like the FOCns steps in the instant case, was a straddle, a tiered partnership structure, with a transitory partner, all designed to allow an interested taxpayer at some point to follow the prearranged steps and claim a permanent non-economic loss. The IRS gave notice of its intent to challenge the purported tax benefits from this type transaction on a number of grounds. In relevant part, these grounds included (1), the partnership anti-abuse rule contained in § 1.701 — 2(b) of the Income Tax Regulations which usually disallows any deduction claimed by the taxpayer upon the termination of the loss leg of the straddle. See § 1.701 — 2(d); (2), Title 26 U.S.C. § 988 (governing treatment of foreign currency gains or losses attributable to a forward contract, futures contract or option); and (3), the judicial doctrines applicable to this dispute, including the step transacti
>>>

### Retrieved, rank 8: opinion 9217247, characters 137700 to 138700

<<<
ce” in the sale/leaseback transaction was the critical objective measurement demonstrating the taxpayer could not reasonably have expected to recoup his investment. Id. at 149. Importantly, the Second Circuit rejected the taxpayer’s contentions that (1) the relevant standard for determining economic substance is whether the transaction may cause any change in the economic positions of the parties (other than tax savings) and (2) that where a transaction changes the beneficial and economic rights of the parties it cannot be a sham. See id. at 147-48. Rather, the Second Circuit held that the Commissioner could properly focus on objective economic factors and “concern that [the taxpayer’s] entry into the transaction was motivated by tax consequences and not by business or economic concerns,” id. at 148, without having to prove or contend that the taxpayer did not become the owner of the computer equipment he purchased and subsequently leased.
The Second Circuit’s decision in Goldstein v. 
>>>

### Retrieved, rank 9: opinion 9217247, characters 108800 to 109800

<<<
and a Nobel Prize winner in 2001 for his work on the economics of information, to opine on whether real economic value was created in the process of the CHIPS, TRIPS, or OTC/Long Term/UBS/B & B transactions. The Court examines only Dr. Stiglitz’ views on whether there was any economic explanation for the OTC/Long Term/UBS/B & B transactions apart from the tax benefits.
Dr. Stiglitz testified about potential hidden transaction costs in connection with OTC’s contributions to LTCP. He started with the premise that a legitimate tax deduction, for example deductions associated with true leases, have an economic value that is assigned by the market and for which market actors ought to pay. In attempting therefore to determine why Long Term ostensibly did not have to pay compensation for the tax benefits obtained from OTC, Dr. Stiglitz came up with two theories: either the market considered the tax deduction so likely to be questioned and to invite penalties that it assigned á value of $0 to 
>>>

### Retrieved, rank 10: opinion 11126560, characters 8500 to 9500

<<<
dditions to tax pursuant to I.R.C. § 6653(a)(2) in amounts equal to fifty percent of the statutory interest on his deficiencies, as well as increased interest on underpayments attributable to tax-motivated transactions pursuant to I.R.C. § 6621(c).
II
In inquiring whether taxpayer’s deductions were properly disallowed, we look past the form of the transactions at issue and examine their substance. We conclude the Tax Court properly determined that the Merit trades were intended as generators of tax benefits, not of economic profits. See Leema Enters., slip op. at 45 (“[T]he substance of the Merit transactions did not reflect their form. The form was the investment in financial products; the substance was the production of tax deductions.”).
A. Economic Substance
When examining a finding that a transaction lacks economic substance, this Court reviews findings of fact for clear error and the lower court’s ultimate legal determinations de novo. See James v. Comm’r, 899 F.2d 905, 909 (10th
>>>

## q-4345528

**Query:** If a patent does not qualify as a covered business method patent, can a petitioner frame its petition so that the patent board gains power to invalidate it in that transitional review?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 20 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: rank 13 of 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0000.

### Gold span 1 of 1: opinion 4276845, characters 33755 to 33838, mined

 put a time limit (eight years) on the PTAB’s authority under that regime. This requirement defines the-PTAB’s authority to invalidate under § 18. If a particular patent is not a CBM patent, there is [[no proper pleading that could be filed to bring it within the PTAB’s § 18 authority]].
In so concluding, we need not and do not consider all of the various determinations the PTAB may make to initiate proceedings and which may constitute limits on ultimate invalidation authority, revi

### Retrieved, rank 1: opinion 4276845, characters 106250 to 107250; this opinion holds a gold span

<<<
t on the Board’s authority to institute review. Section 18 states that “[t]he Director may institute a transitional proceeding only for a patent that is a covered business method patent.” AIA § 18(a)(1)(E). The statute then expressly bars our review of the institution decision: “The determination by the Director whether to institute a post-grant review under this section shall be final and nonappealable.” 35 U.S.C. § 324(e). Thus, under the plain language of the statute, the Board has unreviewable authority to decide whether a patent is a “covered business method patent.”
The majority proposes that if we call the CBM requirement something else — not only a limit on the Board’s authority to institute review, as the statute says, but also a limit on the Board’s ultimate authority to invalidate the patent — then we can review the issue. But our task is to apply the language of the statute, not to rewrite it. And the language of the statute expressly ties the CBM requirement to the Board’s
>>>

### Retrieved, rank 2: opinion 4276845, characters 95200 to 96200; this opinion holds a gold span

<<<
thod patent.” Our review of that question is barred by the plain language, structure, and purpose of the post-grant review provisions; and by our recent precedent interpreting an identical statutory bar on review in the inter partes review provisions. I cannot agree with the majority’s evasion of the statutory bar by its mere reframing of the issue for review as a question of the Board’s “ultimate authority to invalidate,” rather than the Board’s authority to ■ institute. That approach defeats Congress’s clearly expressed intent. And the majority offers no compelling reason why its approach is desirable, other than its appetite for arrogating to the court the Board’s statutory authority to finally decide which patents are “covered business method patent[s]” suitable for review. Because the statute precludes review of the Board’s institution decision that Versata’s patent is a “covered business method patent,” I respectfully dissent-in-part.
I
At the outset, it is important to note that
>>>

### Retrieved, rank 3: opinion 4276845, characters 107950 to 108950; this opinion holds a gold span

<<<
the CBM requirement as a limit on the Board’s authority to invalidate. Cf. Timken U.S. Corp. v. United States, 421 F.3d 1350, 1357 (Fed.Cir.2005) (“Not every agency violation of a statutory command results in the sanction of invalidating the agency action taken pursuant to the statute.”). To the extent that statement is accurate, it is only-because the statute provides that the Board “may institute a transitional proceeding only for a patent that is a covered business method patent.” AIA § 18(a)(1)(E). And any limit on the Board’s authority to institute review is indirectly a limit on its authority to invalidate a patent: If the Board cannot institute review in the first place, it cannot issue a final written decision.
This indirect relationship, however, cannot be enough to find that Congress intended this court to review an institution requirement as a limit on the Board’s ultimate authority to invalidate. Taken to its logical conclusion, this approach would eviscerate § 324(e) in th
>>>

### Retrieved, rank 4: opinion 4276845, characters 107100 to 108100; this opinion holds a gold span

<<<
our task is to apply the language of the statute, not to rewrite it. And the language of the statute expressly ties the CBM requirement to the Board’s unreviewable decision to institute, not the Board’s ultimate authority to invalidate. By using different language than that which Congress employed, the majority expands the scope of our review to include the same substantive issue— whether a patent is a “covered business method patent” — that Congress barred from review in § 324(e).
The majority fails to identify a statutory basis for its proposed reframing of the issue. It summarily declares, without any supporting citation, that the CBM requirement should be treated as a limit on the Board’s authority to invalidate because it “defines the PTAB’s authority to invalidate under § 18.” Maj. Op. at 1320. But nowhere does the statute describe the CBM requirement as a limit on the Board’s authority to invalidate. Cf. Timken U.S. Corp. v. United States, 421 F.3d 1350, 1357 (Fed.Cir.2005) (“No
>>>

### Retrieved, rank 5: opinion 4276845, characters 119000 to 119965; this opinion holds a gold span

<<<
t is why when addressing the issue, Congress plainly said that the Board’s determination was “final” and “nonap-pealable.” And nothing in the statute suggests § 324(e) applies with less force to the CBM requirement than any other institution requirements for § 18 reviews. We should not, therefore, employ an unwarranted technical distinction to find authority to review the Board’s initial assessment that a patent is a “covered business method patent.”
Because we do not have jurisdiction to review the Board’s determination that Ver-sata’s patent is a “covered business method patent,” AIA § 18(d), I respectfully dissent-in-part.
. Indeed, Congress likely intended the term "covered business method patent” not as a limitation on the Board’s invalidation authority, but as a means of focusing the Board’s resources on “low-quality business[-]method patents,’’ which were of central concern in passing the AIA. 157 Cong. Rec. 9952 (2011) (remarks of Rep. Grimm).
>>>

### Retrieved, rank 6: opinion 4276845, characters 109650 to 110650; this opinion holds a gold span

<<<
thod patent” is a limit on the Board’s institution decision. That is how the plain language of the statute frames the CBM requirement, not as a limit on the Board’s ultimate authority to invalidate. The majority’s reframing of the issue, while perhaps an interesting academic exercise, is plainly inconsistent with congressional intent. There is clear and convincing evidence that Congress intended § 324(e) to bar review of the Board’s institution decisions at all times. And there is no evidence that Congress intended to exclude from this provision the institution decision of whether the patent is a “covered business method patent.” Accordingly, I conclude that § 324(e) precludes our review of whether Versata’s patent is a “covered business method patent.”
II
The majority’s interpretation of § 324(e) to permit review of whether Versata’s patent is a “covered business method patent” directly conflicts with our precedential decision in In re Cuozzo Speed Technologies, LLC, No. 14-1301, 793 
>>>

### Retrieved, rank 7: opinion 4276845, characters 105400 to 106400; this opinion holds a gold span

<<<
nstitute, and does not revisit the issue during the merits phase. Thus, § 324(e) precludes review of the Board’s covered-business-method determination in this appeal.
B
The majority agrees that § 324(e) bars review of the Board’s decision to institute even after a final written decision. Maj. Op. at 1315 (“[T]he statute expressly instructs that we may not [review the decision to institute].”). But the majority refuses to end the inquiry with Congress’s plainly expressed intent. To keep the final say over the meaning of “covered business method patent,” the majority reframes the issue as a “limit on [the Board’s] invalidation authority under § 18,” which falls outside the scope of § 324(e). Maj. Op. at 1320. I cannot agree with this approach.
The statute describes the “covered business method patent” requirement (CBM requirement) as a limit on the Board’s authority to institute review. Section 18 states that “[t]he Director may institute a transitional proceeding only for a patent that 
>>>

### Retrieved, rank 8: opinion 4276845, characters 39950 to 40950; this opinion holds a gold span

<<<
ng the PTAB authority to invalidate the patent at issue in the IPR. Id. at 1273-74. The alleged error in initiation was “irrelevant” because it was like the error that was “washed clean” in Hiniker. Id. The court in Cuozzo did not rule on or have before it an asserted violation of a limit on the PTAB’s ultimate authority to invalidate that could not have been cured by a proper pleading.
For the foregoing reasons, we hold that we have authority to review whether the '350 patent is within the PTAB’s § 18 authority.
Issue Number 2 — Is the '350 Patent a “Covered Business Method Patent”?
AIA section 18 establishes a post-grant review proceeding “for review of the validity of covered business method patents.” § 18(a)(1). In case anyone wished to argue the question, Congress left no doubt about the scope of § 18: “The Director may institute a transitional proceeding [under § 18] only for a patent that is a covered business method patent.” § 18(a)(1)(E).
The statute defines a “covered busines
>>>

### Retrieved, rank 9: opinion 4276845, characters 108800 to 109800; this opinion holds a gold span

<<<
requirement as a limit on the Board’s ultimate authority to invalidate. Taken to its logical conclusion, this approach would eviscerate § 324(e) in the context of an appeal from a final written decision. All aspects of the Board’s decision to institute would be fair game for review, because all statutory limits on the institution decision are also indirect limits on the Board’s final authority to invalidate. As a result, § 324(e) would only bar review of the Board’s decision to institute in an interlocutory appeal, before the final decision has issued. The majority agrees that § 324(e) is not so limited. Thus, the majority cannot justify treating the CBM requirement as a limit on the Board’s ultimate authority to invalidate solely because that requirement limits the Board’s authority to institute.
The requirement of a “covered business method patent” is a limit on the Board’s institution decision. That is how the plain language of the statute frames the CBM requirement, not as a limit 
>>>

### Retrieved, rank 10: opinion 4276845, characters 104550 to 105550; this opinion holds a gold span

<<<
 we must interpret § 324(e) according to its plain language to bar review of the decision to institute even after a final written decision on the merits.
In sum, the plain language, structure, and purpose of the post-grant review provisions provide clear and convincing evidence that Congress did not intend to limit § 324(e) to interlocutory appeals. Congress intended § 324(e) to bar review of the Board’s institution decisions at any time, even on appeal from the final written decision. One such decision is whether the patent challenged is a “covered business method patent.” America Invents Act (AIA), Pub.L. No. 112-29, § 18(a)(1)(E), 125 Stat. 284, 330 (2011) (“The Director may institute a transitional proceeding only for a patent that is a covered business method patent.”). The Board makes this determination. as part of its decision to institute, and does not revisit the issue during the merits phase. Thus, § 324(e) precludes review of the Board’s covered-business-method determination
>>>

## q-4346144

**Query:** Do courts defer to the immigration appeals board's reading of the drug paraphernalia removal ground when that reading yields illogical results?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 24 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: rank 18 of 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0667.

### Gold span 1 of 1: opinion 12589908, characters 16457 to 16548, mined

I. & N. Dec. 118. The incongruous upshot is that an alien is not removable for possessing a substance controlled only under Kansas law, but he is removable for using a sock to contain that substance. [[Because it makes scant sense, the BIA's interpretation, we hold, is owed no deference under]] the doctrine described in Chevron U.S.A. Inc. v. Natural Resources Defense Council, Inc., 467 U.S. 837, 843, 104 S.Ct. 2778, 81 L.Ed.2d 694 (1984).
III
Offering an addition to the BIA's rationale, th

### Retrieved, rank 1: opinion 12589908, characters 17000 to 18000; this opinion holds a gold span

<<<
1000. The Eighth Circuit's analysis, however, scarcely explains or ameliorates the BIA's anomalous separation of paraphernalia possession offenses from drug possession and distribution offenses.
Apparently recognizing this problem, the Government urges, as does the dissent, that the overlap between state and federal drug schedules supports the removal of aliens convicted of any drug crime, not just paraphernalia offenses. As noted, § 1227(a)(2)(B)(i) authorizes the removal of any alien "convicted of a violation of ... any law or regulation of a State, the United States, or a foreign country relating to a controlled substance (as defined in [ § 802 ] )." According to the Government, the words "relating to" modify "law or regulation," rather than "violation." Brief for Respondent 25-26 (a limiting phrase ordinarily modifies the last antecedent). Therefore, the Government argues, aliens who commit "drug crimes" in States whose drug schedules substantially overlap the federal schedules are
>>>

### Retrieved, rank 2: opinion 12589908, characters 0 to 1000; this opinion holds a gold span

<<<
Justice GINSBURG delivered the opinion of the Court.
This case requires us to decide how immigration judges should apply a deportation (removal) provision, defined with reference to federal drug laws, to an alien convicted of a state drug-paraphernalia misdemeanor.
Lawful permanent resident Moones Mellouli, in 2010, pleaded guilty to a misdemeanor offense under Kansas law, the possession of drug paraphernalia to "store, contain, conceal, inject, ingest, inhale or otherwise introduce a controlled substance into the human body." Kan. Stat. Ann. § 21-5709(b)(2) (2013 Cum. Supp.). The sole "paraphernalia" Mellouli was charged with possessing was a sock in which he had placed four orange tablets. The criminal charge and plea agreement did not identify the controlled substance involved, but Mellouli had acknowledged, prior to the charge and plea, that the tablets were Adderall. Mellouli was sentenced to a suspended term of 359 days and 12 months' probation.
In February 2012, several months a
>>>

### Retrieved, rank 3: opinion 12589908, characters 13600 to 14600; this opinion holds a gold span

<<<
l." Id., at 121. The BIA rejected the argument that a paraphernalia conviction should not count at all because it targeted implements, not controlled substances. Id., at 120. It then reasoned that a paraphernalia conviction "relates to" any and all controlled substances, whether or not federally listed, with which the paraphernalia can be used. Id., at 121. Under this reasoning, there is no need to show that the type of controlled substance involved in a paraphernalia conviction is one defined in § 802.
The Immigration Judge in this case relied upon Martinez Espinoza in ordering Mellouli's removal, quoting that decision for the proposition that " 'the requirement of a correspondence between the Federal and State controlled substance schedules, embraced by Matter of Paulus ... has never been extended' " to paraphernalia offenses. App. to Pet. for Cert. 32 (quoting Martinez Espinoza, 25 I. & N. Dec., at 121 ). The BIA affirmed, reasoning that Mellouli's conviction for possession of drug 
>>>

### Retrieved, rank 4: opinion 12589908, characters 15300 to 16300; this opinion holds a gold span

<<<
 at 1690. Statutes should be interpreted "as a symmetrical and coherent regulatory scheme." FDA v. Brown & Williamson Tobacco Corp., 529 U.S. 120, 133, 120 S.Ct. 1291, 146 L.Ed.2d 121 (2000) (internal quotation marks omitted). The BIA, however, has adopted conflicting positions on the meaning of § 1227(a)(2)(B)(i), distinguishing drug possession and distribution offenses from offenses involving the drug trade in general, with the anomalous result that minor paraphernalia possession offenses are treated more harshly than drug possession and distribution offenses. Drug possession and distribution convictions trigger removal only if they necessarily involve a federally controlled substance, see Paulus, 11 I. & N. Dec. 274, while convictions for paraphernalia possession, an offense less grave than drug possession and distribution, trigger removal whether or not they necessarily implicate a federally controlled substance, see Martinez Espinoza, 25 I. & N. Dec. 118. The incongruous upshot is
>>>

### Retrieved, rank 5: opinion 3741210, characters 0 to 1000

<<<
Opinion by Judge FISHER; Partial Concurrence and Partial Dissent by Judge REINHARDT.
OPINION
FISHER, Circuit Judge:
Hernán Ismael Delgado petitions for review of a decision of the Board of Immigration Appeals (BIA) ordering him removed to his native El Salvador. The BIA affirmed the immigration judge’s (IJ) ruling that Delgado was ineligible for asylum, withholding of removal and withholding under the Convention Against Torture (CAT) because he had been “convicted of a particularly serious crime” — driving under the influence (DUI). 8 U.S.C. §§ 1158(b)(2)(A)(ii), 1231(b)(3)(B)(ii). The BIA also ruled that Delgado was ineligible for deferral of removal under CAT because he failed to prove a likelihood of future torture. We grant the petition in part, deny it in part and remand to the BIA. We hold as follows:
First, we hold that we have jurisdiction to review the BIA’s determination that an alien has been convicted of a “particularly serious crime” and is therefore ineligible for withhol
>>>

### Retrieved, rank 6: opinion 12447673, characters 16150 to 17150

<<<
icit in defining the removal consequence for Padilla’s conviction. See 8 U.S.C. § 1227(a)(2)(B)(i) “Any alien who at any time after admission has been convicted of a violation of (or a conspiracy or attempt to violate) any law or regulation of a State, the United States, or a foreign country relating to a controlled substance . . . , other than a single offense involving possession for one’s own use of 30 grams or less of marijuana, is deportable”). Padilla’s counsel could have easily determined that his plea would make him eligible for deportation simply from reading the text of the statute, which addresses not some broad classification of crimes but specifically commands removal for all controlled substances convictions except for the most trivial of marijuana possession offenses. Instead, Padilla’s counsel provided him false assurance that his conviction would not result in his removal from this country. This is not a hard case in which to find deficiency:
[559 U.S. 369]
The consequ
>>>

### Retrieved, rank 7: opinion 2538769, characters 5950 to 6950

<<<
esponse on appeal is that this case should be remanded to the BIA so that it has “an opportunity to decide [this] question and any related issues in the first instance.”
B
The government must prove by “clear, unequivocal,' and convincing evidence that the facts alleged as grounds of [removability] are true.” Gameros-Hernandez v. INS, 883 F.2d 839, 841 (9th Cir.1989) (citing Woodby v. INS, 385 U.S. 276, 286, 87 S.Ct. 483, 17 L.Ed.2d 362 (1966)). In this case, Ruiz-Vidal was charged with removability on the basis of his conviction of a controlled substance offense. 8 U.S.C. § 1227(a)(2)(B)(i). That section provides:
Any alien who at any time after admission has been convicted of a violation of (or a conspiracy or attempt to violate) any law or regulation of a State, the United States, or a foreign country relating to a controlled substance (as defined in section 802 of Title 21 [Section 102 of the CSA]), other than a single offense involving possession for one’s own use of 30 grams or le
>>>

### Retrieved, rank 8: opinion 12589908, characters 6800 to 7800; this opinion holds a gold span

<<<
or designed for use " in connection with various drug-related activities. § 863(d) (emphasis added). In 19 States as well, the conduct for which Mellouli was convicted-use of a sock to conceal a controlled substance-is not a criminal offense. Brief for National Immigrant Justice Center et al. as Amici Curiae 7. At most, it is a low-level infraction, often not attended by a right to counsel. Id., at 9-11.
The Eighth Circuit denied Mellouli's petition for review. 719 F.3d 995 (2013). We granted certiorari, 573 U.S. ----, 134 S.Ct. 2873, 189 L.Ed.2d 831 (2014), and now reverse the judgment of the Eighth Circuit.
II
We address first the rationale offered by the BIA and affirmed by the Eighth Circuit, which differentiates paraphernalia offenses from possession and distribution offenses. Essential background, in evaluating the rationale shared by the BIA and the Eighth Circuit, is the categorical approach historically taken in determining whether a state conviction renders an alien removable
>>>

### Retrieved, rank 9: opinion 12589908, characters 33150 to 34150; this opinion holds a gold span

<<<
ould be foreclosed by Congress' pointed word choice in the surrounding provisions. And given the logical upshot of the majority's interpretation, it is it even more understandable that it avoids offering an explicit exegesis. For unless the Court ultimately adopts the modified categorical approach for statutes, like the one at issue here, that define offenses with reference to "controlled substances" generally, and treats them as divisible by each separately listed substance, ante, at 1986, n. 4, its interpretation would mean that no conviction under a controlled-substances regime more expansive than the Federal Government's would trigger removal. Thus, whenever a State moves first in subjecting some newly discovered drug to regulation, every alien convicted during the lag between state and federal regulation would be immunized from the immigration consequences of his conduct. Cf. Brief for Respondent 10 (explaining that two of the nine nonfederally controlled substances on Kansas' sch
>>>

### Retrieved, rank 10: opinion 3851755, characters 0 to 1000

<<<
OPINION
BEA, Circuit Judge:
David Lopez-Cardona, a native and citizen of El Salvador, petitions for review of a decision by the Board of Immigration Appeals (“BIA”) affirming a decision of the Immigration Judge (“IJ”) to deny Lopez’s applications for withholding of removal under 8 U.S.C. § 1231(b)(3) (the Immigration and Nationality Act, the “INA”), and withholding and deferral of removal under the Convention Against Torture (“CAT”) under 8 C.F.R. §§ 1208.16-1208.18. We deny the petition.
Where, as here, the BIA adopts the IJ’s decision while adding some of its own reasoning, we review both decisions. Siong v. INS, 376 F.3d 1030, 1036 (9th Cir.2004). We review constitutional claims and questions of law de novo and review factual findings under the deferential substantial evidence standard, treating them as “conclusive unless any reasonable adjudicator would be compelled to conclude to the contrary.” 8 U.S.C. § 1252(b)(4)(B); INS v. Elias-Zacarias, 502 U.S. 478, 481 n. 1, 112 S.Ct. 812,
>>>

## q-4346232

**Query:** In patent law, is the test for whether an earlier publication teaches enough to anticipate a claim the same as the test for whether a patent's own specification adequately teaches the invention?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 14 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: rank 11 of 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0667.

### Gold span 1 of 1: opinion 8973747, characters 19205 to 19393, mined

by a prior art reference if the allegedly anticipatory disclosures cited as prior art are not enabled.” Elan Pharm., Inc. v. Mayo Found. for Med. Educ. & Research, 346 F.3d 1051, 1054 (Fed.Cir.2003). [[The standard for what constitutes proper enablement of a prior art reference for purposes of anticipation under section 102, however, differs from the enablement standard under section 112]]. In In re Hafner, 56 C.C.P.A. 1424, 410 F.2d 1403 (Cust. & Pat.App.1969), the court stated that “a disclosure lacking a teaching of how to use a fully disclosed compound for a specific, substantial u

### Retrieved, rank 1: opinion 8973747, characters 22100 to 23100; this opinion holds a gold span

<<<
in providing anti-tumor effects, while the patent contained data purporting to show the opposite. The court decided that the negative results reported in the article did not prevent the article from anticipating the patent given that “[n]ewly discovered results of known processes directed to the same purpose are not patentable because such results are inherent.” 236 F.3d at 1376. The court explained that “a reference is no less anticipatory if, -after disclosing the invention, the reference then disparages it. Thus, the question whether a reference ‘teaches away’ from the invention is inapplicable to an anticipation analysis.” Id. at 1378, quoting Celeritas Techs., Ltd. v. Rockwell Int’l Group, 150 F.3d 1354, 1361 (Fed.Cir.1998). The court added that “anticipation does not require actual performance of suggestions in a disclosure.” 246 F.3d at 1379.
In this case, the Board found (1) that in light of the state of the art at the time of the publication of EP ’383 in 1988, there was no re
>>>

### Retrieved, rank 2: opinion 8973747, characters 19550 to 20550; this opinion holds a gold span

<<<
osed compound for a specific, substantial utility or of how to use for such purpose a compound produced by a fully disclosed process is, under the present state of the law, entirely adequate to anticipate a claim to either the product or the process and, at the same time, entirely inadequate to support the allowance of such a claim.” Id. at 1405; see Schoenwald, 964 F.2d at 1124; In re Samour, 571 F.2d 559, 563-64 (Cust. & Pat.App.1978). The reason is that section 112 “provides that the specification must enable one skilled in the art to ‘use’ the invention whereas [section] 102 makes no such requirement as to an anticipatory disclosure.” Hafner, 410 F.2d at 1405; see 1 Donald S. Chisum, Chisum on Patents § 3.04[1][c] (2002); see also In re Cruciferous Sprout Litig., 301 F.3d 1343, 1349-52 (Fed.Cir.2002) (finding anticipation where applicant sought a patent based on a new use for a previously disclosed method).
Since Hafner, this court has continued to recognize that a prior art refere
>>>

### Retrieved, rank 3: opinion 3547224, characters 14450 to 15450

<<<
logic circuitry.” '034 Patent, col. 171. 22-col. 18 1. 3. Defendants argue that claim 9 of the '034 would have been anticipated or obvious at the time of invention in view of a 1995 article by Douglas Arduini (Arduini). Alternatively, Defendants assert the '034 Patent is not entitled to a priority date earlier than its filing date, and is therefore anticipated by a 2005 article by Seiya Abe.
Defendants’ expert, Dr. Mercer, opined at trial that Arduini anticipated the '034 Patent, but did not offer an opinion as to obviousness. Arduini discloses a “universal DC-DC converter” with a series of interchangeable components that can be put together to build a desired DCDC converter. J.A. at 6552. Arduini Figure 2 provides a specific exemplary system that teaches a plurality of non-isolating linear regulators, rather than the switching regulators required by claim 9 of the '034 Patent.
Defendants argue Arduini’s own teachings would have rendered obvious the differences between the claimed syst
>>>

### Retrieved, rank 4: opinion 4036702, characters 68850 to 69850

<<<
a printed publication that anticipated the '754 patent, Nordock will be granted summary judgment on the issue of anticipation.
Obviousness
Design patents are subject to the nonobviousness requirement of 35 U.S.C. § 103. See 35 U.S.C. § 171. “The ultimate inquiry ... is whether the claimed design would have been obvious to a designer of ordinary skill who designs articles of the type involved.” Apple, Inc. v. Samsung Elec. Co., Ltd., 678 F.3d 1314, 1329 (Fed.Cir.2012) (quoting Titan Tire Corp. v. Case New Holland, Inc., 566 F.3d 1372, 1380-81 (Fed.Cir.2009) (quoting Burling v. Spectrum Furniture Co., Inc., 101 F.3d 100, 103 (Fed.Cir.1996))). Apple, Inc., 678 F.3d at 1329, explains that to determine “whether ‘one of ordinary skill would have combined teachings of the pri- or art to create the same overall visual appearance as the claimed design,’ ” the finder of fact must employ a two-step process: First, “one must find a single reference, ‘a something in existence, the design characteri
>>>

### Retrieved, rank 5: opinion 4232454, characters 36550 to 37550

<<<
ed.Cir.1996) (emphasizing that the ambiguity of the prosecution history made it “unhelpful as an interpretive resource” for determining the meaning of a claim term). While the prosecution history of one patent in a chain may be used to construe the same term in both earlier and later issued related patents with the same specification, see Microsoft Corp. v. Multi-Tech Sys., Inc., 357 F.3d 1340, 1350 (Fed.Cir.2004), the court is unable to cite to a single case in which a statement made in prosecuting a later related patent was deemed sufficient, standing alone, to render an earlier issued patent indefinite. The prosecution history of the '847 patent cannot trump the disclosure in the specification of the '808 patent which, by describing the use of the SEC method, indicates to a skilled artisan that “molecular weight” means peak average molecular weight. See Vederi, LLC v. Google, Inc., 744 F.3d 1376, 1382 (Fed.Cir.2014) (emphasizing that “the specification is the single best guide to th
>>>

### Retrieved, rank 6: opinion 3859536, characters 24650 to 25650

<<<
ity based on anticipating prior art, then has the burden of going forward with evidence that there is such anticipating prior art, which in Gennum’s view means art that is prior to the 1995 application date of the '250 patent. See Ralston, 772 F.2d at 1573.
At that point TLC has the burden of going forward with evidence either that the prior art does not actually anticipate, or, as was attempted in this case, that it is not prior art because the asserted claim is entitled to the benefit of a filing date prior to the alleged prior art. See id. This requires TLC to show not only the existence of the earlier application, but why the written description in the earlier application supports the claim. In the context of the allegedly anticipating Elantec prior art, that means producing sufficient evidence and argument to show that an ancestor to the '250 patent, with a filing date prior to the Elantec date, contains a written description that supports all the limitations of claim 33, the clai
>>>

### Retrieved, rank 7: opinion 3859536, characters 12750 to 13750

<<<
, ¶ 1. In a situation like the one here, in which a patentee seeks the benefit of the filing date of an earlier filed application, compliance with the written description requirement may turn on whether the disclosure of the earlier application provides “adequate support” for the claims at issue. See Vas-Cath Inc. v. Mahurkar, 935 F.2d 1555, 1560 (Fed.Cir.1991). In this case, Gennum contended that claim 33 was entitled to an effective filing date of 1995 because the only written description support in the '250 patent for claim 33 is found in the new matter that was added in 1995. Therefore, in Gennum’s view, the 1993 Elantec chips were anticipatory prior art rendering claim 33 invalid. TLC responded that the claims were entitled to a 1992 filing date, when the original '323 application was filed, because the written description of the '323 application provides adequate support for claim 33. Thus, TLC argued, the Elantec chips were not available as prior art to invalidate the claims.
In
>>>

### Retrieved, rank 8: opinion 12580976, characters 0 to 1000

<<<
Justice GINSBURG delivered the opinion of the Court.
The Patent Act requires that a patent specification "conclude with one or more claims particularly pointing out and distinctly claiming the subject matter which the applicant regards as [the] invention." 35 U.S.C. § 112, ¶ 2 (2006 ed.) (emphasis added). This case, involving a heart-rate monitor used with exercise equipment, concerns the proper reading of the statute's clarity and precision demand. According to the Federal Circuit, a patent claim passes the § 112, ¶ 2 threshold so long as the claim is "amenable to construction," and the claim, as construed, is not "insolubly ambiguous." 715 F.3d 891, 898-899 (2013). We conclude that the Federal Circuit's formulation, which tolerates some ambiguous claims but not others, does not satisfy the statute's definiteness requirement. In place of the "insolubly ambiguous" standard, we hold that a patent is invalid for indefiniteness if its claims, read in light of the specification delineating
>>>

### Retrieved, rank 9: opinion 8973747, characters 23800 to 24800; this opinion holds a gold span

<<<
verse the Board on that issue. Rasmus-son argues that EP ’383 discloses every limitation of SmithKline’s claims at issue in the interference. SmithKline does not expressly challenge that contention, and Ras-musson accordingly urges us to rule that SmithKline’s claims are anticipated. However, we consider that the preferable course is to allow the Board to resolve the anticipation question in the first instance. We therefore remand the case for the Board to.rule on anticipation in light of our enablement decision. In light of our decision on anticipation, we do not address Rasmusson’s argument that the Board erred in finding that SmithKline’s claims were not shown to have been obvious in light of EP ’383.
IV
Our determination that EP ’383 is an enabling reference has significant ramifications for Rasmusson’s ’296 patent application. Under section 102, an invention is not patentable if it was “described in a printed publication in this or a foreign country ... more than one year prior to
>>>

### Retrieved, rank 10: opinion 4036702, characters 68000 to 69000

<<<
chure for that leveler. Hahn has no document showing the Hafa dock leveler and knows of no other person who can corroborate his statement. See Carella v. Starlight Archery & Pro Line Co., 804 F.2d 135, 138 (Fed.Cir.1986) (“Although in some circumstances unsupported oral testimony can be sufficient to prove prior knowledge or use, it must be regarded with suspicion and subjected to close scrutiny.”).
Despite considering the undisputed facts regarding Hahn’s report of his observations at the Hannover trade show in the light most favorable to Systems, the record regarding the undated reference does not provide sufficient facts for a reasonable jury to conclude that the Crawford reference existed prior to November 2001. Since Systems has not presented sufficient evidence upon which a reasonable jury could find that the Crawford reference was a printed publication that anticipated the '754 patent, Nordock will be granted summary judgment on the issue of anticipation.
Obviousness
Design pate
>>>

## q-4346372

**Query:** When may a trial judge exclude a scientific expert's testimony because the conclusion does not follow closely enough from the underlying studies?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 51 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: not among the 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 2. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0000.

### Gold span 1 of 2: opinion 11471033, characters 15055 to 15142, mined

 either Daubert or the Federal Rules of Evidence requires a district court to admit opinion evidence that is connected to existing data only by the ipse dixit of the expert. A court may conclude that [[there is simply too great an analytical gap between the data and the opinion proffered.]] See Turpin v. Merrell Dow Pharmaceuticals, Inc., 959 F. 2d 1349, 1360 (CA6), cert. denied, 506 U. S. 826 (1992). That is what the District Court did here, and we hold that it did not abuse its discre

### Gold span 2 of 2: opinion 4226210, characters 9535 to 9855, added by hole filling

a “controlled” test for Requip, a drug that functions differently than other dopamine agonists. Finally, its authors conceded that the very “nature of the study precluded determination of causality.”
[[While “[w]e ... understand that in epidemiology hardly any study is ever conclusive, and we do not suggest that an expert must back his or her opinion with published studies that unequivocally support his or her conclusions,” here “there is simply too great an analytical gap between the data and the opinion proffered.”]] And the bases for the experts’ conclusions pass none of the applicable Daubert tests: that Requip causes problem gambling is not generally accepted, has not been subjected to peer review and publicat

### Retrieved, rank 1: opinion 9345637, characters 10200 to 11200

<<<
The trial court acts as a ‘gatekeeper’ to exclude expert testimony that is irrelevant or does not result from the application of reliable methodologies or theories to the facts of the case. Id. at 589-92, 113 S.Ct. 2786. In Daubert, the Supreme Court set forth a non-exclusive list of factors that district courts may use in evaluating expert testimony. Id. at 593-94, 113 S.Ct. 2786. The Court later emphasized that the Daubert inquiry is “a flexible one” and that the analysis will depend on the nature of the issue, the witness’s expertise, and the subject of the testimony. Kumho Tire Co. v. Carmichael, 526 U.S. 137, 150, 119 S.Ct. 1167, 143 L.Ed.2d 238 (1999). The Court also explained that the principles of Dau-bert apply not only to scientific testimony, but to all expert testimony. Id. at 149, 119 S.Ct. 1167.
In 2000, Rule 702 was amended in response to Daubert and cases applying it, including Kumho Tire. That rule now provides that an expert witness with “scientific, technical, or oth
>>>

### Retrieved, rank 2: opinion 3902577, characters 67150 to 68150

<<<
ony is the product of reliable principles and methods; and (d) the expert has reliably applied the principles and methods to the facts of the case.” Fed.R.Evid. 702. A district court’s exclusion of expert testimony is reviewed for abuse of discretion, and “[a] decision to admit or exclude expert scientific testimony is not an abuse of discretion unless it is ‘manifestly erroneous.’ ” Amorgianos v. Nat'l R.R. Passenger Corp., 303 F.3d 256, 265 (2d Cir.2002) (quoting McCulloch v. H.B. Fuller Co., 61 F.3d 1038, 1042 (2d Cir.1995)). “Further, an erroneous evidentiary ruling warrants a new trial only when ‘a substantial right of a party is affected,’ as when ‘a jury’s judgment would be swayed in a material fashion by the error.’ ” Lore v. City of Syracuse, 670 F.3d 127, 155 (2d Cir.2012) (quoting Arlio v. Lively, 474 F.3d 46, 51 (2d Cir.2007)).
The district court did not abuse its discretion in concluding that it lacked evidence that Dr. Lundquist’s testimony was based on established princi
>>>

### Retrieved, rank 3: opinion 4071059, characters 11900 to 12900

<<<
itted).
A. The Exclusion of Khrushchev’s Testimony
Federal Rule of Evidence 702 provides that “[a] witness who is qualified as an expert by knowledge, skill, experience, training, or education may testify in the form of an opinion” if his “scientific, technical, or other specialized knowledge will help the trier of fact to understand the evidence or to determine a fact in issue.” Fed.R.Evid. 702(a). This evidence, even if it passes the requirements of Rule 702, remains subject to Rule 403’s balancing test. See United States v. Pires, 642 F.3d 1, 12 (1st Cir.2011); see also Fed.R.Evid. 403 (permitting court to exclude relevant testimony if probative value is “substantially outweighed” by danger of, inter alia, unfair prejudice, confusion, or misleading jury).
The proponent of the evidence bears the burden of demonstrating its admissibility. See Harrison v. Sears, Roebuck & Co., 981 F.2d 25, 30 (1st Cir.1992). Accordingly, the proponent must explain to the trial judge why the expert’s te
>>>

### Retrieved, rank 4: opinion 11471033, characters 28900 to 29900; this opinion holds a gold span

<<<
th of an expert’s scientific conclusions, which is a matter for the jury. Because I am persuaded that the difference between methodology and conclusions is just as categorical as the distinction between means and ends, I do not think the statement that “conclusions and methodology are not entirely distinct from one another,” ante, at 146, either is accurate or helps us answer the difficult admissibility question presented by this record.
In any event, it bears emphasis that the Court has not held that it would have been an abuse of discretion to admit the expert testimony. The very point of today’s holding is that the abuse-of-diseretion standard of review applies whether the district judge has excluded or admitted evidence. Ante, at 142. And nothing in either Daubert or the Federal Rules of Evidence requires a district judge to reject an expert’s conclusions and keep them from the jury when they fit the facts of the case and are based on reliable scientific methodology.
Accordingly, w
>>>

### Retrieved, rank 5: opinion 9345637, characters 9350 to 10350

<<<
ot serve as the royalty base but could otherwise be relevant to a reasonable royalty calculation, and then reiterated its ruling in response to the defendants’ objection during trial. Finally, the district court reserved ruling prior to trial on the defendants’ motion in limine to exclude Fiorito’s testimony in toto on Daubert grounds. At the conclusion of Fiorito’s testimony, however, the defendants renewed their objection on Daubert grounds, which the district court clearly overruled at that time. Thus in each of these situations the defendants’ right to appeal the admission of Fiorito’s testimony was preserved.
B.
The landmark case of Daubert v. Merrell Dow Pharmaceuticals, Inc., 509 U.S. 579, 113 S.Ct. 2786, 125 L.Ed.2d 469 (1993), provides the analytical framework for determining the admissibility of expert testimony under Rule 702. The trial court acts as a ‘gatekeeper’ to exclude expert testimony that is irrelevant or does not result from the application of reliable methodologie
>>>

### Retrieved, rank 6: opinion 9345637, characters 12750 to 13750

<<<
endants’ modified systems would have been available at the time of a hypothetical royalty negotiation and whether the defendants promoted sales of their other products by distributing their infringing systems to feedlots free of charge or at a substantial loss. When, as here, the parties’ experts rely on conflicting sets of facts, it is not the role of the trial court to evaluate the correctness of facts underlying one expert’s testimony. We find the Advisory Committee note to Rule 702 instructive in this regard:
When facts are in dispute, experts sometimes reach different conclusions based on competing versions of the facts. The emphasis in the amendment on “sufficient facts or data” is not intended to authorize a trial court to exclude an expert’s testimony on the ground that the court believes one version of the facts and not the other.
See also Pipitone v. Biomatrix, Inc., 288 F.3d 239, 249-50 (5th Cir.2002) (holding that jury was entitled to hear expert testimony and decide whethe
>>>

### Retrieved, rank 7: opinion 11471033, characters 3400 to 4400; this opinion holds a gold span

<<<
 belief or unsupported speculation.” 864 P. Supp. 1310, 1326 (ND Ga. 1994). Their testimony was therefore inadmissible.
The Court of Appeals for the Eleventh Circuit reversed. 78 F. 3d 524 (1996). It held that “[b]ecause the Federal Rules of Evidence govérning expert testimony display a preference for admissibility, we apply a particularly stringent standard of review to the trial judge’s exclusion of expert testimony.” Id., at 529. Applying that standard, the Court of Appeals held that the District Court had erred in excluding the testimony of Joiner’s expert witnesses. The District Court had made two fundamental errors. First, it excluded the experts’ testimony because it “drew different conclusions from the research than did each of the experts.” The Court of Appeals opined that a district court should limit its role to determining the “legal reliability of proffered expert testimony, leaving the jury to decide the correctness of competing expert opinions.” Id., at 533. Second, the 
>>>

### Retrieved, rank 8: opinion 11471033, characters 24650 to 25650; this opinion holds a gold span

<<<
al of either the methodology or the conclusions of Joiner’s experts can be made on the basis of such an incomplete record is a question that I do not feel prepared to answer.
It does seem clear, however, that the Court has not adequately explained why its holding is consistent with Federal Rule of Evidence 702, as interpreted in Daubert v. Merrell Dow Pharmaceuticals, Inc., 509 U. S. 579 (1993). In general, scientific testimony that is both relevant and reliable must be admitted and testimony that is irrelevant or unreliable must be excluded. Id:, at 597. In this case, the District Court relied on both grounds for exclusion.
The relevance ruling was straightforward. The District Court correctly reasoned that an expert opinion that exposure to PCB’s, “furans” and “dioxins” together may cause lung eancer would be irrelevant unless the plaintiff had been exposed to those substances. Having already found that there was no evidence of exposure to furans and dioxins, 864 F. Supp. 1310, 1318-
>>>

### Retrieved, rank 9: opinion 11471033, characters 17850 to 18850; this opinion holds a gold span

<<<
r — particularly when a ease arises in an area where the science itself is tentative or uncertain, or where testimony about general risk levels in human beings or animals is offered to prove individual causation. Yet, as amici have pointed out, judges are not scientists and do not have the scientific training that can facilitate the making of such decisions. See, e. g., Brief for Trial Lawyers for Public Justice as Amicus Curiae 15; Brief for New England Journal of Medicine et al. as Amici Curiae 2 (“Judges ... are generally not trained scientists”).
Of course, parative lack of expertise can excuse the judge from exercising the “gatekeeper” duties that the Federal Rules of Evidence impose — determining, for example, whether particular expert testimony is reliable and “will assist the trier of fact,” Fed. Rule Evid. 702, or whether the “probative value” of testimony is substantially outweighed by risks of prejudice, confusion or waste of time, Fed. Rule Evid. 403. To the contrary, when 
>>>

### Retrieved, rank 10: opinion 11471033, characters 15300 to 16300; this opinion holds a gold span

<<<
d we hold that it did not abuse its discretion in so doing.
We hold, therefore, that abuse of discretion is the proper standard by which to review a district court’s decision to admit or exclude scientific evidence. We further hold that, because it was within the District Court’s discretion to conclude that the studies upon which the experts relied were not sufficient, whether individually or in combination, to support their conclusions that Joiner’s exposure to PCB’s contributed to his cancer, the District Court did not abuse its discretion in excluding their testimony. These conclusions, however, do not dispose of this entire ease.
Respondent’s original contention was that his exposure to PCB’s, furans, and dioxins contributed to his cancer. The District Court ruled that there was a genuine issue of material fact as to whether Joiner had been exposed to PCB’s, but concluded that there was no genuine issue as to whether he had been exposed to furans and dioxins. The District Court acc
>>>

## q-4346915

**Query:** Under the Video Privacy Protection Act, what characteristics indicate that a user of a free mobile app counts as a subscriber and therefore a protected consumer?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 50 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: rank 18 of 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0000.

### Gold span 1 of 1: opinion 6836752, characters 30307 to 30439, mined

D English Dictionary (online ed.), http://oed.com/ view/Entry/192954?redirectedFrom= Subscriber# eid (last visited Apr. 2, 2015).
A common thread can be distilled from these definitions and examples. [[Subscriptions involve some or all of the following: payment, registration, commitment, delivery, and/or access to restricted content]]. To download and use the USA Today App, an individual does not have to pay any money; does not have to register; and does not have to make any commitment of any kind. The complaint does not allege th

### Retrieved, rank 1: opinion 6836752, characters 27200 to 28200; this opinion holds a gold span

<<<
rsons.
.In short, the information alleged disclosed to Adobe by Gannett, which consists of an Android ID and ,a GPS location, constitutes “personally identifiable information” within the meaning of the Video Privacy Protection Act.
B. Plaintiff Is Not a “Subscriber ”
The VPPA defines a “consumer” as any “renter, purchaser, or' subscriber of goods or services from a video tape service provider.” 18 U.S.C. § 2710.(a)(l). Plaintiff contends that he is a “subscriber” for purposes of the VPPA because he “downloaded, installed, and watched videos” using the App.
The term “subscriber” is not defined in the statute. Traditionally — and certainly as of 1988, when the statute was enacted— a “subscriber” would have been defined principally as a person who has signed up to receive a periodical or a commercial service, typically having agreed to make a regular payment. See, e.g., Webster’s Ninth New Collegiate DictionaRY 1176 (Frederick C. Mish, et al., eds., 1991) (defining “subscribe” as “to ente
>>>

### Retrieved, rank 2: opinion 6836752, characters 30600 to 31600; this opinion holds a gold span

<<<
 kind. The complaint does not allege that downloading the App causes individuals to be placed on an e-mail list or permits individuals to access otherwise restricted content. To watch videos on the USA Today App, users simply click on the app and click on the video. The App appears to merely be a more convenient form of visiting the USA Today website. Under the circumstances, an individual who downloads and uses the USA Today is not a “subscriber” within the meaning of the VPPA. In common parlance, an individual who watches video on the App is simply known as a “user.”
That conclusion is bolstered by the fact that subscriptions do exist for other forms of apps. See, e.g., Subscriptions on Google Play, Google, https://support.google.com/ googleplay/answer/2476088?hl=en (last visited Apr. 15, 2015); Monetize Apps: Paid Apps vs. In-App Purchases vs. Freemium vs. Subscription, büildblog by thin-kapps, http://thinkapps.com/blog/post-launch/monetize-apps-paid-apps-vs-app-purchases-vs-freemiu
>>>

### Retrieved, rank 3: opinion 6836752, characters 32300 to 33300; this opinion holds a gold span

<<<
nnual fee.” Id. Thus, because there is a recognized concept of a subscription within the app context — and because users of the USA Today App do not fit within that concept — individuals who use the USA Today App are not “subscribers” within the VPPA’s definition of “consumer.”
Again, however, the weight of authority seems to point in the opposite direction. In Ellis v. Cartoon Network, the court relied on a 2012 decision in the Hulu case to conclude that an app user qualifies as a “subscriber.” 2014 WL 5023535, at *2. The Ellis court did not look to the plain meaning of “subscriber,” and appeared to rely on the Hulu court’s analysis as conclusive. Id. In Hulu, the defendant contended that plaintiff could not be a “subscriber” on the ground that the ordinary meaning of the term implied the payment of money. 2012 WL 3282960, at *7-8. The court determined that the plaintiffs in the Hulu case pleaded “more than just visiting Hulu’s website.” Id. at *8. The court concluded that because the
>>>

### Retrieved, rank 4: opinion 6836752, characters 33150 to 34150; this opinion holds a gold span

<<<
ourt determined that the plaintiffs in the Hulu case pleaded “more than just visiting Hulu’s website.” Id. at *8. The court concluded that because the term “subscriber” does not necessarily imply the payment of money, the plaintiffs in that case could be considered “subscribers.”
Again, this Court concludes that Hulu, and the cases that follow its reasoning, are not correctly decided. Here, at least, where there is no payment of money, no registration of information, no periodic delivery, and no privilege to view restricted content, none of the necessary elements of a subscription are present. Plaintiff is therefore not a “subscriber” within the meaning of the VPPA. Accordingly, the complaint fails to state a claim upon which relief can be granted.
IV. Conclusion
For the foregoing reasons, the motion to dismiss is GRANTED.
So Ordered.
. "Push” notifications are alerts that inform app users of relevant activity related to the app even when the user is not actively using it. USA Today Ap
>>>

### Retrieved, rank 5: opinion 6836752, characters 0 to 1000; this opinion holds a gold span

<<<
MEMORANDUM AND ORDER ON DEFENDANT’S MOTION TO DISMISS
SAYLOR, District Judge.
This is a putative class action arising out of the Video Privacy Protection Act (“VPPA”), 18 U.S.C. § 2710. The VPPA, among other things, prohibits the disclosure of “personally identifiable information” of certain consumers of video services. Plaintiff Alexander Yershov has filed suit against defendant Gannett Satellite Information Network, Inc.
Gannett publishes a print and on-line newspaper called USA Today. Gannett has also created a mobile app, called the “USA Today App,” that is designed to run on smartphones and other mobile devices, and that permits readers to view the online version of the newspaper. Viewers using the App can access video clips on various news, sports, and entertainment topics. Plaintiff alleges that defendant discloses “personally identifiable information” every time a person uses the USA Today App to watch video clips. Specifically, plaintiff alleges that every time a user of the A
>>>

### Retrieved, rank 6: opinion 6836752, characters 9350 to 10350; this opinion holds a gold span

<<<
uld be dismissed because (1) defendant did not disclose “personally identifiable information” within the meaning Of the statute, (2) plaintiff is not a “consumer” within the meaning of the statute, and (3) plaintiff lacks standing because he has not pleaded an injury in fact.
A. Personally Identifiable Information
As noted, the VPPA prohibits “video tape service providers” from disclosing “personally identifiable information” (“PII”) concerning a “consumer” to third parties. 18 U.S.C. § 2710(b). The complaint alleges that each time users view video clips on the USA Today App, defendant sends a record of the transaction along with the user’s GPS coordinates and the Android ID for the user’s device. The first issue is whether that information sent to Adobe qualifies as “personally identifiable information.”
Any statutory analysis begins with the text of the statute. To some extent, of course, this exercise involves an attempt to place a square peg (modern electronic technology) into a ro
>>>

### Retrieved, rank 7: opinion 6836752, characters 34850 to 35850; this opinion holds a gold span

<<<
e ANDROID_ID value is unique to each user.’ " (Compl. ¶ 17) (citing Settings.Secure, Android Developers, https://developer.android.com/ reference/android/provider/Settings.Secure. html# ANDROID-ID (last visited July 15, 2014)). As a result, each device user has a unique Android ID. (See id.). It further alleges that Adobe is able to use the Android ID "to identify [plaintiff] and attribute his video viewing records to an individualized profile of [him] in its databases.” (Id. ¶ 42).
. The statute provides an exception, such that "the subject matter of such materials may be disclosed if the disclosure is for the exclusive use of marketing goods and services directly to the consumer.” 28 U.S.C. § 2710(b)(2)(D)(ii).
. While the Court places very limited weight on legislative history, that history supports such a conclusion. According to the Senate Report, Congress’s purpose in enacting the VPPA was "[t]o preserve personal privacy with respect to the rental, purchase, or delivery of video 
>>>

### Retrieved, rank 8: opinion 6836752, characters 44200 to 45200; this opinion holds a gold span

<<<
 added to [her] guide,... [W]henever [she] visits [her] homépage, new videos from [her] subscriptions will appear in the My , Subscriptions feed.” Id. This means that an individual receives “updates whenever [a channel] upload[s] new videos.” Id. A podcast subscription is similar to a Youtube subscription. When an individual subscribes to a podcast, he or she will "automatically receive any future episodes." Podcasts are automatically delivered to individuals as they are uploaded. Discovering Podcasts, Apple, https:// www.appIe.com/itunes/podcasts/discover/ (last visited Apr. 15, 2015).
. At oral argument, plaintiff appeared to concede that visiting the USA Today website alone would not make an individual a "subscriber" under the VPPA. (Mot. Hearing Tr. 29-30).
. The court in Locklear v. Dow Jones & Co., 101 F.Supp.3d 1312, 14-CV-00744-MHC, 2015 WL 1730068 (N.D.Ga. Jan. 23, 2015), relied on both Ellis and Hulu to conclude that an individual who downloaded the WSJ Channel and used it to
>>>

### Retrieved, rank 9: opinion 6836752, characters 5950 to 6950; this opinion holds a gold span

<<<
dural Background
Plaintiff filed the complaint in this action on July 24, 2014, alleging a violation of the Video Privacy 'Protection Act, 13 U.S.C. § 2710. (Compl.). The complaint is a putative class action; the class is defined-as “[a]ll persons in the United States who used the USA Today App to watch videos and had their PII transmitted to Adobe.” (Id. ¶ 43). The complaint alleges that all such' class members “have had their statutorily defined right to privacy violated.” (Id. ¶ 62).
Defendant has moved to dismiss for failure to state a claim upon which relief can be granted.
II. Legal Standard
On a motion to dismiss, the Court “must assume the truth of all well-plead[ed] facts and give ... plaintiff the benefit of all reasonable inferences therefrom.” Ruiz v. Bally Total Fitness Holding Corp., 496 F.3d 1, 6 (1st Cir.2007) (citing Rogan v. Menino, 175 F.3d 75, 77 (1st Cir.1999)). To survive a motion to dismiss, the complaint must state a claim that is plausible on its face. Bell Atl
>>>

### Retrieved, rank 10: opinion 6836752, characters 5100 to 6100; this opinion holds a gold span

<<<
n from USA Today App, it is able to connect that information .with information collected from other sources “to personally identify users and associate their video viewing selections with a personalized profile in its databases.” (Id. ^29).
According to the complaint, Alexander Yershov downloaded and began using the USA Today App on his Android device in late 2013. (Id. ¶ 39). He never consented to allowing USA Today to disclose his “personally identifiable information” to third parties. (Id. ¶ 40).
The complaint alleges that “the combination of his device’s unique Android ID and the records of videos that [Yershov] viewed ... constitutes ‘personally identifiable information’ ... because it allows Adobe to identify users such as Yershov, and to attribute their video-viewing records to their Adobe-created profiles.” (Id. ¶57). . ■
C. Procedural Background
Plaintiff filed the complaint in this action on July 24, 2014, alleging a violation of the Video Privacy 'Protection Act, 13 U.S.C. §
>>>

## q-4347492

**Query:** Can a taxpayer avoid an accuracy-related penalty by pointing to the fact that a professional CPA filled out the filing, without showing the adviser actually gave advice on the disputed entries?

**Facts, computed:**

- Best relevant chunk in dense retrieval, before the reranker: rank 5 of the top 1,000. The reranker saw the top 50.
- Best relevant chunk after reranking: rank 20 of 50.
- A chunk in the top 10 comes from an opinion that holds a gold span: yes.
- Gold spans: 1. Gold spans that no chunk contains at least half of: 0.
- Share of the query's stemmed terms that appear in its mined gold span: 0.0476.

### Gold span 1 of 1: opinion 11117364, characters 114746 to 114905, mined

o are unpersuaded by petitioners’ assertion that they relied reasonably on the correctness of the contents of their returns simply because their returns were prepared by certified public accountants. [[The mere fact that a certified public accountant has prepared a tax return does not mean that he or she has opined on any or all of the items reported therein.]] In this regard, the record contains no evidence that, possibly with the exception of Dr. Hirshkowitz, any of petitioners asked a competent accountant to opine on the legitimacy of his, her, or its tr

### Retrieved, rank 1: opinion 11117364, characters 111350 to 112350; this opinion holds a gold span

<<<
 1993-480; LaVerne v. Commissioner, 94 T.C. 637, 652-653 (1990), affd. without published opinion 956 F.2d 274 (9th Cir. 1992), affd. in part without published opinion sub nom. Cowles v. Commissioner, 949 F.2d 401 (10th Cir. 1991); Marine v. Commissioner, 92 T.C. 958, 992-993 (1989), affd. without published opinion 921 F.2d 280 (9th Cir. 1991). Reliance also is unreasonable when the taxpayer knew, or should have known, that the adviser lacked the requisite expertise to opine on the tax treatment of the disputed item. See sec. 1.6664-4(c), Income Tax Regs.
In sum, for a taxpayer to rely reasonably upon advice so as possibly to negate a section 6662(a) accuracy-related penalty determined by the Commissioner, the taxpayer must prove by a preponderance of the evidence that the taxpayer meets each requirement of the following three-prong test: (1) The adviser was a competent professional who had sufficient expertise to justify reliance, (2) the taxpayer provided necessary and accurate inform
>>>

### Retrieved, rank 2: opinion 11117364, characters 112200 to 113200; this opinion holds a gold span

<<<
(1) The adviser was a competent professional who had sufficient expertise to justify reliance, (2) the taxpayer provided necessary and accurate information to the adviser, and (3) the taxpayer actually relied in good faith on the adviser’s judgment. See Ellwest Stereo Theatres, Inc. v. Commissioner, T.C. Memo. 1995-610; see also Rule 142(a); Welch v. Helvering, 290 U.S. at 115. We are unable to conclude that any of petitioners has met any of these requirements. First, none of petitioners has established that he, she, or it received advice from a competent professional who had sufficient expertise to justify reliance. The “professional” to whom petitioners refer is their insurance agent, Mr. Cohen. Mr. Cohen is not a tax professional, nor do we find that he ever represented himself as such. Petitioners’ mere reliance on Mr. Cohen was unreasonable, given the primary fact that he was known by most of them to be involved intimately with and to stand to gain financially from the sale of bot
>>>

### Retrieved, rank 3: opinion 11117364, characters 108800 to 109800; this opinion holds a gold span

<<<
re matters of first impression, which, petitioners conclude, means they cannot be liable for an accuracy-related penalty for negligence.
We disagree with all of petitioners’ assertions as to the accuracy-related penalties determined by respondent under section 6662(a) and (b)(1). Section 6662(a) and (b)(1) imposes a 20-percent accuracy-related penalty on the portion of an underpayment that is due to negligence or intentional disregard of rules or regulations. Negligence includes a failure to attempt reasonably to comply with the Code. See sec. 6662(c). Disregard includes a careless, reckless, or intentional disregard. See id. An underpayment is not attributable to negligence or disregard to the extent that the taxpayer shows that the underpayment is due to the taxpayer’s reasonable cause and good faith. See secs. 1.6662-3(a), 1.6664-4(a), Income Tax Regs.
Reasonable cause requires that the taxpayer have exercised ordinary business care and prudence as to the disputed item. See United S
>>>

### Retrieved, rank 4: opinion 9217247, characters 232900 to 233900

<<<
den of proof to satisfy the requirements of Treas. Reg. § 1.6664 — 4(c)(1). See Treas. Reg. § 1.6662 — 4(g)(4)(ii)(“... in no event will a taxpayer be considered to have reasonably relied in good faith on the opinion of a professional tax advisor for purposes of paragraph (g)(4)(i)(B) of this section unless the requirements of § 1.6664-4(c)(l) are met.”).
4. Reasonable Cause Exception
Long Term principally seeks to avoid imposition of accuracy related penalties by reliance on 26 U.S.C. § ■ 6664(c)(1), which provides, “No penalty shall be imposed under this part with respect to any portion of an underpayment if it is shown that there was a reasonable cause for such portion and that the taxpayer acted in good faith with respect to such portion.” The entity level inquiry relevant to this TEFRA proceeding is whether Long Term had reasonable cause for and acted in good faith with respect to claiming approximately $100 million in losses from the sale of the Quest and Rorer stock. See Treas. 
>>>

### Retrieved, rank 5: opinion 9217247, characters 234600 to 235600

<<<
rjelianee on professional advice[ ] or other facts ... constitutes reasonable cause and good faith if, under all the circumstances, such reliance was reasonable and the taxpayer acted in good faith.” Id.
Advice is any communication, including the opinion of a professional tax advisor, setting forth the analysis or conclusion of a person, other than the taxpayer, provided to (or for the benefit of) the taxpayer and on which the taxpayer relies, directly or indirectly, with respect to the imposition of the section 6662 accuracy-related penalty. Advice does not have to be in any particular form.
Treas. Reg. § 1.6664-4(c)(2). Before a taxpayer may be considered to have reasonably relied in good faith on advice, two threshold requirements must be satisfied: (1) the advice must be based upon all pertinent facts and circumstances and the law as it relates to those facts and circumstances, including taking into account the taxpayer’s purpose for entering into a transaction and for structuring 
>>>

### Retrieved, rank 6: opinion 3686543, characters 40800 to 41800

<<<
718. The answer turns on whether such reliance was reasonable under the circumstances. We conclude that it was not.
Mandatory, accuracy-related penalties apply to certain underpayments of tax that meet the statutory requirements. 26 U.S.C. § 6662(a), (h). Section 6664(c)(1) provides a narrow defense to § 6662 penalties if the taxpayer proves it had (1) reasonable cause for the underpayment and (2) acted in good faith. See also Treas. Reg. § 1.6664-4(c)(l). The taxpayer bears the burden of showing this exception applies. See Conway v. United States, 326 F.3d 1268, 1278 (Fed.Cir.2003). Whether a taxpayer had reasonable cause is a question of fact decided on a case-by-case basis. Id.; Treas. Reg. § 1.6664-4(b)(1). We review this determination and the findings underlying it for clear error. See Am. Boat, 583 F.3d at 483; Barrett v. United States, 561 F.3d 1140, 1148 (10th Cir.2009). In doing so, we take into account all the pertinent facts and circumstances. Treas. Reg. § 1.6664 — 4(b)(1).
>>>

### Retrieved, rank 7: opinion 4028824, characters 125800 to 126800

<<<
pertise of their financial advisors and accountants”). However, reliance on professionals must be reasonable in light of the circumstances. Treas. Reg. § 1.6664-4(b)(l), (c)(1); Stobie Creek Invs., 82 Fed.Cl. at 717. In Klamath the district court stated that reasonableness was a fact-specific determination with many variables, and that the question “turns on ‘the quality and objectivity of the professional advice obtained.’ ” Klamath Strategic Inv. Fund, LLC v. United States, 472 F.Supp.2d 885, 904 (E.D.Tex.2007), aff'd sub nom. Klamath Strategic Inv. Fund ex rel. St. Croix Ventures v. United States, 568 F.3d 537 (5th Cir.2009) (quoting Swayze v. United States, 785 F.2d 715, 719 (9th Cir.1986)). At a minimum, the taxpayer must show that the advice was (1) based on all relevant facts and circumstances, meaning the taxpayer must not withhold pertinent information, and (2) not based on unreasonable factual or legal assumptions, including those the taxpayer knows or has reason to know are 
>>>

### Retrieved, rank 8: opinion 4028824, characters 126650 to 127650

<<<
d pertinent information, and (2) not based on unreasonable factual or legal assumptions, including those the taxpayer knows or has reason to know are untrue. Treas. Reg. § 1.6664 — 4(c)(1); see also Stobie Creek Invs., 82 Fed.Cl. at 717-18. Other relevant considerations are the taxpayer’s education, sophistication, business experience, and purposes for entering the questioned transaction. Treas. Reg. § 1.66644(c).
In light of all the foregoing factual findings and analysis in this case, this court is persuaded that the plaintiffs were superbly educated, experienced and sophisticated investors who made certain factual and legal assumptions about what could be accomplished through the FOCus program, assumptions which were not borne out by more competent and reliable authoritative sources. Thus, the defense of reliance on professional advice does not, in this court’s view, relieve the partnerships of their liability for penalties in this case for substantial understatement and for neglige
>>>

### Retrieved, rank 9: opinion 11117364, characters 107950 to 108950; this opinion holds a gold span

<<<
nt is not met in the case of a distribution.
7. Accuracy-Related Penalties
Respondent determined that each petitioner was liable for an accuracy-related penalty under section 6662(a) and (b)(1) for negligence or intentional disregard of rules and regulations. Petitioners argue that none of them are so liable. Petitioners assert that they were “approached by various professionals” who introduced petitioners to the veba’s and that they invested in the veba’s relying on “tax opinion letters written by tax attorneys and accountants and discussions with insurance brokers”. Petitioners assert that the accountants who prepared their returns agreed with the reporting position taken as to the contributions, as evidenced by the fact that the accountants prepared the returns in the manner they did. Petitioners assert that many of the issues at bar are matters of first impression, which, petitioners conclude, means they cannot be liable for an accuracy-related penalty for negligence.
We disagree w
>>>

### Retrieved, rank 10: opinion 11117364, characters 115600 to 116600; this opinion holds a gold span

<<<
ations which the accountant expressed. Nor do we know whether a reasonable person would consider those reservations to be “major” from the point of view of accepting Mr. Cohen’s representations of the tax consequences which flowed from the SC VEBA.
We also are not persuaded by petitioners’ assertion that the accuracy-related penalties are inapplicable because, they claim, the issues at bar are matters of first impression. It is not new in the arena of tax law that individual shareholders have tried surreptitiously to withdraw money from their closely held corporations to avoid paying taxes on those withdrawals. The fact that the physicians at bar have attempted to do so in the setting of a speciously designed life insurance product does not negate the fact that the underlying tax principles involved in this case are well settled. Nor does the application of the negligence accuracy-related penalty turn on the fact that this case is a “test case” as to the tax consequences flowing from a
>>>
