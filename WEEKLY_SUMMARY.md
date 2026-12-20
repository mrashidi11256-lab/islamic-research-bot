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

