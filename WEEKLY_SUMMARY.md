## Weekly Top Picks: 2026-12-27

1. **Post-Snippet `Istidrāk` & Pivot Tail-Probe:** Classical Islamic compendia frequently lay out an opponent's argument or a weak (*marjūḥ*) view before pivoting to the actual ruling in the next paragraph, which top-*k* semantic retrieval often truncates. Running a scoped follow-up on the same EPUB to inspect the immediately trailing paragraph for pivot markers (`لٰكن`, `والصواب`, `والجواب`) stops the AI from attributing refuted or conditionalized positions to Athari or Hanbali authorities.

2. **Autoregressive Deferral via Inline Keys & Verification Ledger:** Generating volume/page numbers or hadith grades inline inside prose triggers next-token completion momentum, pushing models to hallucinate plausible coordinates from parametric memory. Replacing inline citations with abstract keys (`[CITE-1]`) resolved in a post-prose ledger—where the verbatim Arabic span must be pasted *before* extracting locators or gradings—mechanically exposes missing metadata and eliminates template-driven fabrication.

3. **Blind-First Two-Pass Retrieval (`Muʿtamad`-Before-`Fatwā`):** Retrieving classical Hanbali texts alongside persuasive contemporary fatwas in a single context window causes harmonization bleed that retroactively softens or alters the classical *madhhab* ruling. Freezing the late-Hanbali *muʿtamad* in an isolated first pass before querying Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, and the Permanent Committee individually guarantees accurate divergence tracking without conflating juristic methodologies.

4. **Chain-Scoped Verdict Quarantine (`Isnād` ≠ `Matn`):** LLMs routinely promote chain-only verdicts (`إسناده صحيح`, `رجاله ثقات`) into unconditional whole-hadith rulings (`صحيح`) while truncating trailing exception clauses (`دون` qualifiers). Enforcing a three-tier *takhrīj* taxonomy that quotes the Arabic *ḥukm* verbatim and explicitly flags unverified *matn* defects (*ʿilal*/*shudhūdh*) prevents certifying defective chains or rejected wording as authentic Sunnah.

5. **Polemical Evidence-Role Partition (`Iḥtijāj` vs. `Ilzām`):** Classical refutations routinely cite weak narrations or non-Muslim scriptures concessively (`ilzām`) to expose opponent contradictions alongside binding Islamic proofs (`iḥtijāj`). Tagging evidence roles prior to `dorar.net` auditing prevents the workflow from falsely discarding valid *ilzām* arguments over weak chains or elevating opponent citations into affirmed Athari proof.

6. **Interwoven `Matn`–`Sharḥ` (`Mamzūj`) Span Tagging:** Standard EPUB ingestion strips CSS classes from interwoven commentaries, silently merging the base author's wording with the commentator's prose before chunking. Pre-converting styled *matn* spans into explicit lexical delimiters (`⟦MATN: ...⟧`) and preventing splits before trailing qualifiers preserves authorial attribution across core Hanbali and creed *shurūḥ*.

7. **XHTML Table & Hemistich (`Abyāt`) Tuple Serialization:** NotebookLM's parser flattens HTML tables sequentially, destroying row–column alignment in sect-comparison matrices and severing poetic verses (*manẓūmāt*) mid-ruling. Pre-serializing table rows into header-labeled inline records and merging two-column hemistichs onto single lines prevents silent cross-column doctrinal swaps between Athari and sectarian tenets.

---

## Weekly Top Picks: 2026-12-20

1. **Authority-Tier Prefixing & Two-Phase Catalog Scoping**
Prefix EPUBs by tier (`[T1-CLASSICAL]` to `[T4-SURVEY]`) and pin a `00_CATALOG.md` index per notebook so queries first identify 3–5 primary files before retrieving with only those checked. This defeats NotebookLM survey crowding, where modern encyclopedias outrank dense classical works in saturated notebooks.

2. **Thematic Kitāb-Sharding for Mega-Compendia**
Split EPUBs exceeding 200,000 words (e.g., *Majmūʿ al-Fatāwā*, *al-Mughnī*) along top-level *Kitāb* headings into 100k–200k-word thematic shards before upload. This neutralizes NotebookLM's per-source passage cap, stopping decisive sub-topic rulings inside multi-volume works from losing top-k slots to shorter standalone epistles.

3. **Pre-Chunking CSS-Span Delimitation for Interleaved Matn & Sharḥ**
Run an XHTML preprocessor on Shamela commentaries to wrap styled *matn* spans in `«MATN»` delimiters and prepend a continuous `[MATN-ONLY]` chunk header. Because standard extractors strip CSS classes, this prevents silent voice conflation between base authors and commentators while restoring searchability to split *matn* clauses.

4. **Notebook-Isolated Dual-Pass Extraction (Muʿtamad vs. Fatwā)**
Split retrieval into two isolated lanes: Pass 1 queries only late Hanbali *muʿtamad* works (*al-Iqnāʿ*, *al-Muntahā*, and their commentaries—excluding *al-Sharḥ al-Mumtiʿ* and uncorroborated *Zād* clauses), while Pass 2 queries contemporary fatwas into a separate, non-editing block. Architectural isolation eliminates biographical bleed and *Zād*-deviation drift far more reliably than prompt-only separation rules.

5. **Locator-First Generation Order (`[RAW_LOCATOR]`)**
Force the model to emit a typed `[RAW_LOCATOR]` header (`VOL_PAGE`, `ENTRY_INDEX`, `HADITH_SCHEME`, `VERBATIM_HUKM`) strictly from retrieved chunks before writing prose, banning any citation absent from it. Generating locators first breaks autoregressive completion drift and stops sequential *athar* counters from being misread as page or *Ṣaḥīḥ* hadith numbers.

6. **Clause-Level Ziyādah Diff & Anti-Talfīq Rule**
Diff every corpus hadith verbatim against the exact graded `dorar.net` *matn*, isolating any added or altered operative words as `[Unverified Ziyādah/Variant]` for separate verification. This stops authenticity laundering—where a sound base narration silently validates a weak juristic or polemical addition—and prevents blended composite *mutūn*.

7. **Dialectical Attribution Split (`Manṭūq`, `Lāzim`, `Fa-in Qīla`)**
Tag every Notebook 07 opponent span strictly as `[MANṬŪQ]` (verbatim text), `[LĀZIM]` (refuter's deduced entailment), or `[FA-IN QĪLA]` (hypothetical rebuttal frame) before synthesis. Because chunking frequently clips framing particles (`yalzamuhum`, `fa-in qīla`), this prevents strawman refutations that turn a scholar's logical inference into an opponent's explicit quote.

---

## Weekly Top Picks: 2026-12-14

1. **Matn-Tahqiq Structural Ingestion Splitter**  
Strip footnote delimiters during source ingestion to separate modern editorial commentary from primary classical text, embedding the clean text while linking footnotes as relational metadata sub-chunks. This prevents retrieval models from attributing modern takhrīj to classical authors and eliminates mid-sentence legal splits across page boundaries.

2. **Hierarchical Bāb-Breadcrumb Chunk Injection**  
Preprocess classical texts by automatically injecting a rolling structural header (`[Kitāb > Bāb > Faṣl | Vol:Page]`) at 350-word intervals across paragraph boundaries before indexing. This solves anaphoric orphanage, ensuring that retrieved, isolated fiqh rulings retain their chapter-level scope, governing conditions, and dispensations.

3. **Opponent-Shubhah Polarity Inversion Gate**  
Inspect the ±150 token boundary surrounding retrieved claims in refutation literature for dialectical framing markers (e.g., "فإن قيل" versus "والجواب") before asserting authorial consensus. This prevents semantic search engines from misreading cited heretical premises as the Atharī author's affirmed doctrinal position.

4. **Rasm-Normalized Substring Output Gate**  
Apply deterministic orthographic normalization—stripping *tashkīl* and *taṭwīl*, and standardizing *hamzāt* and *tāʾ marbūṭah*—to mandate a 100% contiguous match between emitted quotes and raw retrieved chunks. This eliminates parametric autocomplete drift, blocking the model from contaminating classical Arabic citations with memorized, variant wordings.

5. **Adversative Pivot-Marker Boundary for Shurūḥ**  
Split contemporary legal commentaries into explicit pre-pivot and post-pivot slots using discourse-marker boundaries (e.g., parsing text between `والمذهب` and `لكن الراجح`). This stops generative models from conflating a contemporary scholar's personal preference (*ikhtiyār*) with the official, settled *muʿtamad* of the classical school.

6. **Isnād-Matn Typological Transmutation Lock**  
Enforce a hard schema boundary restricting chain-specific evaluations (e.g., "إسناده ضعيف" or "رجاله ثقات") from being synthesized into categorical text-level judgments (e.g., "الحديث ضعيف"). This prevents the research pipeline from prematurely rejecting sound texts that possess alternative supporting chains (*shawāhid*) or authenticating texts containing unassessed hidden defects (*'ilal*).

---

## Weekly Top Picks: 2026-12-06

1. **Matn-Tahqiq Structural Splitter for Shamela Ingestion**
Stripping editor footnotes (*taḥqīq*) and concatenating the primary *matn* across page breaks before chunking prevents modern verifier commentary from contaminating classical rulings or severing mid-sentence legal logic. Generating embeddings from diacritic-stripped text while storing the fully vocalized *matn* and linked footnote sub-chunks in the payload boosts vector recall without sacrificing grammatical precision in LLM generation.

2. **Cross-Riwāyah Lafẓ Isolation Protocol**
Enforcing a JSON schema that isolates a primary collection's verbatim *matn* from quarantined *ziyādāt* stops the model from blending memorized phrases across different *ḥadīth* compilations (*talfīq al-alfāẓ*). Each quarantined textual addition must carry its exact source and independent Dorar.net grading, preventing juristically significant clauses from being falsely attributed to compilers like al-Bukhārī.

3. **Dual-Slot JSON Schema with Madhhab-Ikhtiyār Divergence Flag**
Separating classical Ḥanbalī *muʿtamad* rulings and contemporary Salafi *fatāwā* into distinct JSON slots with an alignment flag prevents modern *tarjīḥāt* (such as Ibn ʿUthaymīn's *al-rājih*) from being mislabeled as the settled school position. Requiring explicit madhhab markers rather than inferring rulings from modern commentaries preserves clear boundaries between historic school transmission and contemporary preference.

4. **Ḥanbalī Muʿtamad Settlement Gate**
Adding a *Tartīb al-Kutub* validation rule restricts definitive madhhab claims to *Muntahā al-Irādāt* and *al-Iqnāʿ*, resolving disputes via *Ghāyat al-Muntahā* or flagging unresolved disagreement. Blocking earlier multi-*riwāyah* manuals like *al-Muqniʿ* and *al-Kāfī* from establishing the final *fatwā* stops discarded narrations or weak opinions from masquerading as settled school doctrine.

5. **Strict Epistemic-Silo Architecture with Intermediate Ingestion**
Partitioning NotebookLM into five isolated domain repositories (*Tafsīr*, *Ḥadīth*, *ʿAqīdah*, *Classical Fiqh*, and *Contemporary Fatāwā*) prevents cross-era vector dilution caused by NotebookLM flattening chunks across uploaded files. Exporting grounded Markdown summaries from each silo into a source-free sixth synthesis notebook lets final verdicts integrate multi-domain evidence without anachronistic cross-contamination.

---

## Weekly Top Picks: 2026-12-06

It looks like the research notes under **`## Run: 2026-12-06`** are missing or were cut off before being pasted.

Because there are no notes provided to review, I cannot extract the Top 5–7 upgrades without fabricating them. Please paste the automated research notes below, and I will immediately generate the prioritized digest following your exact format and 450-word limit.

---

