# 03 — UK corpora

Researched 2026-12-19. Every claim links to the source that owns it. **UNVERIFIED** means no primary source was found or checked; *(judgment)* marks a recommendation, not a fact. Numbers marked **[measured]** were measured by us on 2026-12-19 against the live files, with the URL given. Nothing here is legal advice.

Companion to `02-corpus-and-retrieval-pipeline.md` (the US CAP plan). This file answers one question: can the same build be done on UK law, in a public repo, for free?

**Short answer:** yes, but not from the obvious source. The National Archives' Find Case Law has the best data and a licence that explicitly excludes what this project does. The same Supreme Court and Privy Council judgments are published by the courts themselves under the Open Government Licence, which has no such exclusion. UK legislation is cleaner still.

---

## 1. UK sources compared

| Source | What it is | Size / coverage | Licence, and what it allows | Download | Format; paragraph numbers in markup? | Citation metadata or query→passage labels? |
|---|---|---|---|---|---|---|
| **Find Case Law** (The National Archives, TNA) | Official archive of England and Wales judgments, plus UKSC and Privy Council | UKSC and Privy Council 2009–2026, Court of Appeal Civil 2001–, Criminal 2003–, High Court 2003–, Upper Tribunals, EAT; no Scottish or Northern Irish courts ([courts and coverage](https://caselaw.nationalarchives.gov.uk/courts-and-coverage)). No count on TNA's pages; a third party counts 83,971 documents ([lexifina README](https://github.com/lexifina/united-kingdom-law-caselaw), **UNVERIFIED**). | **Open Justice Licence v2.0.** Free to "copy, publish, distribute and transmit" and to use commercially. **Does not cover** "computational analysis of the Information (including indexing by search engines)" ([licence](https://caselaw.nationalarchives.gov.uk/open-justice-licence)). See §2. | Atom feed `/atom.xml` with `query`, `court`, `tribunal`, `party`, `judge`, `order`, `page`, `per_page` ([OpenAPI spec](https://raw.githubusercontent.com/nationalarchives/ds-find-caselaw-docs/refs/heads/main/doc/openapi/public_api.yml)); each entry links `…/data.xml` and a PDF [measured: `caselaw.nationalarchives.gov.uk/atom.xml?court=uksc&per_page=5`]. **1,000 requests per rolling 5 minutes per IP**, then HTTP 429 ([API docs](https://nationalarchives.github.io/ds-find-caselaw-docs/public)). A bulk file is mentioned in passing ([what you can do freely](https://caselaw.nationalarchives.gov.uk/what-you-can-do-freely)) but none was found (**UNVERIFIED**). | Akoma Ntoso (LegalDocML) XML. **Yes:** `<paragraph eId="para_1"><num>1.</num>…` [measured: `caselaw.nationalarchives.gov.uk/uksc/2019/41/data.xml`]. | **Citation markup, yes.** `<ref uk:type="case" uk:canonical="[2017] UKSC 5" uk:isNeutral="true" href="https://caselaw.nationalarchives.gov.uk/uksc/2017/5">` and `<ref uk:type="legislation" href="http://www.legislation.gov.uk/id/ukpga/2011/14">` [measured, same file: 21 case refs, 23 legislation refs]. The pinpoint paragraph is not an attribute. No query labels. |
| **supremecourt.uk / jcpc.uk** (the courts' own sites) | UK Supreme Court and Judicial Committee of the Privy Council judgments | 2009–2026. A third-party mirror holds 789 UKSC + 668 UKPC judgments [measured: git tree of `lexifina/united-kingdom-law-caselaw`]. | Crown copyright material may be re-used "under the terms of the Open Government Licence, provided it is reproduced accurately and not in a misleading context"; excludes logos, third-party material and video ([UKSC terms](https://supremecourt.uk/about/terms-and-conditions), [JCPC terms](https://www.jcpc.uk/about/terms-and-conditions)). **The terms do not name judgments**, so that they are covered is an inference (**UNVERIFIED**). OGL v3.0 lets you "copy, publish, distribute and transmit", "adapt" and "exploit … commercially and non-commercially", with attribution. It has no computational-analysis exclusion. It does not cover "personal data in the Information" ([OGL v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)). | One PDF per case page; the page links out to TNA and BAILII for HTML ([example case page](https://www.supremecourt.uk/cases/uksc-2021-0031)). No API. `robots.txt` only disallows a room-booking path [measured: `supremecourt.uk/robots.txt`]. | PDF only. Paragraph numbers are plain text at the start of a line (`16. The Officer said…`), recoverable by regex, not markup [measured on the mirror's extraction of [2023] UKSC 8]. | None. |
| **lexifina/united-kingdom-law-caselaw** (GitHub) | Third-party mirror of judgments from supremecourt.uk, jcpc.uk and judiciary.uk, as Markdown | 3,655 decisions, 2009-10-29 to 2026-12-15; UKSC 789 (median 68 kB), UKPC 668 (median 37 kB), EWCA Civ 234, EWHC Admin 234 [measured: GitHub git-tree API]. 1,776 protected decisions held back ([README](https://github.com/lexifina/united-kingdom-law-caselaw)). | Arrangement CC0; judgments "Crown copyright", attributed under OGL v3.0, and "Nothing here is taken from Find Case Law" ([LICENSE](https://raw.githubusercontent.com/lexifina/united-kingdom-law-caselaw/main/LICENSE)). This is the maintainer's reading of the court terms, not the courts'. Zero stars, single maintainer [measured: GitHub API]. | `git clone`, or raw files at `<court>/<year>/<number>.md` | Markdown with YAML front matter (`number: "[2023] UKSC 8"`, `url`, `pdf`). Text is PDF-extracted: `Page 6` markers split paragraphs (38 in one judgment) and a range dash was lost (`paras 6061`) [measured: `uksc/2023/8.md`, `uksc/2023/45.md`]. | None. |
| **judiciary.uk** | Selected judgments and sentencing remarks from Court of Appeal, High Court, Crown Court | Selective, not a full record (234 EWCA Civ in the mirror above [measured]) | "subject to Crown copyright protection and licensed for use under the Open Government Licence unless otherwise indicated" ([copyright page](https://www.judiciary.uk/copyright/)). Judgments not named. | Web pages and PDFs | **UNVERIFIED** | None. |
| **BAILII** | Free UK and Irish case law site | Not measured | Users may "copy, print and distribute" with attribution, but the terms prohibit storing HTML versions, external indexing by robots, and "bulk downloading of documents"; BAILII monitors and blocks domains ([BAILII copyright](https://www.bailii.org/bailii/copyright.html)). **Not usable.** | None permitted | HTML | None. |
| **legislation.gov.uk** | Official UK legislation, original and revised | All UK primary and secondary legislation (count not checked) | "All content is available under the Open Government Licence v3.0" ([developer page](https://www.legislation.gov.uk/developer)). Bulk indexing and redistribution are within OGL's grant; statute text carries little personal data. | Append `/data.xml`, `/data.akn`, `/data.feed` to any URI ([formats](https://www.legislation.gov.uk/developer/formats)). **1,500 requests per 5 minutes** per user ([fair use](https://www.legislation.gov.uk/fair-use-policy)); `robots.txt` sets `Crawl-delay: 5` [measured]. For a large one-off crawl the policy says contact them first. | CLML XML and Akoma Ntoso. **Yes, every provision has an id:** CLML `<P2 id="section-3-1">`, AKN `<subsection eId="section-3-1"><num>(1)</num>` [measured: `legislation.gov.uk/ukpga/1998/42/section/3/data.xml` and `/data.akn`]. | None. But TNA judgment XML links cited Acts to these URIs (see row 1). |
| **Cambridge Law Corpus** | 250,000+ UK court cases for research | "over 250 000 court cases" ([project page](https://www.cst.cam.ac.uk/research/srg/projects/law)) | Applicants must be full-time permanent academics with ethics approval. "The CLC cannot be published or made publicly available in any form" (same page). **Not usable.** | Registration form | — | Outcome annotations on 638 cases only. |
| **UK-PRBENCH** (Premasiri and Ranasinghe, 2026) | Paragraph-level precedent retrieval benchmark on UK case law. The closest existing thing to this project. | 64,284 judgments; 15,363 train / 2,128 dev / 4,403 test instances; 8,739 candidate paragraphs ([paper](https://arxiv.org/html/2609.24613)) | Built from Find Case Law XML. The authors "obtained a transactional licence from the UK National Archives" and "do not redistribute the underlying judgment texts" (same paper). Repo is Apache-2.0 [measured: GitHub API]. | [GitHub](https://github.com/DamithDR/uk-case-retrieval). **The `data/` directories hold only `placeholder.txt` files** and the README is one line [measured 2026-12-19], so the annotations are not downloadable today. | — | **Yes in the paper:** citing paragraph → cited paragraph, mined with "a collection of regular-expression patterns". Not obtainable yet. |
| **MLEB: UK Legislative Long Titles** (Isaacus) | Match an Act's long title to the Act | 78 queries, 78 documents ([HF card](https://huggingface.co/datasets/isaacus/uk-legislative-long-titles)) | CC BY 4.0 (same card) | HF | Plain text | Document-level only, no passages. The only UK set in MLEB's ten ([MLEB post](https://isaacus.com/blog/introducing-mleb)). |
| **LexFiles UK subsets** (`lexlms/lex_files`) | Pretraining corpus | uk-court-cases 47K docs; uk-legislation 52.5K docs ([HF card](https://huggingface.co/datasets/lexlms/lex_files)) | **CC BY-NC-SA 4.0** (same card). Source of the UK cases is not on the card; BAILII is **UNVERIFIED**. | HF | Plain text | None. |
| `santoshtyss/uk_courts_cases` | UK judgments, one `text` field | 43,040 rows ([HF](https://huggingface.co/datasets/santoshtyss/uk_courts_cases)) | No licence, no source, empty card. **Do not use.** | HF | Plain text | None. |
| **Employment Tribunal decisions** (GOV.UK) | First-instance ET decisions | 136,354 decisions from February 2017 ([GOV.UK](https://www.gov.uk/employment-tribunal-decisions)) | Footer: OGL v3.0 (same page). Applicability to the attached decision files is **UNVERIFIED**. | Web pages with attachments; format **UNVERIFIED** | **UNVERIFIED** | None. First-instance decisions rarely have neutral citations, so pin-cite mining does not carry over *(judgment)*. |

**What we did not find:** a downloadable UK dataset with query→passage labels. Hugging Face searches for UKSC, EWCA, EWHC, UK case law, UK judgments, tribunal, BAILII and UK legal retrieval [measured: `huggingface.co/api/datasets?search=…`] returned only unlabelled text dumps with missing or `other` licences, one 10-row QA file ([malsadi3/uk-legal-qa-dataset](https://huggingface.co/datasets/malsadi3/uk-legal-qa-dataset)), and legislation mirrors. Several were listed but not inspected (`endomorphosis/ipfs_uk_courts`, `free-law/uk`, `x65617379/bailii_260505`, `rusheeliyer/uk-abs`); their provenance is **UNVERIFIED**. LegalBench and MTEB were not searched exhaustively for UK tasks.

---

## 2. The licence problem, stated plainly

**Find Case Law is the wrong source for this project unless a licence is applied for.**

1. The Open Justice Licence excludes "computational analysis of the Information (including indexing by search engines)" ([licence](https://caselaw.nationalarchives.gov.uk/open-justice-licence)).
2. TNA's own list of what counts includes "natural language processing of judgment text", "bulk extraction of data from judgments" and **"building vector databases for semantic search"** ([when you need permission](https://caselaw.nationalarchives.gov.uk/when-you-need-permission)). A retrieval eval harness is all three.
3. No exemption for research, personal or small-scale use is stated. The definition says "large numbers of judgments" without a threshold, so whether 1,500 judgments counts is **UNVERIFIED**. TNA's advice: "It's better to ask than to proceed without permission" (same page).
4. The licence is **free** ("There are no costs to apply") and comes in two kinds. **Research and Development**, typically 1 year, "to gain insight or develop new technologies or practices". **Transactional**, up to 5 years, for a commercial product ([application process](https://caselaw.nationalarchives.gov.uk/licence-application-process)). A portfolio project is the first kind *(judgment)*. The UK-PRBENCH authors describe theirs as transactional ([paper](https://arxiv.org/html/2609.24613)).
5. It takes time. A board that "meets once a month" reviews applications and "It may be a few weeks until you get a decision" ([application process](https://caselaw.nationalarchives.gov.uk/licence-application-process)). The form has 29 questions, cannot be saved partway, and asks for organisation details ([what you need](https://caselaw.nationalarchives.gov.uk/re-use-find-case-law-records/what-you-need-to-apply-for-a-licence)). Whether an individual with no organisation can apply is **UNVERIFIED**. Part of a successful application may be published.
6. Redistribution is not the problem. Republishing judgments is allowed under the Open Justice Licence with the attribution line, but you must "remove from publication any documents … subsequently no longer published" or replaced by TNA ([licence](https://caselaw.nationalarchives.gov.uk/open-justice-licence)). A public repo holding judgment text therefore carries a standing takedown duty.
7. TNA's `robots.txt` disallows named AI agents (`GPTBot`, `ClaudeBot`, `Claude-Web`, `anthropic-ai`, `ChatGPT-User` and others) and allows `*` [measured: `caselaw.nationalarchives.gov.uk/robots.txt`]. An AI coding agent should not be the thing that fetches from this site. During this research one judgment XML, one Atom page and eight guidance pages were fetched with a generic client before `robots.txt` was read; nothing further was fetched after.

**The OGL route avoids points 1–5, with two caveats.**

- The Supreme Court and JCPC terms license "Crown copyright material from this website" under OGL but do not name judgments ([UKSC terms](https://supremecourt.uk/about/terms-and-conditions)). Reading that as covering the judgment PDFs is an inference. The same judgments on TNA's site carry the stricter licence. **UNVERIFIED** until the court confirms.
- OGL does not cover "personal data in the Information" ([OGL v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)), and judgments name parties. UK GDPR applies to whoever republishes. Appellate judgments are already public and anonymised where the court ordered it, but that is a risk judgment, not a licence grant *(judgment)*.

**The statutory fallback.** UK copyright law lets a person with lawful access copy a work for "computational analysis" for non-commercial research, and a contract term that restricts this "is unenforceable"; but the copy may not be transferred to anyone else ([CDPA 1988 s.29A](https://www.legislation.gov.uk/ukpga/1988/48/section/29A)). The Open Justice Licence says it "does not affect your freedom under … copyright or database right exceptions". So analysing TNA XML locally for a non-commercial eval may be lawful without a licence, but that copy could not be published, and whether a portfolio project is "non-commercial research" is a legal question this file cannot settle (**UNVERIFIED**, not advice).

**Legislation has none of these problems.** OGL, official XML, no personal data to speak of.

---

## 3. Does the mining method carry over?

**Citation parsing.** eyecite does not handle UK citations. Its README covers citations "commonly appearing in American legal decisions" ([eyecite](https://github.com/freelawproject/eyecite)), and its pattern source, reporters-db, contains no `UKSC`, `EWCA`, `EWHC`, `UKHL`, `W.L.R.` or `A.C.` entries [measured: grep of `reporters_db/data/reporters.json` on `main`]. No maintained UK citation library for Python was found. TNA's own tooling is open (MIT): [tna-judgments-parser](https://github.com/nationalarchives/tna-judgments-parser) and [ds-caselaw-data-enrichment-service](https://github.com/nationalarchives/ds-caselaw-data-enrichment-service) [measured: GitHub API]; whether the enrichment service runs locally outside TNA's pipeline is **UNVERIFIED**. UK-PRBENCH used "a collection of regular-expression patterns" ([paper](https://arxiv.org/html/2609.24613)).

*(judgment)* A regex is enough. Neutral citations are regular: `\[(19|20)\d\d\] (UKSC|UKPC|UKHL|EWCA (Civ|Crim)|EWHC|…) \d+( \((Admin|Ch|KB|…)\))?`, optionally followed by parallel report cites, then `para 52`, `paras 13-14` or `at [52]`. About 30 lines with tests.

**Measurements on three Supreme Court judgments** (small sample; treat as indicative):

| | [2019] UKSC 41 (TNA XML) | [2023] UKSC 8 (mirror) | [2023] UKSC 45 (mirror) |
|---|---|---|---|
| Body length, chars | 62,877 | 93,224 | 76,318 |
| Numbered paragraphs | 71 | 117 | 75 |
| Mean paragraph length, chars | ~890 | ~800 | ~1,020 |
| Neutral citations (unique) | 11 (9) | 9 (7) | 10 (9) |
| Paragraph pinpoints of any kind (`para N`, `at [N]`) | 13 | 35 | 45 |
| **Neutral citation with a paragraph pinpoint in the same citation string** | **5** | **0** | **2** |

[measured: `caselaw.nationalarchives.gov.uk/uksc/2019/41/data.xml`; `raw.githubusercontent.com/lexifina/united-kingdom-law-caselaw/main/uksc/2023/8.md` and `/45.md`; regex as above over whitespace-normalised text.]

What the numbers say:

- **Length** is two to three times the US median (25.8k chars, file 02). UKSC judgments in the mirror have a median file size of 68 kB across 789 files and 77 kB across the 42 from 2023, max 315 kB [measured: git tree sizes, bytes not chars].
- **Span granularity is better than the US plan.** A UK pinpoint names one numbered paragraph of roughly 800–1,000 chars. The US pin cite names a page, which then needs a quoted phrase to narrow it. In TNA XML the paragraph is an element, so the mapping is deterministic. In PDF-extracted text it is a line-start regex over a monotonic sequence, which is reliable but must survive `Page N` markers inside paragraphs.
- **Strict yield is low.** Only 0–5 pinpoints per judgment sit next to a neutral citation. Most pinpoints follow a short form (`Barkas, para 21`), a law-report cite, or point at the lower court's judgment in the same case. Resolving short forms needs a per-judgment map from case name to neutral citation. UK-PRBENCH's totals agree: 21,894 instances from 64,284 judgments ([paper](https://arxiv.org/html/2609.24613)), about one per three judgments after filtering.
- **In-corpus resolution is the second filter.** Of the seven strict pinpoints above, four point at UKSC judgments (two resolve in the mirror; the two to `[2017] UKSC 51` do not, because that file is absent), and three point at 2006–2009 House of Lords, Privy Council or Court of Appeal decisions that an OGL-only corpus does not hold [measured: git tree]. Compare CAP, where 89% of resolvable citations carry a pin page (file 02).

---

## 4. Recommended UK slice *(judgment, with measured sizes)*

**Supreme Court and Privy Council judgments from the courts' own sites, mined by pinpoint paragraph, with legislation as an optional second corpus.**

1. **Query side:** UKSC and UKPC judgments from recent years, as many as the yield requires. Strict matching gave 2 in-corpus pinpoints from 3 judgments (§3), so at under one per judgment expect to need 200–300 citing judgments for 150–200 candidates, then keep 100 after human review. Short-form resolution should cut that. This is the number to prototype first.
2. **Corpus side:** all UKSC and UKPC judgments 2009–2026: **1,457 documents, about 99 MB of text** (UKSC 68.1 MB, UKPC 31.1 MB) [measured: mirror git tree]. That is the same order as the US plan's 75M chars. To shrink it, keep only cited judgments plus same-year distractors.
3. **Text source:** the judgment PDFs on supremecourt.uk and jcpc.uk, extracted locally, or the lexifina mirror as a shortcut. Fetching from the court keeps provenance first-hand; the mirror is unendorsed and could vanish. Either way, strip `Page N` markers before freezing text and taking offsets (file 02 §3.6).
4. **Gold span:** citing sentence contains `[YYYY] UKSC N … para P` → open the cited judgment → the span is numbered paragraph P, start to end. No quote matching needed. Where the citing judgment also quotes the paragraph, the quote confirms the match and can tighten the span. A human reviews each one and rewrites the citing proposition as a question (file 02 §5.6).
5. **Optional statute corpus:** the Acts those judgments cite, from legislation.gov.uk XML, with gold span = the cited subsection (`section-3-1`). This is the cleanest licence and a deterministic mapping, and it adds a second query category ("which provision governs X"). It moves the framing from "missed precedent" toward "missed provision", so treat it as an add-on, not a replacement.
6. **Repo contents:** the golden set (query, doc id, span, short quoted paragraph), a manifest of source URLs with sha256, and a fetch script. Committing the judgment text itself is permitted under OGL if the inference in §2 holds; leaving it out and shipping the fetch script is the lower-risk default.

**If the user is willing to wait a few weeks:** apply for TNA's free Research and Development licence and use Find Case Law XML instead. It adds the Court of Appeal and High Court (so far more pinpoints resolve), paragraph elements, and pre-parsed `<ref>` citations. It is the better dataset and the slower path.

### Licence risk

- **Find Case Law without a licence: do not.** The exclusion names this exact use.
- **Courts' own sites under OGL: low but not zero.** It rests on reading "Crown copyright material from this website" to include judgments. One unanswered email to the court is the only thing between inference and fact.
- **Personal data:** outside every licence here. Appellate judgments only, no family, immigration or criminal first-instance material, keeps exposure small.
- **legislation.gov.uk: none worth naming.**
- **US CAP: none** (file 02).

---

## 5. UK vs US CAP

| | UK (UKSC + UKPC, OGL route) | US CAP (current plan) |
|---|---|---|
| Licence | OGL by inference; judgments not named in the court terms; personal data excluded | Released "without restriction" (file 02) |
| Text quality | Born digital, no OCR. PDF extraction leaves page markers and the odd lost dash [measured] | OCR of scans, median confidence 0.684 (file 02) |
| Structure | Numbered paragraphs, plain text (markup only via TNA XML) | Page-break anchors in HTML |
| Gold span unit | One numbered paragraph, ~0.8–1k chars, no quote needed | Page window narrowed by a quoted phrase |
| Citation metadata | None in the OGL text; must be mined by regex | `cites_to[]` with pin pages ships with the data |
| Citation parser | No library; own regex | eyecite |
| Pinpoint yield | 0–5 strict per judgment, and many targets fall outside an OGL-only corpus [measured, n=3] | 89% of resolvable cites have a pin page [measured, file 02] |
| Corpus size | 1,457 docs, ~99 MB | ~2–3k docs, ~75M chars |
| Document length | Median ~68 kB, long tail to 315 kB | Median 25.8k chars |
| Download | PDFs per case, or a third-party git mirror | Per-volume zips from Harvard |
| Ready-made labels | UK-PRBENCH exists on paper, data not released | LePaRD, CLERC (non-commercial or unlicensed) |
| Portfolio signal | Fits a UK job market; "at [52]" pinpoints read as precise evidence | Larger, cleaner, better-known corpus |
| Effort before first gold item | Higher: PDF extraction, regex, short-form resolution | Lower: metadata and parser exist |

---

## Open decisions for the human

1. **Route:** (a) UKSC + UKPC from the courts' sites under OGL, start now; (b) apply for TNA's free R&D licence and use Find Case Law XML, start in a few weeks; (c) stay on US CAP. A hybrid is possible: build on (a) and swap the loader if (b) is granted.
2. **Risk appetite on the OGL inference:** proceed on the published terms, or email the Supreme Court first and ask whether judgments are covered.
3. **Judgment text in the repo:** commit it (simple, reproducible, relies on the inference and brings a personal-data duty) or commit only the golden set, manifest and fetch script.
4. **Text source:** extract the court PDFs ourselves, or use the lexifina mirror and pin a commit hash.
5. **Legislation:** add cited Acts from legislation.gov.uk as a second corpus and query category, or keep to case law only.
6. **Yield prototype before committing:** run the regex over ~50 judgments and count in-corpus pinpoints. If strict yield stays under one per judgment, decide between more query judgments, short-form resolution, or route (b).
