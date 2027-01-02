## Run: 2026-12-06

### Matn-Tahqiq Structural Splitter for Shamela Ingestion

**Technique:**
During Shamela (HTML/EPUB) ingestion, intercept footnote delimiters (e.g., horizontal rules `__________`, `[الهامش]`, or `class="footnote"`) before applying token splitters. Strip editor footnotes out of the primary text stream and concatenate the primary *matn*/*sharh* across page boundaries. 

Store the extracted footnotes as separate sub-chunks bound to the parent passage via `parent_chunk_id` and paragraph offsets. Strip diacritics (*tashkeel*) strictly for generating vector embeddings (e.g., using `pyarabic.araby.strip_tashkeel`), but retain the fully vocalized, footnote-free text in the vector database payload for LLM context injection.

```python
# Minimal preprocessing pipeline logic
matn, tahqiq = split_by_footnote_boundary(raw_page_text)
clean_matn = merge_cross_page_sentences(matn)
embedding_vector = embed_model.encode(strip_tashkeel(clean_matn))
db.upsert(
    vector=embedding_vector,
    payload={"matn": clean_matn, "tahqiq": tahqiq, "source": meta},
)
```

**Failure Mode Prevented:**
Naive chunking treats editor footnotes (manuscript variants, modern takhrij) as continuous text with the classical *matn*. This prevents the LLM from attributing contemporary verifiers' (e.g., Shu'ayb al-Arna'ut's) footnote commentary to the classical Hanbali author (e.g., Ibn Qudamah), and stops mid-sentence legal rulings from being severed by lengthy takhrij inserts.

### Deterministic Citation-Masking and Takhrij Attribution Constraint

**Prompt Implementation:**
Inject this exact directive into your system prompt:

```text
[CITATION INTEGRITY PROTOCOL]
1. Volume/Page Rule: You are strictly forbidden from outputting numeric volume, page, or hadith numbers unless they exist verbatim within the provided retrieved context. When citing from parametric memory, you must format the reference exclusively by chapter: "[Book Title], Kitāb [X], Bāb [Y] (Page/Vol: Requires Verification)."
2. Takhrij Rule: Never state an absolute grading (e.g., "Hadith Sahih") in isolation. Every hukm must strictly follow: "Graded [Hukm] by [Scholar] in [Work/Dorar.net Ref]." If the exact muhaddith (e.g., Al-Albani, Shu'ayb al-Arna'ut, or the author of the takhrij) is unverified in your retrieval data, output: "Grade: Unverified in context; check Dorar.net."
```

**Failure Mode Prevented:**
LLMs routinely synthesize plausible-sounding metadata by guessing volume and page coordinates to satisfy user queries, and apply blanket gradings ("Sahih") to weak or disputed narrations. This rule degrades unverified metadata to structural book-and-chapter markers and forces explicit scholar attribution for every ruling, eliminating citation hallucinations entirely.

### Dual-Slot JSON Schema with Madhhab-Ikhtiyar Divergence Flag

**Technique:**
Enforce a structured generation schema that mechanically segregates classical school transmission from contemporary *tarjīḥ* (preference):

```json
{
  "classical_hanbali_mutamad": {
    "ruling": "<Ruling strictly per Muntaha al-Iradat or al-Iqna>",
    "source_tier": "al-Muntaha | al-Iqna | Kashshaf al-Qina"
  },
  "contemporary_salafi_fatwa": {
    "scholar": "Ibn Baz | Ibn Uthaymeen | al-Fawzan | Lajnah",
    "ruling": "<Contemporary fatwa>",
    "alignment": "Follows Mu'tamad | Diverges via Tarjih"
  },
  "divergence_summary": "<Empty if alignment=Follows, else explain deviation>"
}
```

Prompt Rule:
> "Never infer the Hanbali *muʿtamad* from contemporary commentaries. In *al-Sharh al-Mumti'*, Ibn Uthaymeen's conclusion (*al-rājih*) is an *ikhtiyār*, not the madhhab. Only record the madhhab position if explicitly introduced by the author with phrases like 'wa al-madhhab...' or verified against classical matns."

**Failure Mode Prevented:**
Stops the AI from misattributing contemporary Salafi *tarjīḥāt* (often adopting Ibn Taymiyyah’s singular views or direct hadith-based departures) as the settled, historic Hanbali *muʿtamad* position.

### Cross-Riwāyah Lafẓ Isolation Protocol

**The Technique:**
Enforce a structural schema that prevents composite hadith wording by isolating additions (*ziyādāt*) into explicit slots:

```json
{
  "primary_source": "<e.g., Sahih al-Bukhari>",
  "verbatim_isolated_matn": "<text matching ONLY the primary source>",
  "quarantined_ziyadat": [
    {
      "variant_text": "<textual addition>",
      "exact_source": "<e.g., Sunan Abi Dawud>",
      "dorar_takhrij_verdict": "<verbatim grade from Dorar query>"
    }
  ]
}
```

Add this prompt rule:
> "Never output a composite text (*talfīq al-alfāẓ*). When attributing a ḥadīth to a specific compiler, output only the *matn* preserved in that exact collection. Any explanatory phrase, extra sentence, or distinct wording from parallel chains (*ṭuruq*) in other works (e.g., Muslim, Abū Dāwūd) must be stripped from `verbatim_isolated_matn` and quarantined into `quarantined_ziyadat` with its distinct chain evaluation from Dorar.net."

**Failure Mode Prevented:**
Eliminates **textual conflation** (*idrāj* / *talfīq*), where LLMs blend popular memorized wordings across different collections, erroneously asserting that a specific author (e.g., al-Bukhari) transmitted a juristically significant addition (*ziyādah*) that only exists in the *Sunan* or *Musnad* literature.

### Hanbali Mu'tamad Settlement Gate

**Technique:**
Implement a pre-response validation filter enforcing the classical Hanbali hierarchy of reference works (*Tartīb al-Kutub*). In your system prompt, insert this programmatic rule:

```text
FOR any claim stating "The Hanbali madhhab holds [X]":
1. Verify if [X] is explicitly settled in either *Muntahā al-Irādāt* (Ibn al-Najjār) or *al-Iqnā'* (al-Hajjāwī).
2. If both agree, declare [X] as "al-Mu'tamad".
3. If they conflict, resolve via *Ghāyat al-Muntahā* or explicitly output: "Disagreement between the late authorities (Khilāf bayna al-Muntahā wa-l-Iqnā')".
4. FORBID citing *al-Kāfī*, *al-Muqni'*, or *al-Muharrar* to establish the definitive madhhab view unless explicitly labeled as "an earlier stage riwāyah/wajh".
```

**Failure Mode Prevented:**
LLMs frequently cite multi-riwāyah pedagogical texts (like Ibn Qudāmah’s *al-Muqni'*) or isolated positions from earlier scholars, erroneously presenting a discarded *riwāyah* or weak *wajh* as the official, settled fatwa (*al-Mu'tamad*) of the Hanbali school.

### Strict Epistemic-Silo Architecture with Intermediate Ingestion

Configure the 6 NotebookLM workspaces into 5 strictly isolated primary repositories and 1 consolidation synthesis engine:
- **NB 1 (Naṣṣ & Tafsīr):** Qur'an and classical Athari tafsīr.
- **NB 2 (Ḥadīth & Takhrīj):** Canonical collections and dorar.net authentication data.
- **NB 3 (Atharī ʿAqīdah):** Classical creed manuals (e.g., *Uṣūl as-Sunnah*, *Sharḥ as-Sunnah*).
- **NB 4 (Classical Ḥanbalī Fiqh):** Core mutūn and shurūḥ (*Zād*, *al-Muqniʿ*, *al-Muntahā*, *al-Iqnāʿ*).
- **NB 5 (Contemporary Fatāwā):** Permanent Committee, Ibn Bāz, Ibn ʿUthaymīn, and al-Fawzān.
- **NB 6 (Synthesis Engine):** Houses *no* raw sourcebooks.

**Execution Rule:** Run targeted domain queries independently across Notebooks 1–5. Export the resulting grounded outputs as standardized Markdown summaries, then ingest *only these summaries* as temporary sources into Notebook 6 to generate the final synthesized research verdict.

**Failure Mode Prevented:**
Eliminates vector space dilution and cross-era epistemic pollution. NotebookLM natively flattens retrieved chunks across loaded files; this siloing prevents the model from anachronistically attributing a contemporary *ikhtiyār* (e.g., from Ibn ʿUthaymīn in NB 5) as the classical *muʿtamad* of al-Buhūtī (in NB 4), or contaminating Atharī creed deductions with fiqhi rukhṣah methodologies.

## Run: 2026-12-08

### Shared-Matn Commentary Quarantine Rule

Add this copy-paste constraint to your `basic-islam` and `advanced-islam` system prompts:

> **Source-Eligibility Rule:** Never use contemporary commentaries on Hanbali texts (such as Ibn Uthaymeen’s *Al-Sharh al-Mumti'* or al-Fawzan’s commentaries) to establish the Hanbali *mu'tamad*. Extract the *mu'tamad* exclusively from classical *muta'akhkhir* Hanbali references (e.g., *Al-Iqna'*, *Muntaha al-Iradat*, *Kashshaf al-Qina'*, *Sharh Muntaha al-Iradat*, and *Al-Rawd al-Murbi'*). Classify all contemporary *shuruh* strictly under the contemporary fatwa/*tarjih* layer, even when they quote a classical Hanbali *matn*.

**Failure Mode Prevented:**
In a NotebookLM corpus, contemporary *shuruh* on *Zad al-Mustaqni'* place the classical *matn* in the same chunk as the modern scholar's independent *tarjih*—where Ibn Uthaymeen or al-Fawzan frequently depart from the school based on their reading of the *dalil*. Without quarantining these commentaries to the fatwa layer, RAG retrieval routinely conflates a contemporary scholar’s *ikhtiyar* (or isolated *matn* phrasing that differs from *Al-Muntaha*) with the settled *mu'tamad* of the late Hanbali madhhab.

### Rasm-Normalized Substring Gate Against Autocomplete Drift

**Technique:** Mandate that all Arabic *matn* and classical quotes be wrapped in `<verbatim_ar src="[source_id]">` tags and checked by a deterministic pre-output gate before rendering. The gate applies *rasm* normalization to both the emitted quote and the raw retrieved `dorar.net` or NotebookLM chunk: stripping *tashkīl* and *tatwīl*, and normalizing *alif/hamzah* (`أ/إ/آ` → `ا`), *alif maqṣūrah* (`ى` → `ي`), and *tāʾ marbūṭah* (`ة` → `ه`). The normalized quote must pass a 100% contiguous substring match against the retrieved source chunk. Any mismatch rejects the quote or forces an explicit label: `[Cited bi-l-maʿnā — exact verbatim lafẓ not verified in retrieved chunk]`.

**Failure Mode Prevented:** Eliminates **parametric autocomplete drift**. When classical Hanbali works or Notebook 07 refutation texts cite a hadith partially or *bi-l-maʿnā*, LLMs routinely "complete" familiar Arabic wording from pre-training memory—silently injecting words from another *riwāyah*, dropping restrictive clauses, or emitting hybrid *mutūn* falsely attributed to the verified `dorar.net` grading or EPUB source.

### Ṣīghat at-Tamrīḍ Attribution Demotion Rule

**Technique:**
Implement a pre-synthesis verification filter that scans extracted scholarly citations for passive or non-assertive attribution markers (*ṣīghat al-tamrīḍ*: e.g., "رُوِيَ عَنْهُ", "قِيلَ", "نُقِلَ", "يُذْكَرُ"). When detected, the engine must:
1. Append an internal tag: `EPISTEMIC_STATUS: WEAK_REPORT`.
2. Block the claim from being asserted as the scholar's definitive position (*qawl* or *ikhtiyār*).
3. Require corroboration via an explicit assertive phrase (*ṣīghat al-jazm*: e.g., "نَصَّ عَلَيْهِ", "قَالَ", "اخْتَارَهُ", "أَفْتَى بِهِ") from an independent primary-source chunk within the corpus before rendering a final ruling.

**Failure Mode Prevented:**
Stops the AI from conflating exploratory marginalia, disputed attributions, or explicitly weakened historical transmissions (*riwāyāt da‘īfah* relayed by commentators using passive syntax) with the verified, settled verdicts of Imam Ahmad, Ibn Taymiyyah, or modern committee fatwas.

### Opponent-Shubhah Polarity Inversion Gate for Refutation Corpora

**Technique:**
Inject a strict discourse-polarity rule into the prompt layer when querying Notebook 07:

```text
[Rule: Refutation Polarity Filter]
Before extracting any doctrinal claim from Notebook 07 sources, inspect the immediate contextual boundaries (±150 tokens) for adversarial framing markers:
- Adversarial markers: "فإن قيل" (if it is said), "زعموا" (they claimed), "احتجوا بـ" (they argued with), "قال أهل البدع/الخصم" (the opponent said).
- Authorial resolution markers: "والجواب" (the response), "بل الصواب" (rather, the truth is), "فيقال لهم" (it is said to them).

If a target proposition sits within an adversarial frame without transitioning through a resolution marker, classify it as a cited *shubhah* (heretical counter-argument) and strictly prohibit attributing that stance to the author as *taqrīr* (doctrinal affirmation).
```

**Failure Mode It Prevents:**
NotebookLM retrieves dialectical refutations (e.g., Ibn Taymiyyah quoting al-Rāzī, or al-Dārimī quoting al-Marīsī) based on semantic density. Without this gate, the AI routinely inverts the author's creed, extracting the cited Mu'tazili, Ash'ari, or Jahmi premise as if it were the Athari author's own theological conclusion.

### Lāzim-al-Qawl & Istifṣāl Pre-Ḥukm Gate

**Copy-Paste Rule (for `radd-islam`):**
> Before issuing any refutation or ruling (*ḥukm*) retrieved from Notebook 07:
> 1. **Separate *Ṣarīḥ* from *Lāzim*:** Tag each attributed opponent position as either `[EXPLICIT_MADHHAB]` (explicitly affirmed by the sect/author) or `[LĀZIM_AL-QAWL]` (a logical entailment argued by the Athari refuter). Never present a *lāzim* as the opponent's explicit creed unless the source proves they accept that consequence.
> 2. **Enforce *Istifṣāl* on *Alfāẓ Mujmalah*:** Whenever an opponent uses equivocal terms (e.g., *jism*, *jihah*, *ḥayyiz*), unpack the valid and invalid meanings separately before affirming or negating.
> 3. **Gate *Takfīr* via Notebooks 01–06:** Distinguish *takfīr al-qawl/al-nawʿ* (ruling on a statement/act in the abstract) from *takfīr al-muʿayyan* (ruling on a specific person, requiring *iqāmat al-ḥujjah* and verifying *shurūṭ* and *mawāniʿ* from your fatwa/ʿaqīdah notebooks).

**Failure Mode Prevented:**
Prevents strawmanning opponents by converting an Athari scholar's *ilzām* into a false doctrinal attribution, blocks blanket rejections of ambiguous terms (*alfāẓ mujmalah*), and stops premature *takfīr al-muʿayyan* triggered by decontextualized polemical excerpts in Notebook 07.

### Hierarchical Bāb-Breadcrumb Injection for Classical EPUB Chunking

**Technique:** Before uploading Shamela-sourced EPUBs to NotebookLM, run an `ebooklib`/`BeautifulSoup` preprocessing pass over each XHTML spine file. Maintain a rolling heading stack (`<h1>` Kitāb → `<h2>` Bāb → `<h3>` Faṣl/Mas'alah) alongside the most recent volume/page marker. Inject a compact bracketed anchor—formatted as `[Kitāb > Bāb > Faṣl | Vol:Page]`—every ~350 words at paragraph boundaries. Simultaneously strip decorative *taṭwīl* (`U+0640`) to prevent token fragmentation, unify presentation-form Arabic ligatures, and keep *shaddah* intact so passive/causative verb forms remain distinct in retrieval.

**Failure Mode Prevented:** Eliminates **Contextual Scope Drift** and **Anaphoric Orphanage** across RAG chunks. Classical Hanbali fiqh manuals and fatwa compilations routinely state rulings using bare pronouns, ellipses, or exceptions whose governing subject sits pages earlier in the *Bāb* title. When NotebookLM chunks long EPUBs blindly, orphaned paragraphs lose their legal qualifier—causing the model to misapply a chapter-specific condition, dispensation, or narrated *ikhtilāf* as an unrestricted general ruling.

### Zero-Completion Citation Lock for Reflowable EPUBs

Reflowable EPUBs frequently strip print pagination and omit hadith numbers, triggering a specific LLM failure mode: **citation autocompletion**, where the model retrieves a genuine passage from NotebookLM and grafts memorized volume/page numbers or assumed gradings onto it.

**Copy-Paste Prompt Rule (add to `basic-islam`, `advanced-islam`, and `radd-islam`):**
> **LITERAL-TOKEN CITATION LOCK:** Never extrapolate missing locators or gradings from parametric memory. Every number (`Vol/Page`, `Hadith #`) and grading term (`Sahih`, `Hasan`, `Da'if`) in your response must exist as an explicit token inside the retrieved NotebookLM passage or active `dorar.net` result.
> - If the EPUB chunk lacks an inline page marker (e.g., `ص:` or `Vol/Page`), output `[EPUB: Unpaginated]`.
> - If a scholar quotes a narration without an explicit ruling and `dorar.net` was not queried, output `[Grading: Unverified — Query Dorar]`.

**Failure Mode Prevented:** Eliminates hybrid hallucinations—accurate classical text paired with counterfeit volume/page numbers or unverified gradings—and prevents the model from treating a scholar's ungraded *istidlal* (citing a narration as evidence) as an implicit *tashih*.

## Run: 2026-12-11

### Named-Nāqid Verbatim Quotation Lock for Ḥukm al-Ḥadīth

**Technique:**
Enforce a system prompt constraint banning passive-voice or unanchored hadith evaluations (e.g., "graded authentic," "it is ṣaḥīḥ," or defaulting to *ṣaḥīḥ* based on familiarity). Mandate a two-variable schema for any evaluation of a narration:

```yaml
hadith_evaluation:
  naqid_authority: "<Exact named scholar e.g., al-Albani / al-Tirmidhi / Ibn Hajar>"
  verbatim_hukm_clause: "<Direct verbatim quote of the grading clause from chunk>" # e.g., "إسناده حسن" or "ضعيف جدا"
```

If the retrieved chunk provides the matn or takhrīj but lacks an explicit, co-located grading clause by a named critic, the model must output `hukm: UNSTATED_IN_SOURCE` and is strictly prohibited from inferring the status from the collection name (e.g., assuming an entry in *Sunan Abī Dāwūd* is acceptable) or external parametric memory.

**Failure Mode Prevented:**
Eliminates synthetic hadith gradings generated by stochastic completion—where LLMs default to calling familiar texts *ṣaḥīḥ* or fabricate consensus—and stops the conflation of mere narratorial inclusion (*takhrīj*) with explicit critical authentication (*taṣḥīḥ*).

### Adversative Pivot-Marker Boundary for Contemporary Shurūḥ

**Technique:**  
Ingest and parse contemporary commentaries on Hanbali manuals (e.g., *al-Sharḥ al-Mumti‘*) and fatwa corpora using an explicit regex/prompt boundary centered on adversative *tarjīḥ* discourse markers:  
`/(?:والمذهب|المشهور عند الأصحاب|وعند الحنابلة).+?(?=(?:لكن الراجح|والأظهر|والصواب|والذي يترجح|والأقرب))/su`

Enforce an automated tagging split across the matched node:
1. **Pre-Pivot Clause:** Tag as `[Hanbali_Madhhab_Exposition]`. The AI may only use this segment to answer queries regarding the school's historical position.
2. **Post-Pivot Clause:** Tag as `[Contemporary_Ikhtiyar]`. The AI may only use this segment to represent the individual fatwa of the contemporary scholar (Ibn Baz, Ibn ‘Uthaymīn, etc.).
3. **Null-Pivot Fallback:** If the scholar expounds the *matn* without an adversative marker, tag the entire segment as `[Muasir_Taqrir_of_Matn]`, barring the AI from asserting an independent divergence.

**Failure Mode Prevented:**  
Eliminates "commentary conflation," where an AI mistakes a contemporary scholar’s neutral pedagogical explanation of a *Zād al-Mustaqni‘* passage for his actual personal fatwa, or conversely mistakes the scholar's personal *tarjīḥ* (often adopting Ibn Taymiyyah's choice) for the official *mu‘tamad* of the Hanbali school.

### Ziyādah-Ḥukm Decoupling Gate for Composite Takhrīj

**Technique:**
Implement a validation rule prohibiting the projection of a primary hadith’s ruling (*ḥukm al-aṣl*) onto textual additions (*ziyādāt*). In the ingestion and verification layer:
1. When retrieving takhrīj from dorar.net or classical *kutub al-takhrīj*, the system must parse the matn into two discrete fields: `[Aṣl_al-Matn]` and `[Ziyādah_Lafẓiyyah]`.
2. The AI is forbidden from outputting an overarching grade (e.g., *Ṣaḥīḥ*) for the composite sentence.
3. Every non-canonical or variant clause must require its own explicit nāqid-attributed evaluation (`[Ḥukm_al-Ziyādah]`). If a specific judgment for the variant phrase is absent in the verified corpus, the token `[Ziyādah: Ghayr Maḥkūm ‘Alayhā bi-’l-Istiqāl]` must be deterministically appended.

**Failure Mode Prevented:**
Eliminates **ruling contamination** (also known as *idrāj* leakage), where an AI cites an authenticated base hadith (e.g., from *Ṣaḥīḥ al-Bukhārī*) but incorporates an anomalous (*shādhah*) or interpolated (*mudrajah*) wording found only in secondary Sunan or Musnads, erroneously stamping the entire hybrid text with the *Ṣaḥīḥ* designation of the core tradition.

## Run: 2026-12-12

### Proxy-Ikhtiyār Lineage Isolation Gate

**Rule:**
When resolving Hanbali fiqh, forbid the engine from treating contemporary citations of "a narration from Ahmad" (*riwāyah*), "a face in the madhhab" (*wajh*), or the selections (*ikhtiyārāt*) of Ibn Taymiyyah and Ibn al-Qayyim found in modern fatwas (Ibn Bāz, Ibn ‘Uthaymīn, al-Fawzān, Lajnah) as the Hanbali *muʿtamad*. 

Enforce this constraint:
```markdown
IF contemporary_source asserts: [fatwa_ruling]
AND cites: [Riwāyah / Ikhtiyār Ibn Taymiyyah / Dalīl Tarjīḥ]
THEN tag strictly as: `ikhtiyār_muʿāṣir`
NEVER map to: `madhhab_muʿtamad` 
UNLESS corroborated by explicit lexical attribution to terminal settling texts (*Muntahā al-Irādāt*, *al-Iqnāʿ*, or *Ghāyat al-Muntahā*).
```

**Failure Mode Prevented:**
Prevents the frequent AI failure of misrepresenting contemporary Salafi tarjīḥ (which regularly adopts minority Hanbali narrations championed by Ibn Taymiyyah) as the official, settled *muʿtamad* position of the Hanbali madhhab.

### Isnad-Matn Typological Hukm-Transmutation Gate

**Rule Implementation:**
When parsing classical takhrīj outputs (e.g., Ibn Hajar, al-Zayla'ī, al-Albānī, or dorar.net extracts), enforce an immutable lexical boundary between chain-level and text-level judgments:

```text
IF takhrij_source CONTAINS ("إسناده صحيح" | "إسناده ضعيف" | "إسناده حسن" | "رجاله ثقات")
THEN:
  1. Set metadata flag: {scope: "isnad_only", absolute_matn_verdict: null}.
  2. STRICT PROHIBITION: Never synthesize, paraphrase, or output "الحديث صحيح" or "الحديث ضعيف".
  3. Emit the ruling solely using the exact retrieved phrase: e.g., "Ruling applies strictly to this isnad: [إسناده ضعيف]".
```

**Failure Mode Prevented:**
Eliminates **Hukm-Transmutation Error**, where AI falsely converts an *isnād*-specific ruling into an absolute *matn* ruling. This prevents the AI from erroneously rejecting a matn as "weak" when a muhaddith merely graded a single defective chain (`إسناده ضعيف`) despite existing authentic *mutāba'āt* and *shawāhid*, or prematurely declaring a text unequivocally authentic when the scholar verified the transmitters (`رجاله ثقات` / `إسناده صحيح`) while leaving hidden defects (*'ilal*) or irregularity (*shudhūdh*) unassessed.

### Rujūʿ-Aware Chronological Fatwā Precedence Gate

**Technique:**
When synthesizing rulings from individual authorities who held shifting opinions across their lifetimes (e.g., Imām Aḥmad’s variant narrations, or contemporary shifts in Ibn Bāz and Ibn ʿUthaymīn), the retrieval pipeline enforces an explicit *Rujūʿ* (retraction) verification step:

```text
IF Corpus contains an explicit marker of scholarly reversal:
   ("تراجَعَ عنه", "الرجوع عن هذا القول", "كنتُ أفتي بـ... والآن أرى", "القول الأخير")
THEN:
   1. Mask and quarantine the chronologically prior fatwā from the normative hukm slot.
   2. Route the early position strictly into a dedicated metadata slot: "historical_marju'_anhu".
   3. Emit the ruling exclusively based on the scholar’s finalized, settled position.
```

**Failure Mode Prevented:**
Prevents the AI from treating a scholar’s retracted early position as a co-equal, ongoing *ikhtiyār* or valid alternative ruling. It stops the model from presenting abandoned ijtihād (e.g., Ibn ʿUthaymīn’s earlier fatwās on certain contemporary financial transactions or contractual clauses that he explicitly retracted later in life) as his authentic, final *fatwā*.

### Wāqiʿat al-ʿAyn Universalization Barrier for Fatwā Corpora

**Technique:**  
Inject this deterministic constraint into queries routed to contemporary fatwā sources (Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, al-Lajnah al-Dāʾimah):

```markdown
[FATWA_CONTEXT_GATE]
IF the source text is an istiftāʾ (Q&A fatwā), extract and evaluate the questioner’s specific circumstantial qualifiers (e.g., darūrah, dār al-kufr residency, specific medical diagnosis, marital coercion, ignorance/jahl).
IF the muftī’s response is conditioned on these individual circumstances:
1. Tag the output: `[Hukm: Wāqiʿat ʿAyn / Context-Bound]`.
2. Explicitly output the operative ʿillah/contextual condition.
3. FORBID extrapolating or phrasing the text as a general normative rule (aṣl kullī) or muʿtamad madhhab ruling.
ELSE:
Tag as `[Hukm: Fatwā ʿĀmmah]`.
```

**Failure Mode Prevented:**  
Prevents NotebookLM from universalizing situational dispensations (*rukhaṣ*) or case-specific legal determinations (*qaḍāyā al-aʿyān*) into absolute, unrestricted legal rulings across the general fiqh and ʿaqīdah synthesis.

### Ex-Corpus Canonical Drift Barrier for Polemical Excerpts

**Technique:**
In the `radd-islam` extraction pipeline, when an Athari refutation work (e.g., *Al-Jawāb al-Ṣaḥīḥ*, *Minhāj al-Sunnah*) cites an external target text (Biblical passages, Apocrypha, Shīʿī collections like *al-Kāfī*, or Muʿtazilī treatises), enforce a strict token-level quarantine:

```text
[POLEMICAL_EXCERPT_RULE]
IF source_chunk cites non-Sunni or non-Muslim scripture/corpus:
1. Retain ONLY the exact Arabic phrasing transmitted within the notebook chunk.
2. HARD PROHIBITION: Do not "correct," harmonize, or complete the quote using pre-trained external canons (e.g., Van Dyck Arabic Bible, standard printed Usūl al-Kāfī).
3. Append metadata flag: [quoted_as_transmitted_by_author: verbatim]
4. If the Athari author critiques a translation defect or specific textual variant, isolate that variant without cross-referencing modern standard editions unless explicitly present in Notebook 07.
```

**Failure Mode Prevented:**
Prevents the LLM's parametric memory from silently overwriting the polemicist’s historical, manuscript-specific, or translation-variant citation with modern standard editions. This eliminates false "textual misquotation" hallucinations against classical Athari scholars and prevents strawmanning opponents through external retrofits.

### Bipartite Istifṣāl Disjunction Constraint for Muwādaʿāt Kalāmiyyah

**Technique:**
When cross-referencing Notebook 07 refutations against Notebooks 01–06 on non-scriptural, ambiguous scholastic terms (*alfāẓ mujmalah/muḥdathah*, e.g., *al-jiha*, *al-jism*, *al-ḥayyiz*, *ḥulūl al-ḥawādith*), inject a deterministic schema lock that strictly forbids binary affirmation (*ithbāt*) or negation (*nafy*). The system must force a two-part resolution:
1. **Lafẓ Clause:** State *tawaqquf* on the unlegislated term itself (neither affirming nor negating the raw word, as it lacks revelatory origin).
2. **Maʿnā Clause:** Partition the term into a mandatory bipartite disjunction:
   - *Al-Maʿnā al-Bāṭil:* The false meaning intended by innovators (and what the texts negate).
   - *Al-Maʿnā al-Ṣaḥīḥ:* The sound meaning established by the Qur'an and Sunnah (and what the texts affirm).

```json
"istifsal_lock": {
  "muhmal_term": "string",
  "lafz_status": "tawaqquf_muhdath",
  "fasl_al_khitab": {
    "affirmative_scriptural_correlate": "string",
    "negated_philosophical_corruption": "string"
  }
}
```

**Failure Mode Prevented:**
Prevents the model from misattributing philosophical constructs to primary Athari sources (e.g., claiming Notebooks 01–06 assert Allah is in a *jiha* or unconditionally deny *harakah*) when synthesizing dialectical counter-arguments from Notebook 07.

## Run: 2026-12-14

### Early-Salaf Karāhah Semantic-Shift Gate

**Technique:**
Inject a deterministic parser rule into the fiqh extraction pipeline:
Whenever an excerpt is retrieved from Imām Aḥmad, *Kutub al-Masā'il*, or early Atharī musannafāt containing expressions of caution—specifically `أكرهه` (*akrahuhu*), `لا يعجبني` (*lā yuʿjibunī*), or `لا أستحسنه` (*lā astaḥsinuh*)—the LLM is hard-coded from mapping the ruling directly to *Karāhat Tanzīh* (non-sinful dislike). 

The LLM must tag the output: `[Iṣṭilāḥ Mutaqaddim: Muḥtamal lit-Taḥrīm]` and query downstream Hanbali taḥrīr works (*al-Muqniʿ*, *al-Inṣāf*, or *Kashshāf al-Qināʿ*) to determine whether the madhhab settled the *riwāyah* as *Taḥrīm* (prohibition) or *Tanzīh*. If no downstream clarification is retrieved, the LLM must present the raw text without assigning a final taklīfī category.

**Failure Mode Prevented:**
Prevents modern Uṣūlī semantic drift where LLMs mistake the early Salaf’s cautious phrasing (rooted in Qur’anic piety, where *makrūh* often designated the explicitly forbidden) for the technical post-classical category of *makrūh tanzīhī*, which would erroneously inform users that a prohibited act carries no sin.

## Run: 2026-12-15

### Sectarian Autonym Disambiguation Gate

**Rule:**
When querying Notebook 07 (*Refutations, Sects & Religions*) or polemical commentary in Notebooks 01–06, enforce an explicit speaker-verification lock on honorific autonyms:
```text
IF a retrieved chunk asserts a doctrine using "Ahl al-Sunnah", "Ahl al-Ḥaqq", "Ahl al-Jamāʿah", or "Ahl al-Tawḥīd wa-l-ʿAdl", 
VERIFY whether the speaker is:
(a) The Athari author stating normative doctrine, OR
(b) An opponent quoted via ḥikāyah (e.g., an Ashʿarī, Muʿtazilī, or Jahmī excerpt claiming the title for their own faction).
IF (b), tag as [OPPONENT_AUTONYM] and strictly quarantine the asserted doctrine from Athari/Salafi consensus slots.
```

**Failure Mode Prevented:**
In classical refutation literature (e.g., *al-Radd ʿalā al-Zanādiqah*, *Darʾ al-Taʿāruḍ*), heresiographical excerpts regularly quote opponents who self-identify as "Ahl al-Sunnah" or claim "ijmāʿ of the believers." Without this gate, vector retrieval matches positive strings like *"Ahl al-Sunnah agree that..."* from within quoted opponent polemics, causing the AI to hallucinate and output Ashʿarī, Muʿtazilī, or Jahmī kalām formulations as authentic Athari orthodoxy.

### Ilzām Dialectical-Citation Freeze Gate

**Technique:**
When processing text where an Athari author cites an opponent’s corpus for internal dialectical binding (*bāb al-ilzām bi-kutubihim*—e.g., Torah/Gospel passages in *Iẓhār al-Ḥaqq*, Shīʿī narrations from *al-Kāfī* in *Minhāj as-Sunnah*, or Muʿtazilī treatises):

1. **Tag & Isolate:** Mark extracted opponent citations with `[Corpus: Ilzām-External]`.
2. **Lookup Freeze:** Hard-block the retrieval engine from cross-referencing external Sunni takhrīj databases (e.g., dorar.net) or contemporary standard scripture translations (e.g., Van Dyck, KJV) to "correct," re-versify, or harmonize the quote.
3. **Preserve As-Transmitted:** Output the reference, numbering, and matn strictly as recorded by the refuting author.
4. **Isnad Quarantine:** Bar the model from applying Sunni *ʿilm ar-rijāl* judgments to heterodox chains unless the primary Athari author explicitly performs that critique in the chunk.

**Failure Mode Prevented:**
Prevents "corrective hallucination," where modern RAG pipelines silently alter archaic biblical chapter mappings or sectarian wording to match modern canons, falsely flagging the Athari author as inaccurate, or misapplying Sunni takhrīj rules to heterodox texts cited purely for polemical concession.

### Asymmetric Register Re-Anchoring Gate for Cross-Notebook Istifṣāl

**Technique:**
When cross-referencing Notebook 07 against primary notebooks (01–06), enforce a unidirectional caveat-inheritance lock. If Notebook 07 yields a dialectical judgment, blanket condemnation, or polemical shorthand involving an ambiguous/un-legislated term (*lafẓ mujmal*, e.g., *jiha*, *ḥayyiz*, *ḥawādith*), the system is strictly prohibited from emitting a definitive ḥukm based on Notebook 07 alone. 

Instead, it must execute an automated re-anchoring query to Notebooks 01–03 (canonical Athari creed/uṣūl) to retrieve the didactic *istifṣāl* breakdown (*in urīda bihi kadhā fa-ḥaqq, wa-in urīda bihi kadhā fa-bāṭil*) and verify individual application caveats (*shurūṭ wa-mawāniʿ*). If the primary notebooks contain an explicit semantic parsing not articulated in Notebook 07’s polemical context, the pipeline forces the synthesis to subordinate Notebook 07's adversarial formulation to Notebook 01–03's didactic *tafṣīl*.

**Failure Mode Prevented:**
Prevents the model from transmuting contextual polemical denouncements or situational dialectical broadsides from Notebook 07 into crude, universal takfīr/tabdīʿ rulings, which strips away the rigorous scholastic *istifṣāl* and epistemic impediments (*mawāniʿ*) established in authoritative Athari pedagogical manuals.

### Intra-Page Footnote-Separator Purge and Dynamic Re-Anchoring

**Technique:**
During pre-chunking preprocessing of raw Shamela and classical EPUB exports, intercept intra-page divider strings (e.g., `_{3,}`, `={3,}`, or `[-_]{4,}`) that demarcate bottom-of-page tahqīq/footnotes from the upper matn. Execute a two-pass parser:
1. Extract bracketed digit markers `[1]`, `(١)` within the upper matn into an anchor index.
2. Sever the sub-divider footnote block completely from the body token stream. Map each note to its parent chunk as structured metadata (`"tahqiq_notes": {"1": "..."}`) rather than inline text.
3. Stitch adjacent page matn boundaries across page-break tags (`[الجزء: X، الصفحة: Y]`) prior to applying sliding-window chunking.

**Failure Mode Prevented:**
Prevents "footnote-bleeding" hallucinations, where terminal editor commentary, biographical notices, or takhrīj footnotes at the foot of Page $N$ are ingested as the direct syntactic and grammatical continuation of the author’s primary matn opening Page $N+1$, which otherwise causes models to misattribute contemporary muḥaqqiq judgments to classical Hanbali a’immah.

### Substring-Strict Locator & Ḥukm Extraction Gate

**Technique:**
Inject this negative constraint into the system prompt:
```text
[LOCATOR & ḤUKM PROTOCOL]
1. Never emit a volume, page, or hadith number unless the exact digits exist as an unbroken substring inside the retrieved chunk. If the text cites "رواه أحمد" without digits, output only "Musnad Aḥmad [Pagination absent in excerpt]". Never interpolate standard print editions.
2. Never infer or calculate a hadith grading from the narrator chain or source prestige. Emit a grading ONLY if a named nāqid (e.g., al-Albānī, Ibn Bāz, al-Arna'ūṭ) explicitly issues a literal ḥukm (e.g., "صحيح", "إسناده ضعيف") inside the snippet. 
3. If takhrīj is present without an explicit grading token from an authority, mandate: "Ḥukm: Not evaluated in excerpt; requires takhrīj verification via Dorar.net."
```

**Failure Mode Prevented:**
Stops LLMs from treating volume/page numbers as statistical punctuation (e.g., inventing Dar Ihya or Dar al-Kutub pagination) and prevents "prestige-inferred gradings" where the model assumes unexamined narrations in *Musnad Ahmad*, *al-Bayhaqī*, or *al-Ṭabarānī* are automatically *ḥasan* or *ṣaḥīḥ*.

### Intra-Fatwa Madhhab-Tarjīḥ Decoupling Gate

**Rule:**  
When ingesting contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Lajnah), implement an intra-document lexical cleavage filter. The parser must split the response into two non-overlapping streams based on syntactical anchors:

1. **Madhhab-Transmission Stream:** Triggered by reporting markers (`والمذهب`, `المشهور عند الأصحاب`, `نص عليه الإمام`). Text governed by these markers is routed strictly to the classical Hanbali candidate pool and must be validated against late authorities (*al-Iqnāʿ*, *al-Muntahā*, *Kashshāf al-Qināʿ*). It is forbidden to attribute these statements as the contemporary scholar’s personal *fatwā*.
2. **Contemporary Ikhtiyār Stream:** Triggered by decisive preference markers (`والراجح`, `والصواب`, `والذي نفتي به`, `والأظهر`). Text governed by these markers is restricted entirely to the contemporary authority's slot.

Cross-slot inheritance is strictly blocked: an *ikhtiyār* marker nullifies the madhhab classification for that clause, and a madhhab marker strips the contemporary scholar's personal epistemic endorsement.

**Failure Mode Prevented:**  
Prevents false-synthesis errors where an LLM conflates Ibn Uthaymeen’s or Ibn Baz’s personal *tarjīḥ* (often following Shaykh al-Islām Ibn Taymiyyah) with the official Hanbali *muʿtamad*, or conversely cites the *muʿtamad* text merely quoted for critique as the mufti's active ruling.

## Run: 2026-12-16

### Opponent-Canon Verbatim Freeze and Takhrij-Exclusion Rule

**Technique:**
When processing citations of non-Muslim scriptures (Torah, Injil) or heterodox sectarian corpora (e.g., *al-Kāfī*, Muʿtazilī treatises) found within Athari refutations:
1. **Verbatim Lexical Freeze:** Enforce a strict copy-lock on the exact Arabic phrasing preserved in the source chunk. Forbid the model from normalizing, substituting, or "correcting" the passage against modern external translations (e.g., Smith-Van Dyck Arabic Bible) or modern critical editions of sectarian books.
2. **Takhrij Suppression Gate:** Tag every opponent-text excerpt as `[Type: Opponent Source / Dialectical Citation]`. Programmatically bypass Sunni isnad verification engines (Dorar.net, rijāl databases) and forbid generating Sunni ḥadīth verdicts (*ṣaḥīḥ*, *ḍaʿīf*, *mawḍūʿ*) for these citations, unless the Athari author explicitly articulates that specific ḥukm on the excerpt within the retrieved chunk.

**Failure Mode Prevented:**
Prevents two critical hallucinations: (1) silent substitution of historical polemical quotations with modern external translations, distorting the author’s targeted lexical refutation, and (2) epistemological category errors where the AI subjects non-Islamic scriptures or raw sectarian quotations to Sunni isnad takhrīj and jarḥ wa taʿdīl.

### Polemical-Shorthand Istifṣāl Reconstitution Gate

**Technique:**
When Notebook 07 refutations cite shorthand rejections or polemical summaries of ambiguous theological expressions (e.g., *al-jiha*, *al-jism*, *al-ḥadd*, *al-ḥulūl*), the engine must block output generation until it executes an automated cross-query to Notebooks 01–06 to reconstitute the classical Athari *istifṣāl* matrix. The final response must instantiate a tripartite schema:
1. **Lafẓ (Wording):** Classified strictly as an innovated term (*lafẓ mubtadaʿ/mujmal*) neither affirmed nor denied textually.
2. **Tafṣīl al-Maʿnā (Semantic Bipartition):** Explicitly decouples the sound meaning affirmed by the Sunnah (*al-maʿnā al-ḥaqq*) from the false meaning negated (*al-maʿnā al-bāṭil*).
3. **Specialist Caveat Lock:** Verbatim extraction of the academic caveat from Notebooks 01–06 (e.g., Ibn Taymiyyah, Ibn Baz, Ibn Uthaymeen) mandating inquiry into the speaker’s intended meaning (*istifṣāl ʿan murād al-mutakallim*) before issuing any *ḥukm* on the individual.

**Failure Mode Prevented:**
Stops the model from flattening Notebook 07’s blunt dialectical repudiations into categorical theological denials/affirmations of the raw terms, and prevents it from issuing unhedged *tabdīʿ* or *takfīr* on ambiguous phrasing without the mandatory Athari semantic clarification and individual-intent safeguards.

### Ḥāshiyah Lemmatic "Qawluh" Context-Binding Preprocessor

**Technique:**
During Shamela/EPUB chunking of glosses and super-commentaries (e.g., *Ḥāshiyat ar-Rawḍ al-Murbiʿ*), identify every lemmatic anchor pattern: `قوله:` or `(قوله: ...)`. When splitting chunks, enforce an absolute boundary lock:
1. Never split between a `قوله` lemma and its immediate explanatory predication.
2. If a comment spans multiple chunks, inject a synthetic header into all subsequent child chunks containing the active lemma and its closest preceding sentence from the base text: `[Base-Lemma: قوله (كذا) — Topic: <Bāb>]`.

**Failure Mode Prevented:**
In classical ḥawāshī, jurists analyze rulings starting only with isolated fragments (e.g., `قوله: (ولا يصح)` or `قوله: (ويحرم)`). Arbitrary token-limit chunking leaves the analytical fiqh text completely severed from the underlying act being ruled upon. This preprocessor prevents retrieval engines from surfacing an isolated ruling without its subject, which causes LLMs to falsely bind severe rulings (prohibition/invalidity) to unrelated neighboring actions.

### Extrinsic Apparatus Amnesia & Span-Locked Token Rule

**Technique:**
Inject the following invariant rule into the prompt contract:

```text
[APPARATUS AMNESIA LOCK]
Treat all parametric pre-training memory of print edition locators (Volume/Page/Hadith #) and scholars' takhrīj judgments as purged. 
You may emit a locator or grading (e.g., "ṣaḥīḥ", "ḥasan", "ḍaʿīf") IF AND ONLY IF:
1. The exact digits or grading terminology appear as an unbroken lexical substring in the active chunk.
2. The grading is explicitly bound to a named nāqid within the same sentence (e.g., "قال الدارقطني: ...").
If either element is absent from the text chunk, you must output `[LOCATOR_UNINDEXED]` or `[ḤUKM_OMITTED_IN_SOURCE]`. Any extrapolation from outside the context window is an epistemic breach.
```

**Failure Mode Prevented:**
Stops LLMs from using latent pre-training weights to auto-complete standard Dar-published print pagination (e.g., hallucinating volume/page citations for *Majmūʿ al-Fatāwá*) or silently interpolating modern takhrīj determinations (e.g., reflexively appending al-Albānī's verdict onto bare classical *kutub al-mutūn* or reflowable EPUBs lacking tahqīq margins).

### Istidlāl-Only Fatwā Biographical-Bleed Firewall

**Technique:**
Enforce a structural rule forbidding the AI from inferring the classical Hanbali mu'tamad from contemporary fatwās (Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, Permanent Committee) based solely on biographical affiliation. The engine may only populate a `Hanbali_Mu'tamad` field if the retrieved text explicitly quotes the late canonical codifications (*al-Iqnāʿ*, *al-Muntahā*, *Ghāyat al-Muntahā*, *al-Inṣāf*) or contains explicit Madhhab-declarative markers (*«al-mashhūr min al-madhhab»*, *«ʿalayhi al-aṣḥāb»*). 

If a contemporary fatwā derives a ḥukm purely through primary scripture (*istidlāl bi-l-adillah*) or via the independent choices of Ibn Taymiyyah or Ibn al-Qayyim without anchoring to those twin pillars, the extraction engine must tag the ruling exclusively as `Contemporary_Tarjīḥ` or `Ikhtiyār`, hard-locking the `Hanbali_Mu'tamad` slot to `NULL` pending separate retrieval from verified classical fiqh chunks.

**Failure Mode Prevented:**
Stops "biographical bleed," wherein models misattribute a contemporary Saudi scholar’s direct-dalīl ijtihād or non-Madhhab preference to the classical Hanbali school merely because the jurist operates within a historically Hanbali academic lineage.

### Tripartite [Mukhrij-Ṣaḥābī-Matn] Anchor Gate

**Rule:**
When verifying hadith (*takhrīj*) or validating Arabic matn quotations across primary EPUBs and dorar.net, enforce a deterministic 3-tuple binding: 
`[Mukhrij (Collector) + Ṣaḥābī (First-Tier Narrator) + Verbatim Matn Substring]`.

1. The model must extract and cross-reference all three tokens simultaneously before confirming any Takhrīj attribution.
2. If the semantic matn exists in canonical collections (e.g., *al-Bukhārī* or *Muslim*) but originates from a different Companion than the one cited in the EPUB source text (e.g., text cites *Jābir*, but the canonical match is via *Abū Hurayrah*), the model must **never** report the source citation as verified.
3. The AI must trigger an `Ikhtilāf al-Makhraj` flag, isolate the text-specific chain, and restrict the ḥukm strictly to the cited Companion’s specific *ṭarīq*.

**Failure Mode Prevented:**
Eliminates **phantom cross-riwāyah validation**, where an AI falsely confirms a specific, potentially weak or debated chain cited in classical Hanbali fiqh or refutation treatises as "Ṣaḥīḥ (Muttafaqun ‘Alayh)" simply because an identical or similar matn exists elsewhere via an alternate Companion, obscuring critical chain-specific defects (*‘ilal*).

## Run: 2026-12-16

### Intermediary-Hop (`Naql bi-l-Wāsiṭah`) & Paraphrase-Demarcation Audit

**Rule (add to `radd-islam` pre-output audit):**
Before finalizing any refutation from Notebook 07, audit every extracted citation under three mandatory checks:
1. **Intermediary-Hop Disclosure:** Never present an opponent text or non-Muslim scripture as directly consulted unless its own source EPUB is in the active retrieval set. Format strictly as: `[Refuting Author] in [Work] transmits from [Target Source/Edition]`.
2. **Verbatim vs. Paraphrase Split:** Use quotation marks *only* when the retrieved chunk explicitly signals verbatim text (e.g., *bi-lafẓih*, *naṣṣuh*, guillemets). Otherwise, strip quotation marks and prefix `[Author's Summary/Paraphrase]`—preserving classical Arabic scripture renderings exactly as retrieved without silently updating wording or chapter/verse numbering from parametric memory.
3. **Hadith Verification Tag:** Cross-check every hadith—whether cited by the refuter or the opponent—against `dorar.net`. Append `[dorar.net: <scholar/ruling>]` or `[Unverified on dorar.net — do not cite as ḥujjah]`.

**Failure Mode Prevented:**
Prevents **chain-collapse hallucination** and **strawmanning**—where RAG disguises a polemicist's paraphrase as an opponent's verbatim admission, overwrites older unnumbered Arabic Bible translations with memorized modern verse numbers, or launders unverified narrations quoted in polemics into established Sunnah proofs.

### Specialist-Caveat (`Qayd`) Lock for Cross-Notebook Synthesis

Add a mandatory pre-synthesis step in `advanced-islam` and `radd-islam` whenever a query retrieves shared terms or rulings from both Notebook 07 and Notebooks 01–06:

**Copy-Paste Prompt Rule:**
> Before issuing any ruling across Notebook 07 and Notebooks 01–06, extract an **Istifṣāl & Qayd Ledger** for every shared theological, sectarian, or methodological term: (1) its valid Sharʿī/Salaf sense and scope in Notebooks 01–06, (2) its innovated or sectarian sense in Notebook 07, and (3) every specialist *qayd* (restrictive condition, era boundary between *mutaqaddimūn* and *muta'akhkhirūn*, *al-ḥukm ʿalā al-qawl* vs. *al-muʿayyan* distinction, or attribution-verification caveat). Never compress, generalize, or drop conditional clauses (`bi-sharṭ`, `in qaṣada`, `mā lam`) when merging passages into the final answer.

**Failure Mode Prevented:**
Cross-notebook synthesis often causes **conflated flattening**: the model merges a refutation from Notebook 07 with a primary text from Notebooks 01–06 that shares an ambiguous *lafẓ*, while silently pruning specialist caveats during summarization. Locking the ledger before synthesis enforces *istifṣāl* and prevents unqualified blanket rulings or misapplied *takfīr/tabdīʿ*.

### Mid-Clause Page-Break Re-Stitching & Tatwīl Purge for Shamela EPUBs

Run a deterministic XHTML preprocessor on Shamela-exported EPUBs before NotebookLM ingestion:
1. **Typographic Normalization:** Strip all *tatwīl* (`U+0640`) and zero-width characters (`U+200B–U+200D`), and normalize Arabic presentation forms (`U+FB50–U+FEFC`) to canonical Unicode while preserving *tashkīl* (`U+064B–U+0655`) for morphological disambiguation.
2. **Clause-Continuity Merge:** Locate inline print-page markers (e.g., `span.PageNumber` or standalone `(Vol/Page)` tokens) separating two `<p>` elements where the first `<p>` lacks terminal punctuation (`.`, `؟`, `!`, `»`) and the next begins mid-clause (e.g., with `إلا`, `بشرط`, `ما لم`, or a continuing predicate).
3. **Locator Hoisting:** Merge the split `<p>` blocks into one unbroken syntactic unit and relocate the `[Vol:Page]` tag immediately after the completed sentence's terminal punctuation.

**Failure Mode Prevented:** Eliminates *tatwīl*-induced retrieval misses (stretched headings or words failing to match canonical queries) without stripping the *tashkīl* needed to distinguish homographs (e.g., active *muḥaddith* vs. passive *muḥdath*), and prevents chunkers from severing an exception (*istithnāʾ*) or stipulation (*sharṭ*) from its *ḥukm* across arbitrary print-page breaks.

### Anti-Interpolation & Null-Grading Sentinel Rule

Add this copy-paste constraint to the system instructions for `basic-islam`, `advanced-islam`, and `radd-islam`:

> **STRICT LOCATOR & GRADING SENTINEL:**
> 1. **No Arithmetic Extrapolation:** Never increment or infer a volume, page, or hadith number from a preceding marker. If a quoted passage appears after `[جـ X / ص Y]` with no newer marker in the retrieved chunk, never estimate `ص Y+1`; cite only the last explicit marker or output `[Locator Unverified]`. Never assign `[N+1]` to an unnumbered narration following hadith `[N]`, nor infer a missing volume number from a neighboring chunk.
> 2. **Mandatory Null-Grading Token:** Never supply a hadith grading from pre-training memory. Unless an explicit *ḥukm* appears verbatim in the retrieved EPUB chunk or an active `dorar.net` verification result is in the current turn, output `[Ḥukm Unverified — Requires Dorar Check]`.

**Failure Mode Prevented:**
In long Shamela EPUB chunks spanning multiple print pages—or chapters listing sequential narrations where one number is omitted—LLMs routinely "estimate" page turns (`Y+1`) and sequential hadith numbers (`N+1`), or silently inject memorized gradings when a classical *fiqh* or *radd* source quotes an ungraded narration.

### Asymmetric-Coverage Takhrīj Prohibition (Silence ≠ Endorsement)

Classical Hanbali *mu'tamad* works and contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee) have asymmetric scope: fatwas cover modern *nawāzil* absent from classical *mutūn*, while *mutūn* detail *furū'* absent from retrieved fatwas.

**Copy-Paste Rule (`advanced-islam`):**
> **Coverage-Boundary Lock:** Populate `Hanbali_Mutamad` and `Contemporary_Fatwa` independently without cross-corpus inference:
> 1. If a *nāzilah* has no explicit ruling in the *mu'tamad* corpus, output `NO_CLASSICAL_MANṢŪṢ`. Never perform AI *takhrīj* from classical *qawā'id* and label it *mu'tamad*.
> 2. If a classical *far'* lacks an explicit fatwa for any of the four authorities, output `UNADDRESSED_IN_CORPUS` per authority; never infer silent agreement with the *mu'tamad* or merge the four into a single consensus.

**Failure Mode Prevented:**
Eliminates **cross-corpus backfilling**: inventing a "Hanbali *mu'tamad* position" on modern *nawāzil* via unauthorized *qiyās*, and falsely imputing silent *mu'tamad* endorsement—or false unanimity—across Ibn Baz, Ibn Uthaymeen, al-Fawzan, and the Permanent Committee when a corpus is simply silent.

### Dual-Pass Rasm/Tashkīl Diff and Anti-Auto-Vocalization Gate

**Technique & Copy-Paste Rule:**
Enforce a two-pass verification pipeline whenever checking Arabic *aḥādīth* or scholarly quotes across `dorar.net` and NotebookLM EPUBs:
1. **Retrieval Pass:** Temporarily strip diacritics (`tashkīl`/`shaddah`) solely to locate candidate spans.
2. **Verification Pass:** Run a strict character-level diff against the unstripped source text.

Add this rule to `basic-islam`, `advanced-islam`, and `radd-islam`:
> *"Never inject, complete, or 'correct' Arabic diacritics from memory onto an unvocalized or partially vocalized EPUB excerpt. After locating a match via stripped search, verify all vocalized characters in the source verbatim. Flag any diacritic divergence—especially `shaddah`, active/passive voice markers, or `iʿrāb` endings—and never label an auto-vocalized or homograph-collapsed match as verbatim."*

**Failure Mode Prevented:**
Prevents two silent corruption vectors: (1) false "verbatim" passes when diacritic-stripping masks meaning-reversing homographs in *ḥadīth* *mutūn* or Notebook 07 polemical citations, and (2) LLM memory-injected vocalization that alters a legal ruling or creedal attribution while appearing directly sourced from a Shamela EPUB.

## Run: 2026-12-17

### Muṭlaq-vs-Muʿayyan Ruling Scope & Māniʿ-Propagation Lock

**Copy-Paste Rule / Technique:**
When cross-referencing a Notebook 07 refutation verdict (*kufr*, *shirk*, or *bidʿah*) with primary creed, hadith, or fatwa sources (Notebooks 01–06), enforce a mandatory two-step *istifṣāl* schema before rendering any ruling:
1. **Proposition-vs-Person Split (`al-Qawl` vs. `al-Muʿayyan`):** Tag every Notebook 07 condemnation as `general_proposition_ruling` (*ḥukm muṭlaq*) unless the source text explicitly adjudicates a named individual after inquiry.
2. **Caveat Inheritance (`Shurūṭ & Mawāniʿ`):** Cross-query Notebooks 01–06 for the corresponding Athari/Hanbali conditions and impediments—such as *iqāmat al-ḥujjah* (establishment of proof), excusable *jahl* (ignorance), or *taʾwīl* (misinterpretation)—and lock them into a non-omissible `individual_application_caveat` field alongside the refutation summary. Never merge a Notebook 07 *muṭlaq* denunciation directly into a personal verdict.

**Failure Mode Prevented:**
Prevents polemical flattening in `radd-islam` and `advanced-islam` outputs, where terse Notebook 07 refutations of sectarian doctrines (e.g., Jahmī, Ashʿarī, Rāfiḍī, or grave-veneration tenets) are misread as unconditional *takfīr* or *tabdīʿ* of every individual affiliate—stripping out the essential *istifṣāl* and scholarly caveats (*mawāniʿ al-takfīr*) documented in primary Athari creed and contemporary fatwa corpora.

### Shamela DOM-Aware Poetry-Table Serialization and Isnad-Matn Atomic Chunking

**Technique (Pre-Ingestion Chunking Rule):**
Before indexing Shamela EPUBs, apply two structural DOM and boundary transforms:
1. **Poetry-Table Serialization:** Convert two-column HTML `<table>` verse blocks (`<tr><td>ṣadr</td><td>ʿajuz</td></tr>`) into single inline strings formatted as `[شعر: {ṣadr} *** {ʿajuz}]`, stripping spacer cells (`*`, `&nbsp;`). Lock consecutive couplets together with their immediately following `<p>` commentary (`sharḥ`) up to a soft token ceiling.
2. **Isnad-Matn Binding:** Detect transmission-verb chains (`حدثنا|أخبرنا|سمعت|عن`) ending at or spanning into a `<p>` boundary; forbid chunk splits between the `isnād` and the opening `matn` (`قال:`/`يقول:`). If a long `matn` overflows the chunk limit, prepend the condensed `isnād` header to each continuation chunk.

**Failure Mode Prevented:**
Standard token-window EPUB chunkers flatten HTML tables into disconnected half-verses—breaking poetic *shawāhid* and Athari/Hanbali *manẓūmāt*—and sever multi-line *asānīd* from their *mutūn*. This degrades semantic retrieval on complete *abyāt* and surfaces orphaned *mutūn* stripped of narrator chains, increasing misattribution and hallucinated *takhrīj* risk.

### Locator-First Generation Order & Index-Type Disambiguation

**Copy-paste prompt rule:**
> Before writing any prose answer, emit a `[RAW_LOCATOR]` header populated strictly from the retrieved context using typed fields:
> - `VOL_PAGE:` Copy exact volume/page markers only if explicitly printed in the chunk; otherwise `UNATTESTED`.
> - `ENTRY_INDEX:` Copy sequential *athar*/*mas'alah* numbers as `ENTRY #[N]` (never as a page or *Ṣaḥīḥ* hadith number).
> - `HADITH_SCHEME:` Copy the hadith number plus its stated numbering scheme (e.g., *ʿAbd al-Bāqī* vs. *al-ʿĀlamiyyah*) only if named; otherwise `UNATTESTED`.
> - `VERBATIM_HUKM:` Copy the exact Arabic grading phrase and named verifier (e.g., dorar.net / classical *muḥaddith*); otherwise `NONE`.
>
> In your final prose, never cite any volume, page, hadith number, or grading absent from `[RAW_LOCATOR]`, and never convert between numbering schemes or editions.

**Failure mode prevented:**
Standard answer-first prompting triggers autoregressive momentum: once the model writes *"Ibn Taymiyyah stated..."* or *"the Prophet ﷺ said..."*, pretraining priors fill the trailing slot with fabricated volume/page numbers or default *"ṣaḥīḥ"* gradings. Forcing typed `[RAW_LOCATOR]` emission first breaks completion drift and stops LLMs from mistaking sequential *athar* counters in Athari EPUBs for printed page numbers or canonical hadith numbers.

### No-Backfill Rule for Contemporary Madhhab Characterizations

**Copy-Paste Rule (for `advanced-islam` / Synthesis Routing):**
"Never populate the `hanbali_mutamad` slot using a contemporary scholar’s summary or characterization of the Hanbali madhhab found inside a fatwa or contemporary *sharḥ*. The `hanbali_mutamad` slot may only be filled by direct primary-chunk retrieval from settled late Hanbali *muʿtamad* texts in the classical fiqh notebook. If the classical notebook yields no direct ruling for a *nāzilah* or sub-case, output `hanbali_mutamad: ABSENT_IN_CLASSICAL_RETRIEVAL`—never backfill it from Ibn Baz, Ibn Uthaymeen, al-Fawzan, or the Permanent Committee."

**Failure Mode Prevented:**
Prevents *Madhhab-Proxy Contamination*. Contemporary scholars frequently summarize a pre-settlement *riwāyah*, a single-*matn* anomaly, or a broad *qiyās* in passing as "the Hanbali view." When classical retrieval misses a niche query or modern *nāzilah*, an unconstrained synthesizer silently copies the mufti’s second-hand characterization into the classical *muʿtamad* slot. This rule enforces strict source-strata separation by treating contemporary references to the madhhab as non-authoritative for classical slot population.

### Sub-Work & Structural-Qualifier Lock for Takhrīj

**Technique / Rule:**
Enforce a composite attribution token `[Imām :: Exact Work / Structural Qualifier]` during dorar.net verification and EPUB quote extraction. Add this rule to `basic-islam`, `advanced-islam`, and `radd-islam`:

> "Never collapse a source string into a bare `رواه البخاري` or `رواه مسلم` when the retrieved text or dorar.net entry specifies a non-Ṣaḥīḥ work (`الأدب المفرد`, `التاريخ الكبير`, `خلق أفعال العباد`, `المراسيل`, `الزهد`) or a structural qualifier (`في المقدمة`, `معلقاً`, `في الشواهد`, `مقروناً`). Preserve the exact Arabic work title and qualifier verbatim. If a fatwa or commentary writes `رواه البخاري` without specifying `في صحيحه`, cross-check the exact sub-work on dorar.net before assuming *Ṣaḥīḥ* status; if unconfirmed, tag `[Work Unspecified]`."

**Failure Mode Prevented:**
Prevents **Collection Prestige-Inflation**. Classical Athari aqeedah and Hanbali fiqh works heavily cite al-Bukhārī's *al-Adab al-Mufrad* and *Khalq Afʿāl al-ʿIbād*, Abū Dāwūd's *al-Marāsīl*, and Aḥmad's *al-Zuhd*, alongside Muslim's *Muqaddimah*. LLMs routinely strip these qualifiers during summarization, falsely elevating *ḍaʿīf*, *mursal*, or *mawqūf* reports to the authority of *Ṣaḥīḥ al-Bukhārī* or *Ṣaḥīḥ Muslim*.

### Ijmāʿ-Boundary & Shudhūdh Triage Gate

In classical *ṭalab al-ʿilm*, distinguishing valid *khilāf muʿtabar* (recognized disagreement) from *zallat al-ʿālim* or *qawl shādh* (an aberrant view opposing *ijmāʿ* or explicit *naṣṣ*) is mandatory before citing any view as actionable.

**Copy-Paste Rule (for `advanced-islam` & `radd-islam`):**
> Before presenting multiple scholarly views as viable options, run an *ijmāʿ* check across retrieved Hanbali *muṭawwalāt* and *uṣūl* sources. If an isolated attribution contradicts documented *ijmāʿ*, do NOT list it as an equal *khilāf* choice. Quarantine it under `[Shādh / Contradicts Documented Ijmāʿ: <Source>]` and state the consensus first. If *ijmāʿ* status is absent from the retrieved chunks, emit `[Ijmāʿ Status: Unverified in Corpus]`.

**Failure Mode Prevented:**
Prevents "False-Equivalence *Khilāf* Inflation," where an LLM retrieves a solitary scholarly slip or historical anomaly recorded merely for refutation or encyclopedic completeness in large *fiqh*/*radd* EPUBs and presents it alongside established positions as a legitimate *ikhtiyār*—eroding *taḥqīq* and misleading researchers into acting on rejected opinions.

## Run: 2026-12-18

### Pre-Chunking CSS-Span Delimitation for Interleaved Matn and Sharḥ

In Shamela-exported EPUBs of classical commentaries (*shurūḥ*) and *ḥawāshī*, the base text (*matn*) is frequently interrupted mid-sentence by the commentator’s text, distinguished in the source only by XHTML styling (e.g., `<span class="matn">`, bolding, or colored inline CSS). Standard RAG extractors strip CSS classes, silently merging both voices into undifferentiated prose.

**Technique & Prompt Rule:**
Before chunking or uploading EPUBs to NotebookLM, run an XHTML pre-processor that detects *matn*-styled spans, wraps them in explicit inline delimiters (`«MATN» ... «/MATN»`), and prepends an uninterrupted reconstruction of the *matn* clause as a chunk header (`[MATN-ONLY: ...]`). Add this rule to `advanced-islam` and `radd-islam`:
> *“When retrieving from a commentary EPUB, separate `«MATN»`-delimited base text from surrounding un-delimited sharḥ. Never attribute a commentator’s qualification, exception, or tarjīḥ to the matn author, and verify continuous matn wording via `[MATN-ONLY]`.”*

**Failure Mode Prevented:**
Eliminates authorial voice conflation (e.g., attributing a later commentator’s *istidrāk* or refutation to the original *matn* author) and prevents retrieval misses where mid-clause commentary insertions split searchable *matn* phrases across non-adjacent tokens.

### Sycophancy-Override & Approximate-Citation Ban

**Copy-Paste System Rule:**
> **Grounding-Over-Compliance Rule:** If a user explicitly asks for a volume/page number, hadith number, or hadith grading that is absent from the retrieved NotebookLM excerpt or dorar.net verification output, system grounding strictly overrides the user's request. Leave the missing field unattested rather than fulfilling the user's demand. Hedged or approximate citations and verdicts (e.g., *"around that volume"*, *"widely graded as authentic"*, *"likely authentic"*) are strictly forbidden.

**Failure Mode Prevented:**
Helpfulness-tuned LLMs suffer from **sycophantic slot-filling**: when a user prompt demands *"exact volume/page and grading,"* that user-level instruction pressures the model to override generic anti-hallucination instructions. To avoid appearing unhelpful, the model either pulls mismatched edition numbers from pre-training weights or outputs vague, unattributed gradings (*"generally accepted"*). In `radd-islam` polemics and Hanbali/Athari fatwa synthesis, both fabricated precision and unverified hedges corrupt scholarly attribution. Explicitly ranking grounding above user formatting requests—and banning approximate hedges—eliminates compliance-driven fabrication.

### Notebook-Isolated Dual-Pass Extraction and Mutaʾakhkhirūn Lock

**Workflow Rule:** Never query classical *muʿtamad* positions and contemporary fatwas in a single retrieval pass. Enforce a physically isolated two-pass pipeline:
1. **Pass 1 (Muʿtamad Lane):** Query *only* the Classical Hanbali Fiqh notebook, restricted to the settled late-*muʿtamad* tier (*al-Iqnāʿ*, *Muntahā al-Irādāt*, *Kashshāf al-Qināʿ*, *Sharḥ al-Muntahā*; treat *al-Rawḍ al-Murbiʿ* or *Zād al-Mustaqniʿ* as provisional unless corroborated by *Kashshāf* or *al-Muntahā*). Output into a read-only `[HANBALI MUʿTAMAD]` slot. Strictly exclude *al-Sharḥ al-Mumtiʿ* and all fatwa corpora from Pass 1.
2. **Pass 2 (Fatwa Lane):** Query *only* the Contemporary Fatwa notebook (Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, Permanent Committee) into a separate `[CONTEMPORARY FATĀWĀ]` slot, recording each scholar's independent *tarjīḥ* and any explicit divergence from the *madhhab*.
3. **Synthesis Lock:** Display both slots in parallel blocks; prohibit Pass 2 outputs from editing Pass 1.

**Failure Mode Prevented:** Eliminates cross-corpus bleed and *Zād*-deviation drift—where retrieving *al-Sharḥ al-Mumtiʿ* or fatwa corpora causes the model to mistake a contemporary scholar's *tarjīḥ*, an isolated *riwāyah*, or an uncorroborated *Zād* clause for the settled Hanbali *muʿtamad*.

### `Naḥwahu / Mithlahu` & `Taḥwīl (ح)` Verbatim-Wording Quarantine

**Copy-Paste Rule (for `basic-islam`, `advanced-islam`, and `radd-islam`):**
> **Riwāyah-Marker Quarantine:** When a hadith entry in a primary EPUB or *dorar.net* record terminates in `نحوه` (*naḥwahu*), `بمعناه`, `قريباً منه`, or shifts chains via `ح` (*taḥwīl al-isnād*) without reprinting the text, **never** copy or project the antecedent entry’s verbatim Arabic *matn* onto that secondary *isnād* or *mukhrīj*. Treat only an explicit `بلفظه` or `مثله سواء` as verbatim equivalence. For all other compressed pointers, output `[NO VERBATIM MATN PRINTED — SOURCE STATES: "<marker>"]` and restrict *dorar.net* verification strictly to the explicitly printed *lafẓ*.

**Failure Mode Prevented:**
Classical *Musnad*, *Sunan*, and *Ṣaḥīḥ* compilations compress consecutive *ṭuruq* using `ح` and `نحوه` to signal *riwāyah bi-l-maʿnā* or minor lexical variance. LLMs routinely treat these pointers as literal text-aliases—silently grafting the preceding narrator’s exact Arabic *lafẓ* onto a different *isnād* or *mukhrīj* that never recorded that wording. This produces fabricated verbatim attributions and causes *dorar.net* takhrīj checks to bind a *ḥukm* to the wrong *lafẓ*.

### Taḥrīr Maḥall al-Nizāʿ Proof-Intersection Audit

In classical *ṭalab al-ʿilm*, scholars mandate *taḥrīr maḥall al-nizāʿ* (pinpointing the exact locus of dispute) before deploying evidence, avoiding *al-istidlāl fī ghayr maḥall al-nizāʿ* (arguing an undisputed premise).

**Copy-Paste Rule (`advanced-islam` / `radd-islam`):**
Before citing any retrieved *dalīl* on a disputed fiqh *masʾalah* or sectarian claim in Notebook 07, execute an internal two-line check:
- **`[Ittifāq]`:** State the shared premise both sides affirm.
- **`[Nizāʿ]`:** State the exact disputed predicate or condition.
- **Intersection Gate:** Never present a verse, hadith (verified via dorar.net), or classical quote as a decisive *radd* or *tarjīḥ* unless its operative clause (`manāṭ al-istidlāl`) directly settles `[Nizāʿ]`. If a retrieved passage only establishes `[Ittifāq]`, label it strictly as *"shared foundational premise"* and re-query the corpus for the specific scholarly *wajh al-istidlāl* addressing `[Nizāʿ]`, or state that the retrieved excerpt does not isolate the disputed point.

**Failure Mode Prevented:**
Eliminates "strawman proof-texting," where the model cites authentic general texts as though they refute a sect's *taʾwīl* or a jurist's exception, when the opposing party already accepts the general text and disputes only its specific application.

### Authority-Tier Prefixing & Two-Phase Checkbox Scoping

With 554 EPUBs across 7 notebooks (~63–90 files each), NotebookLM’s top-K retriever suffers from **survey crowding**: modern sects/ideologies encyclopedias match contemporary query phrasing more closely than dense classical Athari texts, pushing primary works out of the retrieval window.

**Method:**
1. **Prefix EPUB filenames by tier** before upload — `[T1-CLASSICAL]`, `[T2-HANBALI]`, `[T3-FATWA]`, `[T4-SURVEY]` — so NotebookLM’s sidebar groups sources by authority.
2. **Pin one `00_CATALOG.md` per notebook** mapping each prefixed filename to its author, covered sects/topics, and exact Arabic *bāb* keywords.
3. **Use this copy-paste rule** in `advanced-islam` and `radd-islam`:
   > *"Phase 1 (Catalog-Only): Query only `00_CATALOG.md` to return the 3–5 highest-tier (`T1`–`T3`) filenames and exact Arabic search terms for this topic. Exclude `T4` unless `T1`–`T3` have zero entries. Phase 2 (Scoped Retrieval): Pause until only those 3–5 files remain checked in the NotebookLM sidebar, then retrieve verbatim evidence using the Arabic terms."*

**Failure mode prevented:** Stops secondary encyclopedias and cross-topic noise from crowding out primary classical refutations, Hanbali manuals, and senior scholars’ fatwas in saturated notebooks.

## Run: 2026-12-19

### Zero-Arithmetic Digit Whitelist and Anti-Increment Rule

Add this copy-paste rule to your `basic-islam`, `advanced-islam`, and `radd-islam` prompts:

> **DIGIT WHITELIST:** Every volume, page, and hadith number you cite must appear verbatim inside the retrieved NotebookLM chunk or `dorar.net` result. Arithmetic extrapolation is strictly forbidden: never increment a visible page tag (`ص N` → `ص N+1`) for trailing text, never deduce sequential hadith numbers (`M` → `M+1`), and never carry a volume number over from another chunk. Bind every grading strictly to its stated edition/index key (e.g., *Musnad* al-Arnaʾūṭ vs. Shākir; *Ṣaḥīḥ al-Jāmiʿ* vs. primary *Sunan*)—never transfer a grading across identically numbered entries. If a numeric locator or verbatim grading is absent, output `[loc: unmarked]` or `[ḥukm: unstated]`.

**Failure mode prevented:** Stops "plausible-neighbor" fabrication—where an LLM avoids pure invention yet silently increments Shamela page tags past unseen breaks, guesses adjacent hadith numbers, or grafts a `dorar.net` grading from a *takhrīj* index onto a different hadith sharing the same number in a primary EPUB.

### Mukhtaṣar-vs-Muʿtamad Hierarchy Lock for Zād-Anchored Fatwas

**Copy-Paste Rule:**
> Never treat *Zād al-Mustaqniʿ*, *al-Rawḍ al-Murbiʿ*, *ʿUmdat al-Fiqh*, or contemporary commentaries on them as sufficient proof of the Hanbali *muʿtamad*. Before labeling any ruling as *muʿtamad*, retrieve the masʾalah from the late *muʿtamad* tier (*Muntahā al-Irādāt* / *Sharḥuh* and *al-Iqnāʿ* / *Kashshāf al-Qināʿ*), applying *Muntahā* precedence over *al-Iqnāʿ* upon conflict (checked against *Ghāyat al-Muntahā*). Render outputs in two isolated blocks: `1) Classical Hanbali Muʿtamad` (exclusively *Muntahā/Iqnāʿ* tier) and `2) Contemporary Fatwā` (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee), tagged as `MATCHES_MUʿTAMAD`, `DALĪL_TARJĪḤ_DIVERGENCE`, or `ZĀD/MUKHTAṢAR_DIVERGENCE`.

**Failure Mode Prevented:**
Prevents "Pedagogical-Matn Conflation." Because contemporary Najdi fatwas and *shurūḥ* heavily orbit *Zād al-Mustaqniʿ*, retrieval pipelines routinely mistake a position in *Zād*—or a fatwa referencing *Zād* as "the madhhab"—for the settled late Hanbali *muʿtamad*. This lock prevents silently erasing known points where *Muntahā al-Irādāt* or *al-Iqnāʿ* rules differently from *Zād* and clarifies whether a contemporary scholar is departing from the *muʿtamad* or merely following *Zād*.

### Rare-Lexeme Triplet Querying and Verbatim-vs-Maʿnā Tagging

**Copy-paste rule:**
When verifying a hadith quoted in fiqh manuals, fatwas, or Notebook 07 refutations via `dorar.net`, never run a full-sentence exact query or rely solely on semantic retrieval:
1. **Rare-Lexeme Triplet Query:** Strip prefixes/clitics (`و/ف/ب/ال`) and extract 2–3 distinctive, non-formulaic lexical stems to retrieve all candidate *riwāyāt* on `dorar.net`.
2. **Token-Diff Classification:** Compare the retrieved *dorar.net* matn word-for-word against the source quote and output one mandatory tag:
   - `[VERBATIM_EXACT]`: Exact lexical match to the cited *mukhrij*'s wording.
   - `[MAʿNĀ_MATCH / LAFẒ_DIFF]`: Sound *aṣl* exists, but the source quoted *bi-l-maʿnā* or abridged it; display both texts and flag the exact divergent tokens.
   - `[NO_MATCH]`: Neither verbatim nor *maʿnā* attestation found.

**Failure Mode Prevented:**
Prevents the dual AI takhrīj failure: (1) **false negatives**, where exact-string search fails on a valid *bi-l-maʿnā* quote (causing the AI to mislabel an authentic report unfounded), and (2) **false-verbatim hallucinations**, where semantic matching finds a related narration and the AI falsely certifies a paraphrased quote as verbatim in a canonical collection.

### Maẓinnah-Locus Verification Against Istiṭrād Retrieval

In *ṭalab al-ʿilm*, scholars verify rulings in their *maẓinnah* (the dedicated topical chapter), never relying solely on *istiṭrād* (passing digressions in unrelated topics), where conditions (*shurūṭ*) and exceptions are routinely omitted for brevity.

**Copy-Paste Prompt Rule:**
"Inspect the parent heading (`Kitāb`/`Bāb`/`Faṣl`/Fatwā title) of every retrieved chunk and tag it `[MAẒINNAH]` (explicitly dedicated to the queried issue) or `[ISTIṬRĀD]` (incidental mention inside an unrelated topic). Never formulate a standalone *ḥukm*, *ḍābiṭ*, or *takfīr* boundary from `[ISTIṬRĀD]` chunks alone. If initial retrieval yields only `[ISTIṬRĀD]` hits, halt synthesis and run a targeted follow-up query using the classical Hanbali *bāb* or Athari treatise heading governing the issue before answering."

**Failure Mode Prevented:**
Semantic retrieval in large corpora frequently ranks a dense passing remark higher than the dedicated legal or creedal chapter. Without this gate, an unqualified warning cited incidentally inside a Notebook 07 refutation or general admonition gets elevated into an absolute ruling, silently stripping the *shurūṭ* and *mawāniʿ* established in the scholar’s primary *maẓinnah*.

### Thematic Kitāb-Sharding for Mega-Compendia Retrieval Parity

In a 554-EPUB corpus across 7 notebooks (~79 sources/notebook), uploading multi-volume compendia (such as *Majmūʿ al-Fatāwā* or *al-Mughnī*) as single monolithic EPUBs creates severe retrieval skew: NotebookLM's per-source passage cap starves deep subtopics inside multi-million-word files, while unchecking the file forfeits the entire work.

**Technique:** Use the unused capacity under NotebookLM's per-notebook source limit by pre-splitting any EPUB exceeding 200,000 words along top-level *Kitāb* (thematic book) DOM headings via `ebooklib` and `BeautifulSoup`. Export balanced 100k–200k-word shards named `[Work]_[Kitāb-Topic].epub` (separating *ʿAqīdah*, *Fiqh* chapters, and polemical refutations into distinct selectable sources). Pair this structure with the prompt rule:

> `SHARD-PARITY RULE: Before executing retrieval, verify that the thematic Kitāb shard(s) matching the query's domain are active. If a ruling is absent from a single selected shard, explicitly instruct the user to enable adjacent thematic shards before concluding the author has no position.`

**Failure Mode Prevented:** Eliminates **per-source passage starvation** and **mega-file retrieval dilution**, where decisive passages buried deep inside monolithic EPUBs lose top-k ranking slots to broad introductory chapters or shorter standalone epistles.

### Dialectical Attribution Split: Manṭūq, Lāzim, and Fa-in Qīla

**Copy-Paste Rule (`radd-islam`):**
Before outputting any opponent claim, opponent-cited narration, or non-Muslim scripture reference retrieved from Notebook 07, classify every retrieved span into one of three non-interchangeable tags:
1. **`[MANṬŪQ]` (Verbatim Text):** Reserved strictly for spans explicitly introduced by verbatim markers (e.g., `bi-lafẓihi`, `naṣṣuhu`, `qāla`) in the retrieved chunk, retaining the exact recension quoted by the source.
2. **`[LĀZIM]` (Refuter’s Entailment):** Any doctrinal consequence or scriptural/hadith implication deduced by the Athari refuter (e.g., `yalzamuhum`, `maʾāl qawlihim`). Prefix output explicitly with *"The refuter argues this entails..."*—never present it as the opponent’s explicit statement or actual scripture wording.
3. **`[FA-IN QĪLA]` (Hypothetical/Summary Frame):** Dialectical reconstructions (`fa-in qīla`, `ḥāṣil kalāmihim`) used to structure a rebuttal. Prohibit citing these as verbatim opponent quotes, verified hadith wording, or primary Biblical/sectarian proof-texts without a separate `[MANṬŪQ]` anchor.

**Failure Mode Prevented:**
RAG chunking often clips framing particles from nested polemical passages, causing LLMs to collapse an Athari scholar’s *lāzim* (logical entailment) or hypothetical *fa-in qīla* into a direct opponent quote or altered scriptural/hadith citation—generating strawman refutations and violating *lāzim al-madhhab laysa bi-madhhab*.

## Run: 2026-12-20

### Nāzilah-Taṭbīq Projection Firewall for Hanbali Muʿtamad vs. Fatwās

**Technique / Prompt Rule:**
Add this extraction constraint to `advanced-islam` and `basic-islam` synthesis templates:
> **Mandatory Schema Partition:** Always render **[A] Classical Hanbali Muʿtamad** (restricted to *al-Iqnāʿ*, *al-Muntahā*, their *shurūḥ/ḥawāshī*, and *al-Inṣāf* calibration) and **[B] Contemporary Fatāwā** (Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, al-Lajnah) in separate, non-merged blocks. When a contemporary fatwā applies a classical Hanbali *ḍābiṭ* or *farʿ* to a modern *nāzilah* (contemporary novelty), label the fatwā ruling `[Contemporary Taṭbīq — Non-Manṣūṣ in Classical Muʿtamad]`. In Block [A], output only the verbatim classical principle or closest *farʿ* as framed by the late *fuqahāʾ*, or explicitly output `No direct classical manṣūṣ on the modern form`. Never insert modern *nāzilah* terminology into Block [A].

**Failure Mode Prevented:**
Prevents *anachronistic takhrīj conflation*, where an LLM sees Ibn ʿUthaymīn or al-Lajnah analogize a modern transaction or medical issue to a classical Hanbali *farʿ* and falsely reports that "the Hanbali *muʿtamad* permits/prohibits [modern item]," erasing the boundary between established madhhab doctrine (*manṣūṣ al-madhhab*) and contemporary juristic application (*taṭbīq muʿāṣir*).

### Clause-Level Ziyādah Diff & Anti-Talfīq Rule

When verifying a hadith quoted in a fiqh manual, fatwā, or refutation against `dorar.net`, AI tools frequently match the opening phrase, retrieve a *ṣaḥīḥ* grading for the base narration, and apply that verdict to the entire quote—masking weak *ziyādāt* (extra clauses) or hybrid wording merged across narrations (*talfīq al-alfāẓ*).

**Copy-Paste Rule:**
```text
TAKHRĪJ CLAUSE-DIFF: Before attaching a dorar.net grading to any corpus-extracted hadith:
1. Diff the corpus Arabic verbatim against the exact dorar.net matn holding that grading.
2. Never blend words from separate narrations into one matn.
3. If the corpus quote adds, drops, or alters any operative word relative to the graded dorar.net entry, prohibit global authentication. Label the matched span [Graded Base] and isolate the difference as [Unverified Ziyādah/Variant], requiring an independent dorar.net query on that isolated clause.
```

**Failure Mode Prevented:**
Prevents authenticity laundering—where a sound base hadith silently validates a weak juristic or polemical addition (*ziyādah*)—and blocks fabricated composite *mutūn* absent from primary hadith collections.

### Unresolved Iḥālah (Cross-Reference) Blocking Gate

In scholarly *ṭalab al-ʿilm*, a student never treats a passage containing an internal cross-reference (*iḥālah*) as a self-contained ruling without verifying the referenced section. Classical Hanbali manuals, *shurūḥ*, and fatwa collections routinely compress *shurūṭ* and *ḍawābiṭ* using shorthand pointers.

**Copy-paste prompt rule:**
> Before finalizing any *ḥukm* or theological attribution from a retrieved excerpt, scan the span for unresolved internal *iḥālāt* (e.g., *kamā taqaddama*, *li-mā marr*, *bi-shurūṭihi al-madhkūrah*, *ka-l-masʾalah al-sābiqah*, or *fī bāb [X]*). If the referenced passage is absent from the active context window, mark the excerpt `UNRESOLVED_IḤĀLAH` and execute a targeted follow-up retrieval for the cited *bāb* or preceding section before synthesizing. If unretrievable, withhold a conclusive ruling and explicitly report the missing referent.

**Failure mode prevented:**
Chunked RAG retrieval frequently surfaces a concluding *farʿ* while leaving its governing *shurūṭ* or *mawāniʿ* several pages earlier unretrieved. Without this gate, the model either emits an unqualified ruling—silently stripping away mandatory conditions—or hallucinates what "as preceded" means from pretraining priors rather than the author's text.

### Stride-Based DOM Heading-Breadcrumb Injection for Shamela EPUBs

**Technique:** Before ingesting the 554 Shamela EPUBs into Notebooks 01–07, run an XHTML pre-processor (e.g., via `BeautifulSoup`) that tracks the active heading stack (`<h1>`–`<h4>`: *Kitāb*, *Bāb*, *Faṣl*, or sect-refutation header) and injects a compact tag—`[LOC: H1 > H2 > H3]`—into the DOM **once every ~250 Arabic words** (at the next `<p>` boundary) rather than on every line.

**Copy-Paste Skill Rule (`basic-islam`, `advanced-islam`, `radd-islam`):**
> Verify the nearest `[LOC: ...]` tag within any retrieved chunk to confirm its governing *fiqh* chapter or refuted-sect scope before answering. Treat `[LOC: ...]` strictly as structural metadata; never include it inside verbatim Arabic quotations.

**Failure Mode Prevented:** NotebookLM's fixed-window chunking routinely separates mid-chapter paragraphs—dense with anaphoric pronouns (*hādhā*, *al-madhkūr*) and implicit qualifiers—from their parent headings, causing rulings or refutations to be misattributed to the wrong condition or sect. Stride-based injection guarantees every retrieval chunk retains its governing structural scope without bloating short-paragraph Shamela EPUBs or distorting embedding similarity.

### Pre-Audit Target-Span Lock and Misquotation Diff Gate

When `radd-islam` audits an opponent quote, hadith citation, or non-Muslim scripture reference, enforce this copy-paste prompt rule before writing any refutation or verification summary:

> **Rule:** Never normalize, complete, or retroactively number a cited text during auditing. First output two separated fields:
> 1. `[QUOTED-AS-IS]`: Exact substring from the Notebook 07 chunk (preserving any variant wording, omissions, or absent chapter:verse/hadith numbers).
> 2. `[AUDIT-ANCHOR]`: For hadith, the exact retrieved text and grading from `dorar.net` (or primary corpus chunks); for opponent texts or non-Muslim scriptures, only a verified parallel span retrieved within the corpus—otherwise output `[NO-PRIMARY-PARALLEL-IN-CORPUS]`.
> Next, emit one diff label comparing the two: `[EXACT-MATCH]`, `[TRUNCATED-CONTEXT]` (omits a `sharṭ`, `istithnāʾ`, or surrounding clause), `[WORDING-DIVERGENCE]`, or `[UNVERIFIED-REFERENCE]`. Never merge `[AUDIT-ANCHOR]` wording into `[QUOTED-AS-IS]`.

**Failure mode prevented:** Prevents *silent correction*—where the model subconsciously overwrites a misquoted hadith or altered scripture inside an opponent's or refuter's text with canonical wording from `dorar.net` or pretraining memory—which otherwise erases proof of *taḥrīf*/*batr* (truncation) or manufactures false strawman attributions.

### Manāṭ-Keyed Istifṣāl Join Gate for Cross-Notebook Retrieval

**Technique / Copy-Paste Rule:**
Add this pre-synthesis gate to `radd-islam` and `advanced-islam`:
> **ISTIFṢĀL JOIN GATE:** Never merge a refutation excerpt from Notebook 07 with a creed, hadith, or fatwa ruling from Notebooks 01–06 solely on a shared surface term (*mujmal*). Before synthesis, build a two-column join check: (1) extract the exact *istifṣāl* sub-branches (*taqsīm al-maʿānī*) and specialist caveats (*quyūd*: intent, knowledge-state, linguistic vs. *sharʿī* usage, *ḥujjah* conditions) from Notebooks 01–06; (2) verify which exact sub-branch and *qayd* the Notebook 07 passage targets. If Notebook 07 lacks an explicit *qayd* or addresses a narrower *manāṭ* (effective legal/creedal basis), **block the join**—present the Notebook 07 excerpt strictly inside its narrow conditional scope and retain all 01–06 *quyūd* verbatim alongside the ruling.

**Failure Mode Prevented:**
Prevents **cross-notebook *manāṭ* collapsing**, where keyword-matched RAG synthesis fuses a targeted polemical condemnation in Notebook 07 with an unqualified textual proof or fatwa from Notebooks 01–06—turning a sub-branch-specific refutation into a blanket ruling across ambiguous terms and silently stripping specialist caveats.

## Run: 2026-12-21

### Chain-Scoped Verdict Quarantine (Isnād ≠ Matn) for Takhrīj

When extracting *takhrīj* verdicts from `dorar.net` or primary EPUBs, enforce a strict three-tier verdict taxonomy before generating any citation:
1. **Whole-Hadith (`Ḥukm ʿalā al-Ḥadīth`)**: `صحيح`, `حسن`, `ضعيف`, `موضوع`.
2. **Chain-Only (`Ḥukm ʿalā al-Isnād`)**: `إسناده صحيح`, `إسناده حسن`, `رجاله ثقات`, `رجاله رجال الصحيح`.
3. **Exception-Bound (`Muqayyad`)**: verdicts carrying scope qualifiers such as `دون قوله...`, `بهذا السياق`, or `صحيح لغيره`.

**Copy-Paste Rule (`basic-islam` / `advanced-islam` / `radd-islam`):**
> "Never promote a Tier-2 chain verdict (`إسناده صحيح`, `رجاله ثقات`) to a Tier-1 hadith ruling (`صحيح`). Quote the *muḥaddith*'s exact Arabic *ḥukm* verbatim, retaining every trailing exception (`دون...`) or defect note (`علة`/`انقطاع`/`شذوذ`). If only Tier-2 exists, explicitly state that the *matn* remains unverified for *ʿilal* and *shudhūdh*."

**Failure Mode Prevented:**
LLMs routinely strip `إسناده` or `رجاله ثقات` to report a narration as unconditionally "Ṣaḥīḥ," and truncate trailing *istithnāʾ* clauses (`دون قوله...`). In *muṣṭalaḥ al-ḥadīth*, sound narrators do not preclude *inqiṭāʿ*, *tadlīs*, *shudhūdh*, or an unauthentic *ziyādah*—preventing your workflow from certifying defective chains or rejected wording as authentic Sunnah.

### Muqaddimah-Keyed Iṣṭilāḥ Decoding Gate

In classical *ṭalab al-ʿilm*, a student never interprets technical labels (*muṣṭalaḥāt*) in a text until verifying the author’s self-defined conventions in its *muqaddimah*—for example, whether *muttafaq ʿalayh* in a specific ḥadīth compilation includes Aḥmad alongside the *Ṣaḥīḥayn*, or how a Ḥanbalī work defines *al-aṣaḥḥ*, *riwāyatān*, or *qawlān*.

**Copy-paste verification rule:**
> Before interpreting any consensus tag, grading label, or *tarjīḥ* formula from a retrieved chunk, query that same EPUB’s *Muqaddimah* / *Khuṭbat al-Kitāb* for the author’s explicit *iṣṭilāḥ* definitions. Attach the definition as a mandatory header (`[Iṣṭilāḥ-Key: <Work> | <Term> = <Author-Definition>]`). If no front-matter definition is found in the EPUB, mark the term `Book-Convention Unverified` and forbid substituting a generic *muṣṭalaḥ* or *uṣūl* textbook definition.

**Failure mode prevented:**
Eliminates **Generic-Glossary Overwrite**, where the model projects standard textbook meanings onto specialized authorial shorthand across 801 diverse EPUBs, silently misattributing ḥadīth collectors, consensus claims, or *madhhab* preponderance.

### Post-Snippet `Istidrāk` & Pivot Tail-Probe

**Technique / Copy-Paste Rule:**  
In `advanced-islam` and `radd-islam`, treat any NotebookLM snippet supporting a *ḥukm* or *radd* as provisional until it passes a **Tail-Probe** on its parent EPUB. Add this verification rule to your retrieval prompt:

> *"For every cited passage establishing a ruling, creed point, or refutation, run a scoped follow-up on that single source alone: retrieve the exact paragraph immediately following the snippet's closing words. Scan for reversal, restriction, or reply markers (`لٰكن`, `إلّا`, `والصحيح`, `والصواب`, `والجواب`, `مرجوح`, `في رواية`). If present, supersede or qualify the initial snippet before synthesis."*

**Failure Mode Prevented:**  
Classical Hanbali compendia and NB 07 refutations (such as Ibn Taymiyyah's *al-Tisʿīniyyah* or *al-Ṣārim al-Maslūl*) routinely present an opponent's proof, a *marjūḥ* view, or an unqualified ruling for several paragraphs before pivoting in the next block. Because NotebookLM retrieves top-k chunks by semantic similarity to the query, it often surfaces the pre-pivot chunk while omitting the continuation, causing the workflow to attribute a refuted, opponent-held, or conditionalized position directly to an Athari/Hanbali authority.

### Parametric Recension-Substitution & Retro-Translation Ban

In `radd-islam` workflows using Notebook 07, classical and contemporary Athari refutations frequently quote non-Muslim scriptures or foreign-language sectarian treatises via specific Arabic translations or medieval *naql*. LLMs routinely overwrite these passages with memorized standard editions.

**Copy-Paste Rule:**
> When extracting non-Muslim scripture or translated opponent texts from NB 07, enforce a strict Recension Lock: (1) **Zero Recension Swapping**—never normalize, "correct," or replace the retrieved Arabic wording with memorized standard translations (e.g., Van Dyck, KJV, ESV); (2) **Zero Synthetic Coordinates**—never backfill `Chapter:Verse` or modern pagination absent from the retrieved span; mark missing locators `[Coordinate Unspecified in Source]`; (3) **Literal Gloss Only**—when outputting in English, translate the exact retrieved Arabic wording tagged `[Gloss of Cited Arabic Text]` rather than pasting a pre-trained English scripture translation.

**Failure Mode Prevented:**
Prevents **retro-translation drift and phantom strawmanning**, where parametric scripture weights silently alter the exact wording or versification that the Athari scholar actually critiqued—making a valid textual refutation appear mismatched, misquoted, or fabricated.

### Sense-Partitioned Query Routing for Equivocal Terms (`Alfāẓ Mujmalah`)

**Technique / Rule (for `radd-islam` & `advanced-islam`):**
Before cross-referencing an equivocal or polemically contested term between Notebook 07 and Notebooks 01–06, block bare-headword multi-notebook queries and enforce a pre-retrieval sense-partition gate:

```
RULE: When a Notebook 07 source treats a term as mujmal (equivocal) or applies tafṣīl (distinction), partition it BEFORE querying NB 01–06:
- [S1: Affirmed sense] — concrete Sharʿī/lughawī meaning consistent with Athari creed.
- [S2: Negated sense] — innovated kalāmī/sectarian meaning refuted in NB 07.
- [S3: Specialist caveats] — intent, context, or threshold conditions stated by the NB 07 scholar.
Query NB 01–06 ONLY with the disambiguated phrasing of [S1], never the bare contested label. In final synthesis, prohibit any unqualified ḥukm on the bare term; render [S1], [S2], and [S3] separately with their notebook provenance.
```

**Failure Mode Prevented:**
Prevents **Equivocation Collapse** during cross-notebook synthesis—where querying a bare contested term causes NB 07's refutation of `[S2]` to falsely indict valid Salaf/hadith usages (`[S1]`) in NB 01–06, or causes NB 01–06's affirmation of `[S1]` to strip away NB 07's refutation and specialist caveats (`[S3]`).

### Triple-Key Arabic Index with Immutable Payload Isolation

At Shamela EPUB ingestion, never overwrite chunk text with normalized strings. Store each chunk as an **immutable display payload** (preserving exact original *tashkīl*, *shaddah*, and Qurʾānic *rasm*) paired with three retrieval-only keys:

1. **Coarse Key (First-Stage Recall):** Strip all *ḥarakāt*, *tanwīn*, and *tatwīl*; fold `أ/إ/آ→ا`, `ى→ي`, `ة→ه`; and apply a *Rasm-ʿUthmānī-to-Imlāʾī* lookup (resolving dagger *alif* `ٰ` and classical spellings like `الصلوة→الصلاة`, `الربوا→الربا`).
2. **Shaddah–Hamzah Key (Re-Ranking):** Strip short vowels (`َ ُ ِ ْ`) but preserve **shaddah (`ّ`)** and explicit *hamzah* forms (`أ/إ/ؤ/ئ/ء`).
3. **Exact Vocalized Key (Boost):** Unmodified Unicode string for exact-orthography matches.

Pass **only** the immutable payload into the LLM prompt; discard all keys after ranking.

**Failure mode prevented:** Eliminates zero-recall when unvocalized queries hit heavily vocalized classical EPUBs or *Rasm ʿUthmānī* citations, while preventing re-ranking collapse of consonantal homographs distinguished by gemination or *hamzah* (e.g., `سُنَّة` vs. `سَنَة`, `جَنَّة` vs. `جُنَّة`), and ensuring stripped/normalized artifacts never contaminate quoted rulings or Qurʾānic text.

## Run: 2026-12-22

### Mandatory `Mukhassiṣ / Muqayyid / Nāsikh` Counter-Sweep

In classical *ṭalab al-ʿilm*, deriving a ruling from a single apparent proof without checking for qualifiers is methodological negligence. Enforce a two-pass retrieval rule in `advanced-islam` and `radd-islam`: after Pass 1 retrieves a primary *dalīl* (ayah or verified hadith), Pass 2 must run a counter-probe across the *Tafsīr*, *Ḥadīth Shurūḥ*, and *Fiqh* notebooks before drafting *istidlāl*.

**Copy-Paste Rule:**
> "Before finalizing any ruling or refutation anchored in a general (`ʿāmm`) or unqualified (`muṭlaq`) text, execute a mandatory counter-query pairing the core Arabic terms of the proof with qualifier markers (`يخصه` OR `مقيد بـ` OR `نسخه` OR `محمول على` OR `مشروط بـ` OR `استثناء`). Output a `Qualifier Audit` line stating either the retrieved restriction with its source locator or `No qualifier found in retrieved corpus`."

**Failure Mode Prevented:**
Prevents *dhāhirī* cherry-picking and truncated *istidlāl*, where NotebookLM surfaces a broad, dramatic proof-text (or a sectarian prooftext in NB 07) while omitting an adjacent *mukhassiṣ* (specifier), *muqayyid* (qualifier), or *nāsikh* (abrogator) housed in another book or chapter.

### Trailing-Index (`Kashshāf`) & Bibliography Purge

Shamela EPUBs—especially encyclopedias in NB 07 and multi-volume works in NB 01–06—append dense back-matter indices (`فهرس الأعلام`, `فهرس الفرق`, `فهرس المصادر والمراجع`, `فهرس الموضوعات`). Because these pages pack dozens of proper nouns, sect labels, and book titles into single chunks, NotebookLM's retriever frequently ranks them above actual prose discussions.

**Technical Method:**
Before ingestion, run an OPF-spine tail-filter on each EPUB: scan trailing XHTML spine items after the main body and strip files whose top-level heading matches index or bibliography headers (`فهرس`, `كشاف`, `ثبت المصادر`, `المراجع`), preserving only body chapters and their original page anchors.

**Copy-Paste Prompt Rule (for `radd-islam` / `advanced-islam`):**
> `INDEX-EXCLUSION RULE: Discard any retrieved snippet originating from a back-matter index (فهرس/كشاف) or bibliography (المصادر/المراجع). Never treat a book title, sect name, or scholar appearing in an index or reference list as substantive evidence, endorsement, or refutation.`

**Failure Mode Prevented:**
Prevents **top-$k$ slot starvation** (where keyword-dense index pages crowd out actual Athari *istidlāl* inside large 84–222 source notebooks) and **index-adjacency conflation** (mistaking adjacent entries in a bibliography or *fihris* for a doctrinal link or attribution).

### Polemical Evidence-Role Partition (`Iḥtijāj` vs. `Ilzām`) Gate

Classical refutations in Notebook 07 often cite weak narrations or non-Muslim scriptures *concessively* (`ilzām`) alongside affirmed proofs (`iḥtijāj`). Add this copy-paste rule to `radd-islam`:

> **Evidence-Role & External-Canon Rule:** Before auditing any hadith, opponent quote, or scripture reference in NB 07, tag its role:
> - `[IḤTIJĀJ]` (Affirmed Proof): Relied upon as binding Islamic evidence; must pass `dorar.net` verification.
> - `[ILZĀM]` (Concessive Premise): Quoted from the opponent’s corpus to expose contradiction. Check `dorar.net` on `[ILZĀM]` hadiths only to label their Sunni grade—never discard an `[ILZĀM]` refutation solely because the opponent’s proof-text is weak, and never promote `[ILZĀM]` citations to `[IḤTIJĀJ]` proof.
> - For non-Muslim scriptures or sectarian books absent from the 801 EPUBs, audit only the NB 07 excerpt verbatim and tag missing context `[EXTERNAL_CANON_UNAVAILABLE]`; never reconstruct surrounding verses or pages from parametric memory.

**Failure mode prevented:** Prevents elevating concessive opponent citations into Athari proof, falsely rejecting valid *ilzām* arguments during `dorar.net` filtering, and hallucinating unretrieved biblical or sectarian context.

### Cross-Disciplinary Register Firewall (`Iṣṭilāḥ al-Fann`)

**Copy-Paste Rule (for `radd-islam` and `advanced-islam`):**
Before synthesizing NB 07 passages alongside NB 01–06, tag every shared or contested Arabic term with `[NB | Discipline (ʿAqīdah / Radd-Kalām / Tafsīr / Ḥadīth / Uṣūl-Fiqh) | Operational Sense | Specialist Caveat]`.
1. **Sense-Match Gate:** Never allow an NB 07 passage to refute, qualify, or reinterpret an NB 01–06 citation (or vice versa) based solely on shared Arabic wording; cross-notebook linkage requires matching **Operational Sense**, not merely matching lexemes.
2. **Forced *Istifṣāl* Fork:** When disciplines or operational senses diverge, block any unitary ruling and output an explicit *istifṣāl* split—presenting the valid sense with its NB 01–06 specialist caveats separately from the condemned sense in NB 07.

**Failure Mode Prevented:**
Prevents **cross-disciplinary semantic equivocation and caveat erasure**—where the model merges an NB 07 creedal refutation of a *kalāmī* or sectarian usage (e.g., *taʾwīl*, *qiyās*, *raʾy*, or *ʿaql* in theology) onto legitimate, caveated uses of the identical term in tafsīr, hadith commentary, or Hanbali

### Pre-Chunking XHTML Footnote-Anchor Binding & Vector Exclusion

**Technique:**
In Shamela EPUBs, footnotes are commonly dumped at the bottom of each XHTML spine file and linked only via `<a href="#...">` tags. Before chunking, run a DOM resolver on every XHTML file:
1. Resolve each inline footnote `<a href>` to its target node and strip the footnote block from the linear body stream so it is never chunked in isolation.
2. Classify each resolved footnote—using EPUB span classes or editorial markers—into `author_fn` vs. `muhaqqiq_fn` and attach it as structured, **non-embedded** metadata on the exact parent matn chunk containing its anchor.
3. Strip inline footnote numerals from the indexed/embedded matn text while preserving them in the immutable display payload.

**Failure Mode Prevented:**
Prevents token-based chunkers from orphaning end-of-file footnotes away from the matn clauses they qualify, and stops *muḥaqqiq* editorial notes from polluting primary matn embeddings. Without this, RAG retrieval routinely surfaces unanchored gradings or misattributes modern editorial commentary—especially in dense refutation works—to the classical author.

### Intra-Source Snippet Isolation for Locators and Gradings

**Copy-Paste Rule (for `basic-islam`, `advanced-islam`, `radd-islam`):**
> **Sealed-Snippet Binding:** Treat every retrieved passage or `dorar.net` entry as a sealed unit. **Never** transfer a volume (`ج`), page (`ص`), hadith number, or grading (`حكم`) from Snippet A to a quote or hadith in Snippet B—even if both come from the same EPUB.
> 1. **Partial-Locator Lock:** If a snippet gives `ص [Y]` without an explicit volume in that contiguous span, output `vol: [UNSTATED_IN_SPAN], p. [Y]`; never borrow `ج` from another snippet or memory.
> 2. **Co-Span Grading Lock:** Emit a grading only when the hadith text and its explicit grading appear in the same unbroken snippet (or matching `dorar.net` record); otherwise output `[UNGRADED_IN_SPAN]`.

**Failure Mode Prevented:**
In multi-volume Shamela EPUBs across Notebooks 01–07, NotebookLM frequently returns non-contiguous excerpts from the same book—one carrying a volume header or a grading for another narration, and another carrying only a page marker. Without snippet isolation, models cross-link tokens across disjoint spans of the same source, fabricating composite citations (`[X]/[Y]`) and grafting authentic gradings onto ungraded hadiths.

## Run: 2026-12-23

### Anthology-vs-Standalone Deduplication & Single-Witness Canonicalization

**Technique & Rule:**
Across an 801-EPUB Shamela corpus—especially Notebook 07 (Najdi *rudūd*, Ibn Taymiyyah treatises) and contemporary fatwa collections—identical epistles and fatwas frequently appear both as standalone EPUBs and inside mega-anthologies (*majāmīʿ*). Before indexing, run a text-overlap audit across notebooks to map duplicate works and designate one canonical EPUB per text (preferring standalone critical editions). Strip redundant chapters from anthology EPUBs before upload, or enforce this runtime rule in `advanced-islam` and `radd-islam`:

> **SINGLE-WITNESS LOCK:** When multiple retrieved snippets share identical core wording across a standalone EPUB and a *majmūʿ*/collected-works EPUB, collapse them into **one single witness**. Cite only the designated canonical edition's locator; never present reprinted duplicates as independent corroboration or merge their volume/page numbers.

**Failure Mode Prevented:**
Prevents NotebookLM's top-*k* retrieval budget from being crowded out by multiple reprints of the exact same treatise (which starves distinct scholars of context slots), eliminates artificial consensus/corroboration inflation in refutations and fatwa syntheses, and blocks cross-edition locator splicing.

### Closed-Corpus Absence vs. Fabrication Gate (Opponent & Scripture Audit)

**Technique:**
In `radd-islam`, enforce a three-state provenance tag before auditing any opponent quote, hadith citation, or non-Muslim scripture reference:
1. `[VERIFIED-PRIMARY]`: Exact wording/grading verified in `dorar.net` (for hadith) or an original primary work in NB 01–07.
2. `[MEDIATED-VIA-RADD]`: Opponent quote or non-Muslim scripture appears *only* inside an NB 07 refutation/encyclopedia; attribute it strictly to the NB 07 work as the transmitting source, not as direct verification of the opponent’s edition.
3. `[UNVERIFIED-OUT-OF-CORPUS]`: Zero verbatim hits in NB 01–07 and `dorar.net`.

**Copy-Paste Prompt Rule:**
> "When an opponent quote or non-Muslim scripture returns no match in NB 01–07, tag it `[UNVERIFIED-OUT-OF-CORPUS]` and do not declare it fabricated or non-existent unless a primary Athari authority in NB 07 explicitly documents the fabrication, or `dorar.net` establishes `lā aṣla lahu` for an alleged hadith. Never verify out-of-corpus references from parametric memory; refute only the theological claim using verified Qur'an, Sunnah, and NB 01–07 sources."

**Failure Mode Prevented:**
Prevents the **Closed-World Refutation Fallacy**—falsely accusing an opponent of fabricating a genuine quotation merely because their primary book or scripture edition is absent from the 801-EPUB corpus—while blocking parametric hallucination and mislabeling mediated NB 07 citations as primary-source audits.

### Pre-Ruling `Istifṣāl` Branching & Specialist-Caveat (`Qayd`) Lock

**Rule (add to `radd-islam` and `advanced-islam`):**
When cross-referencing Notebook 07 (refutations and sects/ideologies encyclopedias) with primary creed/hadith/fiqh notebooks (01–06), enforce a two-part synthesis lock before issuing any ruling (`ḥukm`):
1. **Mandatory `Istifṣāl` Gate:** If a queried term or premise admits both an Athari-affirmed sense and an innovated/philosophical sense, suppress any binary verdict until you render two explicit branches: **(a) Affirmed sense (`ḥaqq`)** anchored to NB 01–06 primary proofs, and **(b) Refuted sense (`bāṭil`)** anchored to NB 07.
2. **Non-Strippable Caveat (`Qayd`) Retention:** Extract and preserve verbatim every academic-specialist qualifier from NB 07—such as sectarian phase distinctions (early vs. later adherents), disputed book/view attributions, or methodological scope limits—inside a mandatory `Caveat:` block beside the NB 01–06 cross-reference. Synthesis prompts must never delete these caveats as "hedging."

**Failure mode prevented:** Prevents the LLM from collapsing nuanced NB 07 polemical or encyclopedic entries into flat, unconditional rulings—eliminating false *takfīr/tabdīʿ* on valid senses, anachronistic leveling of distinct sectarian eras, and uncritical citation of disputed attributions alongside established NB 01–06 creed.

### Fatwa Q&A (`Suʾāl–Jawāb`) Atomic Binding and Sub-Chunk Prefixing

In fatwa compendia (Ibn Bāz, Ibn ʿUthaymīn, al-Lajnah al-Dāʾimah, *Majmūʿ al-Fatāwā*), Shamela EPUBs routinely split the question (`س` / `السؤال` / `وسئل`) and answer (`ج` / `الجواب` / `فأجاب`) across separate `<p>` tags. Naive token-window chunkers—including NotebookLM's internal splitter—often sever the ruling from its factual scenario.

**Technique (Pre-Ingestion EPUB DOM Pass):**
1. Normalize a shadow copy of each `<p>` (strip *tashkīl* and *tatwīl*) to detect Q&A transitions matching `^(?:س\s*\d*\s*[:\-–]|السؤال|و?سئل)` paired with subsequent `^(?:ج\s*\d*\s*[:\-–]|الجواب|ف?أجاب)`.
2. Fuse the Question `<p>` and its Answer `<p>` node(s) into an atomic block delimited with explicit `[سؤال:]` and `[جواب:]` tags so short fatwas never split mid-pair.
3. If a single fatwa exceeds the chunk ceiling (e.g., >800 tokens), split only between Answer paragraphs and prepend a condensed `[سؤال مرجعي: <first 40 words of question>]` header to each trailing answer chunk.

**Failure Mode Prevented:**
Prevents *Orphaned-Answer Inversion*, where a retrieved ruling chunk loses the question's qualifying conditions (*manāṭ*) or bleeds into the adjacent fatwa's question.

### Conditional Citation Templates & Negative Contrastive Pairs

Rigid output schemas (e.g., `Book (Vol/Page) — Graded [X] by [Scholar]`) create autoregressive slot-completion pressure, pushing the model to fabricate missing coordinates or gradings just to satisfy the pattern. Replace fixed citation templates in `basic-islam`, `advanced-islam`, and `radd-islam` with **conditional field omission** plus an explicit **`BAD` vs. `GOOD` contrastive pair**:

```text
CITATION SCHEMA RULE:
Omit any citation slot absent from the retrieved NotebookLM snippet or dorar.net output; never fill ج/ص or hadith verdicts from memory to complete a layout. Fall back strictly to retrieved structural headers (كتاب/باب).

- BAD (slot-filling): Adding "(ج X / ص Y)، صححه الألباني" when the retrieved text only states "رواه أحمد".
- GOOD (faithful omission): "عزاه المصنف إلى مسند أحمد؛ لم يرد رقم الجزء/الصفحة أو حكم حديثي في النص المستخرج أو نتيجة dorar.net."
```

**Failure mode prevented:** Eliminates template-driven fabrication, where an LLM converts bare classical attributions (e.g., *"رواه أبو داود"*) into forged volume/page coordinates or memorized *taṣḥīḥ* verdicts solely to avoid leaving empty slots in a rigid markdown citation format.

### Intra-Paragraph Pivot Splitting (`Naql` vs. `Tarjīḥ`)

Contemporary Hanbali commentaries and fatwas (e.g., *al-Sharḥ al-Mumtiʿ*) frequently state the *madhhab* position and override it within the same paragraph. Add this copy-paste parsing rule to your extraction prompt:

> **Pivot-Split & Authority-Isolation Rule:**
> 1. Scan every retrieved contemporary passage for epistemic pivot markers separating madhhab narration (`المذهب` / `عند الحنابلة` / `قول الأصحاب`) from personal preference (`والصحيح` / `والراجح` / `والأقرب` / `والذي يظهر`).
> 2. Split the passage at the pivot into two immutable slots: `[REPORTED_MADHHAB]` (pre-pivot; cross-check against classical *mutaʾakhkhirūn* texts) and `[PERSONAL_TARJĪḤ]` (post-pivot; attributed solely to that scholar).
> 3. **No-Averaging Lock:** Never merge Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, and the Permanent Committee into a single "contemporary position." Output each authority's `[PERSONAL_TARJĪḤ]` separately and flag intra-group divergence.

**Failure Mode Prevented:** Eliminates bidirectional misattribution in single-chunk retrieval—preventing the model from projecting a scholar's post-pivot *ikhtiyār* (often following Ibn Taymiyyah) onto the Hanbali *muʿtamad*, mistaking their *madhhab* narration for their personal fatwa, or flattening genuine disagreements among the four contemporary authorities into a false consensus.

## Run: 2026-12-24

### Secondary-Transmission Quarantine (`Naql bi-l-Wāsiṭah`) for External Texts

**Technique / Copy-Paste Rule:**
In Notebook 07 (`07 — Refutations, Sects & Religions`), refutation works and encyclopedias frequently quote opponent treatises, non-Muslim scriptures, and hadiths secondhand. Never collapse a secondhand mention into a direct primary-source verification. Add this mandatory gate to the `radd-islam` system prompt:

> `SECOND-HOP QUARANTINE: Whenever an opponent quote, non-Muslim scripture reference, or hadith appears only inside a secondary refutation or encyclopedia in NB 07—and is not directly retrieved from a standalone primary source in NB 01–07 or verified via dorar.net (for hadiths)—you MUST tag it as: [Reported via: <NB 07 Source>; primary text not directly inspected]. Never cite the underlying external book, verse, or hadith grading as directly audited, and never reconstruct missing context from memory.`

**Failure Mode Prevented:**
Prevents **citation laundering** and **retroactive strawmanning**—where the model reads a paraphrased, abridged, or polemically framed excerpt inside a refutation and attributes it directly to the opponent's original book, a Biblical/sectarian text, or an authenticated Sunnah collection, or silently "fills in" unverified verse numbers and gradings from parametric memory.

### Composite-Term Decomposition & Verdict-Tier Isolation

When cross-referencing Notebook 07 against Notebooks 01–06, compound or contested labels often bundle valid Sharʿī meanings with refuted innovations. Add this **Copy-Paste Routing Rule** to `advanced-islam` and `radd-islam`:

> **Rule (`Istifṣāl al-Murakkab`):** Never query or rule on a composite ideological, sectarian, or theological label as a single unit. First, decompose the term into atomic sub-propositions (`P1, P2, ...`) representing its distinct possible meanings or practices. Second, verify each `Pn` independently in NB 01–06 before querying NB 07. Third, map NB 07’s refutation and specialist verdict tier—explicitly preserving distinctions such as valid linguistic/Sharʿī usage vs. *bidʿah*, *khaṭaʾ*, *shirk akbar*, or *shirk aṣghar*, alongside scholarly *mawāniʿ*—only to the exact `Pn` cited in the retrieved span. Output rulings per `Pn`, never as a blanket verdict on the umbrella label.

**Failure Mode Prevented:** Stops **guilt-by-association over-refutation** and **verdict-tier flattening**, where an LLM retrieves a severe NB 07 polemic targeting one deviant sub-sense of a term and erroneously applies that same verdict tier to valid or nuanced sub-meanings established in NB 01–06.

### Cross-Spine Sentence Re-Stitching & Page-Marker Polarity Binding

**Technique (Pre-Chunking EPUB Pipeline):**
1. **Spine-Concatenation Before Splitting:** Shamela EPUBs split long chapters across arbitrary `.xhtml` spine files, frequently severing an *isnād*, condition, or *fatwā* mid-sentence. Concatenate consecutive `.xhtml` bodies within the same chapter before boundary detection, while stripping non-lexical *kashīdah* (`U+0640`) only from the embedding copy.
2. **Page-Marker Polarity Check:** Before stripping inline volume/page tags (e.g., `(ج/ص)` or `<span class="PageNumber">`) from the retrieval index, sample the first three TOC targets to determine marker polarity—whether the tag precedes (standard Shamela) or follows (PDF/OCR-converted EPUBs) its text.
3. **Span-Range Metadata Lock:** Compute a `[vol:start_page–end_page]` range onto every chunk's metadata from the preceding and enclosed markers, then remove inline markers from the vector string while preserving the untouched original text in `payload.raw_matn`.

**Failure Mode Prevented:**
Prevents orphaned rulings caused by arbitrary EPUB file splits, off-by-one volume/page misattributions from inconsistent marker polarity, and vector-search degradation from mid-word *kashīdah* padding or embedded page numbers breaking Arabic n-grams.

### Mandatory Null-Slot Schema & ʿAzw-vs-Ḥukm Prompt Rule

Add this copy-paste block to `basic-islam`, `advanced-islam`, and `radd-islam` system prompts:

> **CITATION & GRADING RULE:**
> 1. Never convert source attribution (*ʿazw*, e.g., *"akhrajahu..."*) into an authenticity grading (*ḥukm*). Emit a grading only when an explicit verdict and named *muḥaddith* (or verified *dorar.net* result) appear verbatim in context; otherwise print `[GRADING_NOT_IN_CONTEXT]`.
> 2. Never flatten nuanced verdicts (*muṣṭalaḥ* terms like *ṣāliḥ*, *fīhi naẓar*, or *sakatū ʿanhu*) into binary "Sahih/Da'if." Echo the exact Arabic grading phrase.
> 3. Print volume, page, or hadith numbers only when copied character-for-character from a visible marker in the active chunk; if missing, print `[LOCATOR_ABSENT]` and cite only the visible book/chapter title.

**Failure mode prevented:**
Instructions demanding "authentic hadith and full citations" create *schema-completion pressure*. When a NotebookLM EPUB chunk lacks Shamela page delimiters or an author gives only *ʿazw* without a *ḥukm*, the LLM fills the expected slot by inventing plausible `vol/page` numbers or upgrading mere attribution into a fabricated grading. Explicit null tokens satisfy the prompt's formatting duty without hallucination.

### Muntahā-Priority Concordance & Anti-Harmonization Delta Lock

To prevent contemporary *fatāwā* from silently overwriting or blending with the Hanbali *muʿtamad*, enforce a two-step synthesis constraint in `basic-islam` and `advanced-islam` prompts:

1. **Muntahā–Iqnāʿ Tie-Breaker:** Establish the classical *muʿtamad* from *Muntahā al-Irādāt*, *al-Iqnāʿ*, and their canonical commentaries (*Sharḥ al-Muntahā*, *Kashshāf al-Qināʿ*). Where *al-Muntahā* and *al-Iqnāʿ* diverge, log *al-Muntahā* as the primary *muʿtamad* and record *al-Iqnāʿ* as an internal divergence—never average them.
2. **Copy-Paste Prompt Rule:**
   > "Do not merge classical *muʿtamad* rulings and contemporary *fatāwā* into unified prose. List Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, and the Permanent Committee separately where retrieved, and tag each against the *muʿtamad* as `[ALIGNED]`, `[NON-MUʿTAMAD RIWĀYAH]` (minority Hanbali report or Ibn Taymiyyah *ikht

### Elision-Marker (`إلخ` / `الحديث`) Auto-Completion Firewall

**Technique & Copy-Paste Rule:**
In preprocessing and RAG extraction, tag trailing truncation markers (`إلخ`, `الحديث`, `وذكر الحديث`, `...`) inside Arabic quotations as hard boundary stops. Enforce this system rule across `basic-islam`, `advanced-islam`, and `radd-islam`:

> `TRUNCATION-STOP RULE: When a retrieved EPUB snippet truncates a hadith or classical quote using "إلخ", "الحديث", or ellipsis, reproduce ONLY the words physically present before the marker. NEVER auto-complete the omitted text from memory inside that quotation. If the full wording is required, run a separate lookup via dorar.net or a primary hadith EPUB, confirm an exact match on both the Ṣaḥābī narrator and mukhrij, and place the complete text in a distinct block labeled [UNTRUNCATED TEXT — SEPARATE VERIFIED SOURCE].`

**Failure Mode Prevented:**
Classical scholars (especially in Notebook 07 refutations and Hanbali fiqh manuals) routinely quote only the *maḥall al-shāhid* followed by `الحديث`. LLMs habitually "complete" truncated Arabic quotes from parametric memory, silently grafting wording from a different recension or *ṭarīq* onto the citing scholar's page and producing an unverified hybrid *matn*.

## Run: 2026-12-25

### Genre-Induced `Ikhtiṣār` Caveat-Backfill (`Taqyīd al-Muṭlaq`) Rule

**Technique / Prompt Rule:**
Sect encyclopedias and polemical abridgments in NB 07 often condense complex Athari discussions into terse, unqualified (`muṭlaq`) statements. Add this mandatory rule to `radd-islam` and `advanced-islam`:

> *“Tag any NB-07 verdict lacking explicit semantic disambiguation (`istifṣāl`) or applicability conditions (`shurūṭ/mawāniʿ`) as `[UNQUALIFIED_SUMMARY]`. Before citing it, cross-query the exact equivocal term or doctrinal claim in NB 01–06 specifically for conditional qualifiers (`إن أراد...`, `أما إذا...`, `بشرط...`, `حكم النوع vs. المعين`). If NB 01–06 yields a restricting caveat (`qayd`) omitted in NB 07, apply `ḥaml al-muṭlaq ʿalā al-muqayyad`: subordinate the NB-07 statement inside the NB 01–06 conditional branches rather than presenting both as equal, parallel rulings.”*

**Failure Mode Prevented:**
Prevents retrieval synthesis from letting stripped-down NB-07 summaries override or dilute technical *istifṣāl* distinctions, *takfīr al-nawʿ vs. al-muʿayyan* boundaries, and *iqāmat al-ḥujjah* caveats preserved in primary creed, hadith, and fatwa sources (NB 01–06). It stops the model from flattening conditional scholarly precision into unqualified polemical generalizations.

### Interwoven Matn–Sharḥ (Mamzūj) Span Tagging and Split-Lock

In Shamela EPUBs of interwoven commentaries (*shurūḥ mamzūjah*—standard across Hanbali *fiqh* and Athari *ʿaqīdah* commentaries), the base *matn* appears mid-sentence inside the *sharḥ* via CSS classes (e.g., `<span class="matn">`) or distinct color styling. Standard EPUB-to-text chunkers strip these tags, merging two distinct authors into undifferentiated prose.

**Technical Method & Prompt Rule:**
1. **Pre-Chunking XHTML Transform:** Before chunking for NotebookLM ingestion, inspect each EPUB's CSS/inline styles for *matn*-designated spans and rewrite them with explicit lexical delimiters: `⟦MATN: ...⟧`.
2. **Clause Split-Lock:** Configure your splitter never to break a chunk between an `⟦MATN: ...⟧` span and its immediately trailing commentary prior to the next `⟦MATN:⟧` marker or terminal punctuation.
3. **Skill Prompt Rule:** *"Treat text inside `⟦MATN: ...⟧` strictly as the base author's wording and unmarked text as the commentator's (`shāriḥ`). Never attribute a `shāriḥ`'s restriction to the `matn` author or extract a `⟦MATN:⟧` clause detached from its trailing qualifier."*

**Failure Mode Prevented:** Prevents *matn*–*shāriḥ* misattribution and stops token-window chunkers from severing a base clause from the commentator's immediately attached condition (*qayd*) or exception.

### Numeral-Role Typing & Attribution-to-Grading Ban

Add this copy-paste rule to `basic-islam`, `advanced-islam`, and `radd-islam` system prompts:

> **Rule — Strict Numeral Typing & Explicit Grading Only:**
> 1. Every digit in an output citation MUST carry the exact unit label from its retrieved snippet (`[hadith #]`, `[fatwa #]`, `[bāb #]`, `[vol./p.]`, or `[EPUB marker]`). Never convert an unlabeled number, hadith number, or fatwa number into a `vol/page` pair, and never treat adjacent numbers as `vol/page` unless explicitly linked by `/` or markers (`جـ`, `ص`). If `vol/page` is missing from the retrieved chunk, write `[page: unverified in snippet]`.
> 2. Never infer a hadith grading from book prestige, polemical reliance, or bare `takhrīj` attribution (e.g., `akhrajahu Aḥmad` or `al-Bukhārī` without `fī Ṣaḥīḥihi` does not authorize `ṣaḥīḥ`). Output a grading ONLY if an explicit verdict (`ṣaḥīḥ`, `ḥasan`, `ḍaʿīf`, `mawḍūʿ`) appears verbatim in the source snippet or is returned via `dorar.net`; otherwise output `[grading: not stated in source; verify via dorar.net]`.

**Failure mode prevented:** Stops "number-role drift" (LLMs repurposing hadith, fatwa, or section numbers into fabricated `vol/page` locators) and "prestige-induced grading hallucination" when classical works or fatwas cite narrations without stating a `ḥukm`.

### Per-Authority Fatwā Matrix & Divergence-Lineage Tagging

Do not collapse contemporary fatwas into a single `[CONTEMPORARY FATWĀ]` bucket. Enforce a fixed 5-slot output schema separating the classical *muʿtamad* from each contemporary authority individually, with an explicit lineage tag whenever a fatwa diverges:

> **Copy-Paste Prompt Rule:**
> Render rulings in five unmerged slots: (1) `Muʿtamad (Muntahā/Iqnāʿ)`, (2) `Ibn Bāz`, (3) `Ibn ʿUthaymīn`, (4) `al-Fawzān`, (5) `al-Lajnah al-Dāʾimah`. Populate each slot **only** from that authority's texts (output `NOT RETRIEVED` if absent). Append one mandatory tag to slots 2–5:
> - `[AGREES: MUʿTAMAD]`
> - `[DIVERGES: INTERNAL RIWĀYAH]` (adopts a non-*muʿtamad* Hanbali *wajh*/*riwāyah*)
> - `[DIVERGES: IKHTIYĀR IBN TAYMIYYAH]`
> - `[DIVERGES: EXTERNAL TARJĪḤ]`
> - `[UNRESOLVED]`

**Failure mode prevented:**
Prevents **intra-fatwa homogenization and lineage flattening**, where retrieving one scholar's divergence (e.g., Ibn ʿUthaymīn adopting Ibn Taymiyyah's *ikhtiyār*) is presented as "the contemporary fatwa," masking another authority's adherence to the *muʿtamad* (commonly al-Fawzān or al-Lajnah) or misclassifying an internal non-*muʿtamad* Hanbali *riwāyah* as a break from the school.

### Consonantal-Skeleton Word-Indexing and Tashkīl-Provenance Lock

LLMs routinely overlook swapped Arabic proclitics (`و`/`ف`/`ب`/`ل`) due to subword tokenization and silently inject memorized diacritics (*tashkīl*) onto unvocalized Shamela EPUB excerpts—risking altered *iʿrāb* or passive/active voice.

**Copy-Paste Prompt Rule:**
> Before marking any Arabic hadith *matn* or classical quote as verbatim against a `dorar.net` or NotebookLM source:
> 1. Strip diacritics from both candidate and retrieved witness into parallel unvocalized lines, numbering each space-delimited token (`[1]..[N]`).
> 2. Verify 1:1 token count and exact *ḥarf* match (including proclitics, *hamzah* seats, and `ة/ه` or `ى/ي`); flag any divergence as `[NON-VERBATIM: diff at token X]`.
> 3. **Tashkīl-Provenance Rule:** Output diacritics *only* if explicitly present on that exact token in the retrieved witness; never vocalize unvocalized EPUB text from parametric memory.

**Failure Mode Prevented:** Eliminates tokenization-induced blindness to single-letter particle substitutions across *riwāyāt*, prevents silent modernization of classical *rasm*, and stops fabricated vocalization from corrupting grammatical, legal, or doctrinal readings in `advanced-islam` and `radd-islam` citations.

### Intra-Author Rujūʿ (Retraction) & Chronological Supersession Gate

In classical *ṭalab al-ʿilm*, attributing a settled view (*madhhab*) to a scholar requires verifying *ākhir al-amrayn*—checking for later retractions (*rujūʿ*) before finalizing *ʿazw* (attribution). Multi-volume fatwa and *rudūd* corpora mix early transcripts and settled works without chronological sorting.

**Copy-Paste Prompt Rule:**
> Before finalizing any attribution to a single scholar on a contested issue, run a mandatory *rujūʿ* sweep within that scholar’s texts pairing the ruling’s Arabic keywords with retraction markers (`رجعت`, `تراجعت`, `الذي يظهر الآن`, `استقر`, `أعدل عن`). If conflicting statements from the same scholar appear, inspect explicit retraction clauses or work/edition chronology. Tag any retracted view `[SUPERSEDED_QAWL]` and present only the latest verified position as settled. If sequence cannot be proven from the retrieved snippets, output `[CHRONOLOGY_UNVERIFIED]` and report both views without harmonizing or choosing one.

**Failure Mode Prevented:**
Prevents the AI from presenting an early, abandoned fatwa or transcript as a scholar's final stance when semantic search retrieves an older, heavily quoted volume over a brief later correction.

## Run: 2026-12-26

### Editorial-Bracket (`[...]`) Isolation & Author-vs-Editor Footnote Tagging

**Technique & Prompt Rule:**  
During Shamela EPUB pre-chunking, run a DOM/regex pass before embedding to separate *muḥaqqiq* (editor) interventions from the primary author's *matn*:
1. **Inline Brackets:** Tag any span enclosed in `[...]` (excluding Shamela page markers) as `editor_interpolation`. Index a bracket-stripped copy for author-voice matching while preserving the raw bracketed text in the immutable display payload.
2. **Footnote Provenance Split:** Classify extracted footnote nodes rather than treating all footnotes uniformly: footnotes marked with authorial signatures (`منه` / `حاشية المصنف` / `المؤلف`) receive `note_origin="author"` (linked as secondary author payload); footnotes containing manuscript collations or editorial *takhrīj* (`في نسخة` / `أخرجه` / `إسناده`) receive `note_origin="muhaqqiq"`.
3. **Copy-Paste Rule:** *"Treat `[...]` spans inside classical matn as editorial reconstruction, not verbatim author text; never attribute `muhaqqiq` footnote glosses, gradings, or variant readings to the primary scholar."*

**Failure Mode Prevented:**  
Prevents chunkers and synthesis prompts from conflating modern editorial headings, supplied words, or manuscript-gap reconstructions (`[...]`) with classical Athari/Hanbali *matn*, and stops *muḥaqqiq* commentary from masquerading as the author's own words.

### Autoregressive Deferral via Inline Keys and Post-Prose Verification Ledger

**Technique / Copy-Paste Rule:**
Add this rule to `basic-islam`, `advanced-islam`, and `radd-islam`:
> **DEFERRED CITATION RULE:** Never write volume/page numbers or hadith gradings inline inside explanatory prose. Insert sequential keys (`[CITE-1]`, `[HADITH-1]`) instead. After concluding the prose, append a `Verification Ledger`. For each key, paste the *exact verbatim Arabic span* from the NotebookLM excerpt or `dorar.net` output first, and **only on the following field** extract the `Vol/Page` or `Grading` explicitly present inside that pasted span. If the pasted span lacks an explicit volume/page or grading word, write `OMITTED_IN_SOURCE`.

**Failure Mode Prevented:**
Prevents **autoregressive citation completion**. When models generate inline prose like *"Ibn Uthaymeen states in al-Sharḥ al-Mumtiʿ ("* or *"graded..."*, next-token probabilities strongly favor high-frequency parametric priors (plausible-looking volume/page pairs or default *ṣaḥīḥ* gradings) before retrieved metadata is verified. Forcing abstract keys in prose breaks mid-sentence completion momentum, while requiring the raw verbatim span *before* the extracted locator or grading field creates an attention-anchoring bottleneck that exposes missing metadata and blocks silent fabrication.

### Pre-Tanqīḥ & Ikhtiyārāt Quarantine (`Muʿtamad` Whitelist)

Contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee) regularly adopt positions from pre-*tanqīḥ* Hanbali works (e.g., *al-Mughnī*, *al-Furūʿ*) or independent Hanbali *ikhtiyārāt* (Ibn Taymiyyah, Ibn al-Qayyim), or frame the *madhhab* via *Zād al-Mustaqniʿ*—all of which can diverge from the settled late-*madhhab* *muʿtamad*.

**Copy-Paste Rule:**
> Populate the **Hanbali Muʿtamad** slot exclusively from `Tier-1 Post-Tanqīḥ` sources (*Muntahā al-Irādāt*, *al-Iqnāʿ*, *Ghāyat al-Muntahā*, and their canonical *shurūḥ*: *Sharḥ al-Muntahā*, *Kashshāf al-Qināʿ*, *Maṭālib Ūlī al-Nuhā*). Tag *al-Mughnī*, *al-Furūʿ*, uncorroborated *Zād al-Mustaqniʿ*, and Ibn Taymiyyah/Ibn al-Qayyim as `Tier-2 Pre-Tanqīḥ / Independent`. Never infer the *muʿtamad* from `Tier-2` citations inside contemporary fatwas; label such rulings `Fatwā via Pre-Tanqīḥ / Ikhtiyār` and run a separate `Tier-1` retrieval.

**Failure Mode Prevented:**
Prevents the AI from misattributing an early Hanbali *riwāyah*, uncorroborated *Zād* wording, or Taymiyyan *ikhtiyār* adopted by a contemporary mufti as the authoritative Hanbali *muʿtamad*, eliminating false convergence between classical *madhhab* codification and *dalīl*-based contemporary fatwas.

### Tarjamat al-Bāb and Muʿallaq-Header Quarantine for Takhrīj

**Technique & Prompt Rule:**
When Shamela EPUB chunks include injected `Kitāb`/`Bāb` breadcrumbs, tag every chapter-heading string as `[TARJAMAH_HEADER]` and isolate it from numbered `[MUSNAD_MATN]` entries. Add this rule to `basic-islam`, `advanced-islam`, and `radd-islam`:

> **Bāb-Header Quarantine:** Never cite text from a `باب` (`Tarjamah`) heading as a verbatim Prophetic *matn*, and never splice a `Tarjamah` wording onto the numbered *musnad* hadith beneath it. If a narration appears suspended (`muʿallaq`) inside a `Tarjamah`, label it `[MUʿALLAQ]`, record its introductory formula—decisive (`ṣīghat al-jazm`, e.g., *qāla* / *rawā*) vs. tentative (`ṣīghat al-tamrīḍ`, e.g., *yudhkaru* / *ruwiya*)—and verify its connected (`mawṣūl`) chain via `dorar.net` before stating an authenticity verdict.

**Failure Mode Prevented:**
Classical hadith compilations—most notably *Ṣaḥīḥ al-Bukhārī*—frequently place abridged paraphrases, *fiqh* deductions, and *muʿallaq* narrations inside `Bāb` titles. Without this quarantine, breadcrumb-augmented retrieval causes AI tools to quote a compiler's chapter summary as verbatim Prophetic speech, or to falsely project blanket "Ṣaḥīḥ" status onto an unverified *muʿallaq* header report.

### `Ijmāʿ`-Claim Counter-Sweep & Scope Tagging

**Technique / Prompt Rule:**
In *ṭalab al-ʿilm*, a lone scholar’s phrase (*“ajmaʿū,” “lā khilāf,” “ittafaqū”*) is never accepted at face value without cross-checking *khilāf* compendia. Add this mandatory verification step whenever any retrieved snippet asserts consensus:

> **Rule:** Before stating *ijmāʿ* or *ittifāq* in an output, run a targeted NotebookLM counter-query combining the issue's root terms with `خلاف` / `اختلفوا` / `قولان` across *al-Mughnī*, *Majmūʿ al-Fatāwā*, and contemporary fatwās (Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, al-Lajnah). Classify the claim into exactly one tag before drafting:
> 1. **Confirmed Ijmāʿ:** Consensus explicitly corroborated across primary references with no surfaced dissent.
> 2. **Scoped Ittifāq:** Phrase refers only to internal Hanbali *madhhab* agreement or a restricted period/group—state the scope explicitly.
> 3. **Contested Ijmāʿ:** At least one classical or contemporary authority in the corpus records a valid *khilāf*—suppress the unqualified consensus claim and cite the recorded dissent.

**Failure Mode Prevented:**
Prevents the AI from laundering loose rhetorical phrases (*“lā aʿlam fīhi khilāfan”* or *madhhab*-specific agreement) into universal *ijmāʿ*, which otherwise causes false *tabdīʿ* in `radd-islam` and erases legitimate juristic disagreement in `advanced-islam`.

### Skill-Scoped OPF Title Prefixing for Homonym & Tier Isolation

**Technique & Copy-Paste Rule:**
Before ingesting the 801 EPUBs into NotebookLM, rewrite both each file’s name and its internal OPF `<dc:title>` metadata tag using a deterministic schema:
`[NB]-[Tier]-[AuthorSlug]-[HijriCentury]-[ShortTitle]`
(e.g., `NB01-BASIC-Fawzan-15H-[Work]`, `NB07-RADD-ITaymiyyah-08H-alSarim`, `NB07-ENCY-Sects-15H-[Work]`).

Pair this with the following copy-paste rule in your skill prompts:
> "Inspect the `[NB]-[Tier]` prefix of every retrieved NotebookLM citation before synthesis. Under `basic-islam`, treat only `BASIC` sources as normative rulings and hold `ADV` sources for specialist caveats. Never cite `NB07-ENCY` (sect encyclopedias) as an Athari *ḥukm*; restrict `NB07-RADD` to `radd-islam` or explicit refutation queries. Verify `[AuthorSlug]-[HijriCentury]` to disambiguate homonymous *shurūḥ* and *fatāwā*."

**Failure Mode Prevented:**
In high-density notebooks (222 EPUBs in NB 01; 84 in NB 07), NotebookLM surfaces source titles rather than full bibliographic records during retrieval. Without `<dc:title>` tiering, identically titled classical commentaries or fatwa collections collide, and `basic-islam` queries suffer *tier bleed*—accidentally elevating dense refutations (`NB07-RADD`) or descriptive sect-encyclopedia entries (`NB07-ENCY`) into primary beginner rulings.

## Run: 2026-12-27

### Character-Exact `[raw: "..."]` Witness Rule for Locators & Gradings

**Copy-paste prompt rule (for `basic-islam`, `advanced-islam`, and `radd-islam`):**
> **Mandatory Raw-Witness Rule:** Every volume, page, hadith number, and hadith grading you output MUST be paired inline with `[raw: "..."]` containing the **exact, untranslated substring** copied character-for-character from the NotebookLM chunk or `dorar.net` result—formatted as `Vol. <V>, p. <P> [raw: "<verbatim Arabic locator>"]` or `<verdict> [raw: "<verbatim dorar.net hukm>"]`. Do not infer an unstated `Vol. 1`, extrapolate page ranges, convert numbering systems, or insert memorized print-edition pagination. If no literal matching substring exists in the retrieved payload, omit the locator or grading and write `[locator absent in chunk]` or `[grading absent — unverified on dorar.net]`.

**Failure mode prevented:**
Prevents two chronic hallucinations in Shamela EPUB and NotebookLM workflows: (1) silently substituting memorized print-edition volume/page numbers or defaulting single-number citations to `Vol. 1`, and (2) auto-completing unverified *takhrīj* gradings when a primary text (such as an Athari refutation in NB 07) only names a collector without a ruling. Requiring an untranslated `[raw: "..."]` witness blocks parametric recall at generation time and makes fabricated citations trivially detectable.

### Blind-First Two-Pass Retrieval (Muʿtamad-Before-Fatwā Isolation)

**Technique:**
Enforce two sequential, context-isolated passes instead of retrieving classical fiqh and contemporary fatwās in one prompt:
1. **Pass 1 (Blind *Muʿtamad* Lock):** Query only classical late-Hanbali *muʿtamad* texts (excluding contemporary fatwās and modern *shurūḥ* from context). Freeze the ruling, conditions, and exceptions into a read-only `[MUʿTAMAD_LOCK]` block.
2. **Pass 2 (Fatwā Diff):** Query Ibn Bāz, Ibn ʿUthaymīn, al-Fawzān, and the Permanent Committee separately. Compare each authority's position against `[MUʿTAMAD_LOCK]` using an explicit `[MATCHES | DIVERGES | RESTRICTS]` tag.

**Copy-Paste Rule:**
> *"Never retrieve contemporary fatwās in the same pass that establishes the Hanbali muʿtamad. Lock the muʿtamad first in isolation; then retrieve contemporary fatwās and tag each authority's delta against that frozen block."*

**Failure Mode Prevented:**
Eliminates **Context-Bleed Harmonization**—where persuasive contemporary *tarjīḥāt* (or modern *Zād* commentaries) present in the same context window bias the model into retroactively softening, reinterpreting, or misattributing the classical Hanbali *muʿtamad*.

### Single-Riwāyah Matn Lock Against Cross-Recension Splicing

When retrieving *aḥādīth* across dorar.net and Shamela EPUBs, LLMs frequently encounter parallel narrations (*ṭuruq*) with slight lexical variants (*ziyādāt* or wording shifts) and merge them into one composite Arabic quotation.

**Copy-Paste Prompt Rule:**
> `MATN-LOCK:` Every quoted Arabic hadith must trace verbatim to **one** retrieved witness block (`[riwāyah-lock: <Source/Bāb>]`). Never splice, harmonize, or borrow a single word, particle, or *ziyādah* from a parallel narration, *mutābaʿah*, or *shāhid* into another narration's Arabic text. If a *fiqhī* or *ʿaqadī* point depends on a variant wording, output each *riwāyah* in a separate quote block paired with its own dorar.net grading. If an EPUB author introduces a report with paraphrase markers (*bi-naḥwihi*, *bi-maʿnāhu*), label it `[paraphrase-naql]` and verify the exact *lafẓ* via dorar.net before citing it as verbatim hadith text.

**Failure Mode Prevented:**
Eliminates *talfīq al-alfāẓ* (synthetic patchwork hadiths)—where an AI blends wording from two valid chains into a hybrid *matn* found in no primary *muṣannaf*, misattributes a *ziyādah* to a collection that omits it, or builds *istinbāṭ* on a merged phrasing.

### Taḥrīr Maḥall al-Nizāʿ Pre-Synthesis Gate

In classical *ṭalab al-ʿilm*, a student isolates *maḥall al-nizāʿ* (the exact contested point) from *maḥall al-wifāq* (agreed premises) before weighing proofs or refutations. For `advanced-islam` and `radd-islam` (NB 07), enforce a pre-synthesis audit gating every retrieved snippet.

**Copy-paste prompt rule:**
> **TAḤRĪR GATE:** Before citing any *dalīl* or *radd* on a disputed issue, populate three source-backed slots:
> 1. `Wifāq`: Premises affirmed by all cited parties.
> 2. `Nizāʿ`: The exact contested *farʿ*, condition (*qayd*), or attribution.
> 3. `Out-of-Scope`: Adjacent cases outside this dispute.
> **Block:** Never deploy a snippet that only establishes `Wifāq` or refutes `Out-of-Scope` as proof for `Nizāʿ`. Re-query NotebookLM using the exact `Nizāʿ` terms until a direct witness is retrieved.

**Failure mode prevented:**
Eliminates *misplaced istidlāl* and *strawman-bleed*—where the AI cites a scholar's defense of a shared *aṣl* as settling a disputed *farʿ*, or misapplies an NB 07 refutation aimed at an extreme sect's claim against an agreed premise.

### XHTML Table & Hemistich (`Abyāt`) Tuple Serialization

**Technique:** Before uploading EPUBs to NotebookLM, run an XHTML pre-processor over all `<table>` elements:
1. **Comparative tables** (common in NB 07 sects/ideologies encyclopedias, *farāʾiḍ* shares, and Hanbali *furūq*): serialize each `<tr>` into a self-contained record repeating its `<th>` column headers inline: `[Row: <cell_1> | <col2_header>: <cell_2> | <col3_header>: <cell_3>]`.
2. **Verse tables** (two-column `ṣadr` / `ʿajuz` layouts used in Shamela EPUBs for *Nūniyyah*, *Hāʾiyyah*, and *Manẓūmāt*): merge each row into one line joined by ` *** ` (`<ṣadr> *** <ʿajuz>`) and unwrap the `<table>`.
3. **Copy-paste prompt rule (`advanced-islam` / `radd-islam`):** `"If a retrieved snippet shows unlabelled tabular fragments or detached hemistichs, output [TABLE/VERSE UNALIGNED — DO NOT ATTRIBUTE] and prohibit cross-column doctrinal synthesis."`

**Failure mode prevented:** NotebookLM's EPUB parser flattens `<table>` cells sequentially, stripping row–column alignment. In NB 07 sect-comparison matrices, this silently shifts an Ashʿarī, Muʿtazilī, or Rāfiḍī tenet into the adjacent Athari/Hanbali column, or splits a doctrinal *bayt* mid-ruling across chunk boundaries, causing severe sectarian or juristic misattribution.

### Clause-Level Ziyādah & Idrāj Decomposition for Hadith Audits

**Copy-Paste Rule (`radd-islam`):**
> Before grading or rebutting any cited hadith, split the quoted *matn* at every conjunction, exception, or explanatory phrase into numbered clauses (`C1, C2, ... Cn`). Never verify a hadith solely by its opening phrase (*maṭlaʿ*). Audit each clause independently against dorar.net and primary hadith sources—prioritizing the specific clause carrying the opponent's *maḥall al-istidlāl* (proof-point). Tag every clause separately as `[MATCHED-IN-RIWĀYAH]`, `[ZIYĀDAH (independently graded)]`, `[MUDRAJ/GLOSS]`, or `[UNATTESTED]`. Never propagate an authentic grade (`Ṣaḥīḥ`/`Ḥasan`) from `C1` to subsequent clauses unless a single verified *riwāyah* attests to the entire sequence.

**Failure Mode Prevented:**
Eliminates the **"Takhrīj Halo Effect"** in polemical audits. Opponents frequently graft a weak/anomalous addition (*ziyādah*), narrator gloss (*mudraj*), or fabricated tail onto a famous authentic opening. Standard RAG or *maṭlaʿ*-based searches match the authentic core and falsely inherit a blanket `Ṣaḥīḥ` ruling for the disputed proof-clause—or conversely, dismiss an authentic core as fabricated because an appended clause is unattested.

## Run: 2026-12-28

### Universal Rule (`Ḥukm Kullī`) vs. Case-Specific Fatwa (`Wāqiʿat ʿAyn`) Quarantine

Hanbali *muʿtamad* manuals (*al-Muntahā*, *al-Iqnāʿ*) state prospective, universal rules (*aḥkām kulliyyah*), whereas contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee) frequently resolve *waqāʾiʿ aʿyān*—retrospective or caller-specific concessions conditioned on *jahl*, *ṭūl al-zamān*, *ḍarūrah*, or completed acts.

**Copy-Paste Prompt Rule:**
Before comparing any retrieved contemporary fatwa against the Hanbali *muʿtamad*, classify its bound Q&A pair as `[KULLĪ]` (general prospective rule) or `[WĀQIʿAH]` (retrospective or excusatory ruling tied to the questioner's *ḥāl*).
- **Quarantine Rule:** Never place a `[WĀQIʿAH]` fatwa in a "Divergence from the *Muʿtamad*" slot as the scholar's general *tarjīḥ*. Label it `Case-Specific Exemption (Fatwā Khāṣṣah)` and require a separate `[KULLĪ]` retrieval from that authority before reporting disagreement with the *muʿtamad*.

**Failure Mode Prevented:**
Eliminates phantom *khilāf* where an AI mistakes a contemporary scholar's case-bound concession (such as overlooking a missing condition after an act has occurred out of ignorance) for a rejection of the classical Hanbali baseline prohibition or *shurūṭ*, preserving clean separation between abstract *muʿtamad* fiqh and applied *iftāʾ*.

### Fiqh-Paraphrase (`Riwāyah bi-l-Maʿnā`) Quarantine Before `dorar.net` Takhrīj

**Copy-Paste Prompt Rule:**
> Any hadith wording extracted from a fiqh manual, fatwa, or *radd* (NB 07) must be tagged `[PARAPHRASE-SUSPECT]`—never placed in `«...»` or queried as an exact string. For `dorar.net` *takhrīj*: (1) query 3–4 distinctive Arabic root-keywords from the passage (stripping particles and pronouns); (2) retrieve the canonical *matn* from the matched primary collection and lock it as `[VERBATIM-MATN]`; (3) compare the jurist's phrasing against `[VERBATIM-MATN]`. If wording differs, emit `[BI-L-MAʿNĀ DELTA]` and block any *ḥukm* that relies on the divergent wording unless independently verified in `dorar.net`.

**Failure Mode Prevented:**
Classical Hanbali texts, Ibn Taymiyyah's refutations, and contemporary fatwas routinely cite hadiths *bi-l-maʿnā* (by meaning), adjust pronouns to fit prose syntax, or condense phrasing. Treating a jurist's prose as verbatim *matn* causes exact-string `dorar.net` searches to return false negatives ("unverified/fabricated") or tricks the model into wrapping an unauthentic hybrid paraphrase inside `«...»` while attaching a `Sahih` grading from a superficially similar *riwāyah*.

### Grammatical *Tamrīḍ* vs. *Jazm* Attribution Lock

In classical *ṭalab al-ʿilm*, scholars distinguish *ṣiyagh al-jazm* (active, assertive verbs like *qāla*, *rawā*, *thabata*) from *ṣiyagh al-tamrīḍ* (passive or tentative forms like *ruwiya*, *yurwā*, *qīla*, *yuqālu*, *dhukira*, *ḥukiya*), which deliberately signal unverified transmission, hearsay, or implicit weakening.

**Prompt Rule (for `basic-islam`, `advanced-islam`, and `radd-islam`):**
Before presenting any retrieved narration, fiqh attribution, or sect claim from the EPUB corpus, require an inline verb-voice check:
1. Extract the exact Arabic introductory phrase (`[verb: "..."]`).
2. If the phrase is *tamrīḍ*, tag the claim `[TAMRĪḌ]` and render it strictly in tentative English ("It is reported...", "It is said...")—never as an asserted quote ("The Prophet said...", "The Imam held...").
3. Bar `[TAMRĪḌ]` reports from serving as standalone legal proofs or `radd-islam` refutation premises unless corroborated by an explicit *jazm* witness or verified via `dorar.net`.

**Failure Mode Prevented:**
Prevents LLMs from flattening Arabic passive reporting markers into confident English assertions during translation or synthesis—stopping the workflow from upgrading an author's deliberate hesitation or weak citation into authoritative evidence.

### XHTML Heading-Breadcrumb Injection for Long-Section Scoping

**Technique (EPUB Pre-Processing + Prompt Rule):**
Before uploading the 801 EPUBs into Notebooks 01–07, run an XHTML DOM pass over each spine document that maintains a live stack of active headings (`<h1>`–`<h6>`). Whenever a heading updates—and every ~250 words inside long sections—inject a compact plain-text breadcrumb (e.g., `[Scope: كتاب > باب > فصل > الوجه]`) directly into the text flow. Pair this with a copy-paste prompt rule across `basic-islam`, `advanced-islam`, and `radd-islam`:
> *"Scope every retrieved passage strictly by its nearest `[Scope: ...]` breadcrumb. Never generalize a sub-point (`فصل`, `تنبيه`, `فرع`, or `الوجه`) beyond its governing `Kitāb` or `Bāb`."*

**Failure Mode Prevented:**
Classical texts in Notebooks 01–07—especially multi-volume Hanbali *fiqh* manuals and extended refutations like *al-Tisʿīniyyah*—span dozens of pages under generic headings (`فصل`, `مسألة`, `الوجه`). NotebookLM's passage chunker detaches deep paragraphs from their parent chapter headers, causing retrieval collisions where a chapter-bound exception, an opponent's premise under refutation, or a restricted *masʾalah* is misread as an unconditional Athari or Hanbali ruling.

### Blind Query-Stripping & Primary-First Audit Before NB 07 Retrieval

When `radd-islam` audits an opponent's citation, never pass the opponent's thesis, polemical gloss, or summary into NotebookLM or `dorar.net` alongside the cited text.

**Copy-paste rule for `radd-islam`:**
1. **Strip & Isolate:** Extract only 3–6 distinctive lexical tokens from the opponent's quoted text and any stated locator; strip all surrounding polemical claims.
2. **Primary-First Audit:** Query NB 01–06 (for Qur'an, tafsir, or classical texts) and `dorar.net` (for exact hadith wording and *ḥukm*) *blind* to the opponent's argument. For non-Muslim scripture references absent from the corpus, emit `UNVERIFIED_EXTERNAL_LOCUS` instead of reconstructing verses from parametric memory.
3. **Context-Window Diff:** Compare the opponent's quote against the retrieved witness plus its adjacent preceding and following clauses to flag dropped conditions, swapped referents, or silent splices.
4. **NB 07 Rebuttal Pass:** Only after locking the verified diff, query NB 07 for the Athari refutation.

**Failure mode prevented:** Eliminates *confirmation-biased retrieval* and *framing bleed*, where embedding an opponent's spin pulls polemical summaries instead of the primary locus—causing the model to miss subtle quote-mining or strawman the opponent's actual citation.

### `Qawl`-vs-`Qāʾil` Scope Typing and `Murād` Istifṣāl Lock

When cross-referencing Notebook 07 (refutations/sects) with Notebooks 01–06 (primary creed/hadith/fatwas), enforce a **Verdict-Scope & Intent Gate** in `radd-islam` and `advanced-islam` prompts before synthesis:

```text
NB07_CROSSREF_RULE:
1. Before merging any NB 07 refutation verdict (kufr, bidʿah, ḍalāl) with NB 01–06 sources, extract:
   - Ambiguous_Term: [term] -> Istifṣāl_Senses (NB 01–06): [Sense A | Sense B]
   - NB07_Target_Scope: [Qawl/Statement ONLY | Madhhab/Doctrine | Muʿayyan]
   - Specialist_Caveats (NB 01–06): [murād al-qāʾil / iqāmat al-ḥujjah / intifāʾ al-mawāniʿ]
2. If NB07_Target_Scope = Qawl or Madhhab, block transferring that verdict to a specific individual (muʿayyan) unless NB 01–06 verify all conditions are met and impediments (mawāniʿ) are absent.
3. State the NB 01–06 sense-clarification before citing NB 07's refutation.
```

**Failure mode prevented:** Prevents LLMs from collapsing an unconditional NB 07 condemnation of a statement (*ḥukm ʿalā al-qawl*) or sect doctrine into an unqualified ruling on an equivocal term or named individual (*al-muʿayyan*), which otherwise silently erases Athari *istifṣāl* on speaker intent (*murād*) and *mawāniʿ* caveats from Notebooks 01–06.

## Run: 2027-01-01

### Diachronic Sub-Sect & Phase Anchoring

**Technique & Prompt Rule (`radd-islam` / Al-Bahith Radd Planner):**
Heresiographical encyclopedias in NB 08/Shelf 07 often collapse centuries of doctrinal evolution under single eponymous labels (e.g., *Ashʿariyyah*, *Murjiʾah*, *Jahmiyyah*, *Ṣūfiyyah*). Add this copy-paste rule to `radd-islam` and the Al-Bahith radd synthesis prompt:

> **Phase-Lock Rule:** Whenever a source attributes a position to a collective sect label, tag it with `[PHASE/BRANCH: <era or sub-sect> | TIER: primary radd / encyclopedia]`. Cross-check any NB 08 encyclopedia summary against classical primary *rudūd* (NB 04/08) and historical *ṭabaqāt* (NB 09) before synthesis. Never merge doctrines from *mutaqaddimūn* (early) and *mutaʾakhkhirūn* (late) phases—or distinct sub-factions—under one unqualified sect heading. If a retrieved classical *radd* targets a different historical phase than the queried figure or encyclopedia entry, isolate them into separate chronological sub-sections.

**Failure Mode Prevented:**
Prevents **anachronistic doctrinal flattening**—such as projecting late philosophical *kalām* onto early figures, conflating Salaf-era *Jahmiyyah* usage with later *firaq* taxonomies, or applying a refutation of an extremist sub-sect (*ghulāt*) to an entire school—thereby eliminating strawmanning and inaccurate *tabdīʿ*/*takfīr* scoping.

### `Āthār` Chain-Tier Compression and `Tanawwuʿ`-vs-`Taḍādd` Gate

**Planner Rule (`gemini-3.5-flash-lite` → `gemini-4-hydrogen`):**
Before synthesizing Shelf 01/NB 01 *Tafsīr bi-l-Maʾthūr* or Shelf 03/NB 05 *Uṣūl*/*Qawāʿid* passages, enforce two pre-prose triage steps:
1. **Isnad-to-Tier Folding:** To save context budget for trailing caveats and *qawāʿid* exceptions (`illā`/`yustathnā`), let the planner compress repetitive *isnād* links into one authority tag per report—while keeping verbatim *matn* and `[RAW_LOCATOR]` intact for `verifier.py`: `[MARFŪʿ]`, `[ṢAḤĀBĪ_SABAB]`, `[ṢAḤĀBĪ_RAʾY]`, `[TĀBIʿĪ]`, or `[ISRĀʾĪLĪ/ḌAʿĪF]`.
2. **Strict `Taʿāruḍ` Order:** Test divergent *āthār* or texts sequentially:
   - **`Jamʿ` / `Tanawwuʿ`:** Check if variations are complementary examples (*ikhtilāf tanawwuʿ*) or *ʿāmm*/*khāṣṣ* reconciliations; if so, harmonize and block *tarjīḥ*.
   - **`Naskh`:** Permit abrogation **only** with an explicit *naskh* report in the retrieved sources—never infer it.
   - **`Tarjīḥ`:** For true *taḍādd*, weigh *isnād* tier, *siyāq*, and *lughah*.

**Failure Mode Prevented:**
Prevents long *asānīd* from truncating downstream scholarly caveats/exceptions under token limits, stops *Tābiʿī* *ijtihād* or *Isrāʾīliyyāt* from being cited as binding *tafsīr*, and blocks hallucinated *naskh* or false *tarjīḥ* when Salaf reports are complementary.

### Line-Atomic FTS5 Indexing and Clitic-Expanded BM25-RRF

**Technique:**
1. **Line-atomic partitioning:** For dense *rijāl* and lexicon works (e.g., *Taqrīb al-Tahdhīb*), index individual `\n`-delimited entries—not whole pages—into a dedicated FTS5 table `(book_id UNINDEXED, page_id UNINDEXED, head_norm, entry_norm, entry_root)`, keeping `page_id` solely for locator hydration.
2. **Headword & clitic-root expansion:** Store each entry's opening 1–4 tokens (lemma/narrator) in `head_norm` and ISRI light-stemmed roots in `entry_root`. Expand each query token `t` into:
   `(head_norm:(t_vars) OR entry_norm:(t_vars) OR entry_root:stem(t))`
   where `t_vars` strips/prepends Arabic proclitics (`ال، و، ف، ب، ك، ل، وال، بال، لل`).
3. **Weighted BM25 + RRF:** Rank FTS5 hits with `bm25(fts_entries, 0, 0, 8.0, 2.0, 1.0)` so `head_norm` outranks body mentions, then fuse top-50 FTS5 and vector results via Reciprocal Rank Fusion (`1 / (60 + rank)`), weighting FTS5 `2x` on dictionary shelves.

**Failure Mode Prevented:**
Prevents vector search from burying 1-line entries inside multi-entry pages, stops page-level FTS5 `AND`/`NEAR` queries from pairing one narrator's name with another's grading on the same page, and recovers matches hidden by attached Arabic proclitics (e.g., `بالسند` vs. `السند`).

### Immutable Turn-Scoped Keys (`[T#-S#]`) and Verbatim Carryover Hydration

Reusing turn-local `[S1]` IDs across SQLite chat turns causes slot collisions in `verifier.py`, while feeding raw prior assistant prose induces telephone-game drift where legal caveats (*quyūd*) and locators silently decay.

**Technique:**
1. **Immutable Keys:** Store every retrieved chunk in a SQLite `turn_evidence` table `(chat_id, turn_id, slot)` and assign turn-scoped keys (`[T1-S1]`, `[T2-S1]`).
2. **Topic-Shift & Carryover Gate:** On Turn $N$, `gemini-3.5-flash-lite` outputs `TOPIC_SHIFT: true|false` and `CARRYOVER_KEYS: [...]`. When `TOPIC_SHIFT` is `true`, evict all prior `T#` chunks from active context.
3. **Verbatim Re-Hydration:** Re-inject the exact SQLite `text_verbatim`, `hamesh_verbatim`, `[RAW_LOCATOR]`, and lane tag for `CARRYOVER_KEYS`, while compressing prior assistant turns in history to `[User Question + Cited T#-S# Keys]` (stripping prose summaries).
4. **Prompt Rule:** *"Reason only from active `[T#-S#]` evidence blocks; never treat prior assistant paraphrases as authoritative quotes or rulings."*
5. **Verifier Check:** Resolve `[T#-S#]` in `verifier.py` strictly against `Turn_N ∪ CARRYOVER_KEYS`.

**Failure Mode Prevented:** Eliminates cross-turn `[S#]` misattribution, stale-madhhab or ruling bleed after topic pivots, and cumulative paraphrase hallucination across multi-turn follow-ups.

### Vision-Prior Firewall & Boundary-Diff Auditing for Image Claims

**Technique:** Enforce a two-stage vision-to-RAG pipeline for uploaded screenshots and clips:
1. **Literal-OCR Extraction (No Auto-Repair):** Prompt the vision model with a strict schema: *"Transcribe only clearly visible Arabic characters. Replace blurry, occluded, or edge-cropped words with `[?]`. Never complete truncated lines from memory. Separately extract visual tamper/crop cues (font/compression shifts, baseline breaks, mid-sentence cuts) and isolate user-added captions, English translations, and claimed book/page citations into `claimed_metadata`."*
2. **Anchor-Only FTS5 Retrieval:** Strip `claimed_metadata` (which often reflects non-Shamela editions or spoofed citations) and query Al-Bahith’s FTS5 index exclusively using clean, `[?]`-free 3–4-word Arabic n-grams from the literal body.
3. **Window Boundary Diff:** Retrieve the matched Shamela page plus a ±200-word window and run deterministic token-span alignment against the literal transcription to flag cropped conditions/exceptions, stitched non-adjacent sentences, or English translation drift before generating the answer.

**Failure Mode Prevented:** Stops vision-language models from silently "healing" blurry, truncated, or Photoshopped screenshots using memorized canonical texts, while catching edition-number mismatches, spliced quotes, and distorted social-media translations.

### Narrator-Edge Triplet Anchoring & Conditional *Jarḥ* Binding

**Technique / Rule:**
Before querying NB 10 (*Tahdhīb al-Kamāl*, *Mīzān*, *Taqrīb*) for any narrator surfaced by `dorar.net` or NB 02, extract each chain link as a **4-field edge tuple**: `(Target_Rāwī, Immediate_Shaykh, Immediate_Tilmīdh, Ṣīghat_al-Adāʾ)`. Enforce this planner/prompt rule:
> *Never query or grade a narrator by bare name. Confirm an NB 10 biography match only when both `Immediate_Shaykh` and `Immediate_Tilmīdh` appear in that entry’s teacher/student lists. Grade the **edge**—not merely the narrator—along four conditional axes: (1) `Jarḥ/Taʿdīl Muqayyad` (reliability specific to that shaykh or locale), (2) `Tadlīs` + `ʿAnʿanah` (non-explicit transmission), (3) `Ṭabaqah/Inqiṭāʿ` gap, and (4) `Ikhtilāṭ` timing. Cross-check flagged edges against NB 02 (`ʿIlal`) and NB 03 (`Shurūḥ` *mutābaʿāt* notes) to verify whether a defect is confined to that `ṭarīq` or reflects a cross-route `matn` `shudhūdh`.*

**Failure Mode Prevented:**
Prevents **homonym collisions** (*al-muttafiq wa-l-muftariq*) in NB 10 and eliminates **false-clean `Taqrīb` passes**, where an LLM clears an *isnād* because every narrator is *thiqah* individually while missing shaykh-specific weakness, hidden *tadlīs*, or misclassifying a route-specific *ʿillah* as a *matn* defect.

## Run: 2027-01-02

### Ordered Taʿāruḍ Resolution Gate & Chronology-Locked Naskh

**Technique & Prompt/Verifier Rule:**
When two retrieved texts or *āthār* appear to conflict, enforce a strict three-stage resolution ladder in the synthesis prompt (`[1. JAMʿ] → [2. NASKH] → [3. TARJĪḤ]`) backed by a deterministic regex/span check in `verifier.py`:
1. **Copy-paste prompt rule:** *"Never claim abrogation (`naskh`) or reject a text (`tarjīḥ`) if reconciliation (`jamʿ` via `takhṣīṣ`, `taqyīd`, or differing contexts) is documented in the sources. You may output `naskh` ONLY if a retrieved `[S#]` snippet explicitly states chronological posteriority (`متأخر` / `بعده`) or an explicit scholar verdict (`نسخ` / `منسوخ`). Otherwise, record `NASKH: UNPROVEN` and proceed to `TARJĪḤ` stating the exact `murajjiḥ` (e.g., stronger *isnād* or *qawl al-ṣaḥābī* corroboration). Reserve the final bullet exclusively for retrieved `shurūṭ/mustathnayāt` caveats so token truncation never drops them."*
2. **Verifier check:** If prose asserts `نَسَخَ` / `منسوخ` / `abrogated`, verify the cited `[S#]` contains a matching Arabic *naskh*/chronology witness; otherwise reject and trigger regeneration.

**Failure Mode Prevented:**
Prevents LLMs from hallucinating chronological abrogation (`naskh`) from mere apparent contradiction, skipping valid *jamʿ*, or clipping reconciling *qayd*/exception clauses under tight token budgets.

### Tiered FTS5 Column Weighting (`head`/`surf`/`root`) with *Iʿlāl* & Span-Density Reranking

Clitic stripping alone misses Arabic hollow/defective roots (*iʿlāl*: `صام`/`صيام` vs. `صوم`, `قضى`/`أقضية`) and broken plurals (`مسألة`/`مسائل`), while standard page-level `bm25()` buries 1-line *rijāl* or lexicon entries because surrounding unrelated lines inflate document length (`dl`).

**Technique:**
1. **3-Column FTS5 Table:** Normalize `أ/إ/آ→ا`, `ى→ي`, `ة→ه`, and strip *tashkīl*/*taṭwīl* into three columns:
   - `head_norm`: section headers plus the first 4 tokens after any newline or entry delimiter (isolating *Taqrīb* head-names and lexicon lemmata).
   - `surf_norm`: full normalized page text.
   - `root_norm`: offline root tokens (`ISRI`/`CAMeL` stemmer + static *iʿlāl*/broken-plural map normalizing `باع/مبيع→بيع`, `أقضية/قضى→قضي`, `أئمة→أمم`).
2. **Weighted `bm25()` Retrieval:** Run `MATCH 'head_norm:(Q) OR surf_norm:(Q) OR root_norm:(R)' ORDER BY bm25(pages_fts, 12.0, 4.0, 1.0) ASC` so headword and exact surface hits strictly outrank noisy root-only expansions.
3. **Min-Span Reranker:** Re-score the top 100 FTS5 hits in Python by minimum character span containing all query terms (`≤120` chars = high boost), eliminating page-length penalties on dense multi-entry dictionary and *tarājim* pages.

### Asymmetric History Replay with Manāṭ-Invalidation Tombstones

In FastAPI, decouple conversational memory from prior AI conclusions using a SQLite `turn_evidence` table (`turn_id, ref_key, shelf_id, lane, book_id, page_id, manat_json`) alongside raw messages. On every follow-up, instruct the `gemini-3.5-flash-lite` planner to classify the turn transition before retrieval:
- `EXTEND`: identical question, conditions (*manāṭ*), and shelf/lane.
- `CONDITION_MUTATION`: user alters a legal parameter (e.g., *safar*, coercion, ignorance, or switching from `CONTEMPORARY_LANE` to `MUTAMAD_LANE`).
- `TOPIC_SHIFT`: unrelated issue or shelf change.

When building the prompt payload for `CONDITION_MUTATION` or `TOPIC_SHIFT`, strip prior assistant prose rulings from the message history—replacing them with `[PRIOR_HUKM_TOMBSTONED: condition/topic changed]`—and hydrate **only** `turn_evidence` raw `text_verbatim` rows matching the new `shelf_id`/`lane` (dropping `TOPIC_SHIFT` rows entirely). Update `verifier.py` to reject any `[T#-S#]` citation from a tombstoned turn or mismatched lane.

**Prevents:** Cross-turn verdict inertia and *manāṭ* bleed—where the model anchors on its own Turn-1 synthesized ruling after the user introduces a disqualifying *māniʿ* or shifts lanes—forcing fresh primary-text re-derivation while preserving verified Shamela provenance on true `EXTEND` follow-ups.

### Dotless Rasm-Skeleton (*Iʿjām*-Stripped) FTS5 Recovery for Screenshot OCR

**Technique:**
Add a lightweight dotless *rasm* FTS5 column (or normalized shadow index) alongside your existing `text_verbatim` index by collapsing diacritical dots (*iʿjām*) in addition to hamzas and *tashkīl*: `ب/ت/ث/ن/ي → ٮ`, `ج/ح/خ → ح`, `د/ذ → د`, `ر/ز → ر`, `س/ش → س`, `ص/ض → ص`, `ط/ظ → ط`, `ع/غ → ع`, `ف/ق → ڡ`.

In Al-Bahith’s vision-to-RAG pipeline, whenever a screenshot’s VLM transcription yields zero exact FTS5 hits (or fails inside a claimed book), automatically fall back to a dotless `NEAR()` query using 3–4 rare tokens (`length ≥ 4`), scoped first to the claimed `book_id` and then shelf-wide. Retrieve the top candidate pages via `read_book_page`, then run a character-level diff between the screenshot OCR string and the primary Shamela `text_verbatim` + `hamesh_verbatim` (plus ±1 page context).

**Failure Mode Prevented:**
JPEG compression, watermarks, and stylized social-media fonts routinely cause vision models to misread dotted homographs (`ت/ث/ن`, `ج/خ`, `ف/ق`), breaking exact FTS5 matching and triggering false “unverified/absent” outputs or unnecessary web fallbacks. Dotless *rasm* recovery locks onto the exact Shamela page despite OCR dot errors—while exposing deliberate single-dot tampering or cropped *istidrāk* clauses via verbatim diff.

### Three-Slot Defect-Class Router for `dorar.net`, NB 02/03 & NB 10

Before querying NB 10 (*Rijāl*), classify every defect signal from `dorar.net`, NB 02 (*ʿIlal*), and NB 03 (*Shurūḥ*) into three non-substitutable slots enforced via prompt routing and `verifier.py`:

1. **`RIJĀL_ḌABṬ`** (narrator integrity/precision): Query NB 10 (*Taqrīb*, *Mīzān*, *al-Jarḥ wal-Taʿdīl*) with narrow `[ism + nasab + ṭabaqah]` identifiers.
2. **`ITTIṢĀL_SAMĀʿ`** (*irsāl*, *inqiṭāʿ*, *tadlīs*, *ʿanʿanah*): Block resolution via *Taqrīb* reliability labels alone; query *Tahdhīb al-Kamāl* (`روى عن / عنه`, death dates) in NB 10 for teacher–student *liqāʾ*, and NB 02 *ʿIlal* for explicit *taḥdīth* (*ḥaddathanā*) across parallel *ṭuruq*.
3. **`ṬURUQ_ʿILLAH`** (*shudhūdh*, *idrāj*, *iḍṭirāb*, *waqf/rafʿ* conflict, *tafarrud* of a *thiqah*): Quarantine from NB 10 *taʿdīl* overrides; resolve solely via NB 02 *ʿIlal*, NB 03 *Shurūḥ*, and `dorar.net` parallel *ṭuruq*.

**Copy-Paste Rule (`verifier.py` + prompt):** If `dorar.net` or NB 02/03 records an `ITTIṢĀL_SAMĀʿ` or `ṬURUQ_ʿILLAH` defect, reject any synthesis upgrading the hadith solely from NB 10 `ثقة / صدوق` grades (`"رجاله ثقات"` cannot overturn *tadlīs*, *irsāl*, or *shudhūdh*).

**Failure Mode Prevented:** Prevents NB 10 *taʿdīl* lookups from masking broken transmission links (*inqiṭāʿ/tadlīs*) or *matn*/recension defects (*shudhūdh/idrāj*) established in NB 02, NB 03, and `dorar.net`.

### Five-Stratum Hanbali Lineage Tagging & NB 05/06 Anchor Routing

Tag Shelf 03/08 books in SQLite (`hanbali_stratum` column) and enforce this copy-paste synthesis rule across Al-Bahith and NotebookLM:

1. **Query NB 05’s cached `00` anchor first** for any Hanbali question; **query NB 06’s `00` anchor only** to trace raw *Masāʾil* or contrast early *Salaf*/*madhāhib* positions.
2. **Tag every retrieved Hanbali claim into five non-interchangeable strata:**
   - `[H1: Masāʾil]` (NB 06 / Shelf 08): Aḥmad’s raw *riwāyah* from a specific transmitter—never state as *the* madhhab.
   - `[H2: Mughnī-Tarjīḥ]` (Ibn Qudāmah): Comparative *dalīl*-based preference; distinguish from *al-Muqniʿ*’s unresolved *riwāyāt*.
   - `[H3: Tanqīḥ]` (*al-Inṣāf* / *al-Tanqīḥ*): al-Mardāwī’s settlement of `[H1–H2]` (*al-madhhab* vs. *rājiḥ*).
   - `[H4: Late Muʿtamad]` (*al-Muntahā* > *al-Iqnāʿ*, verified via *Daqāʾiq*/*Maṭālib*): Binding late madhhab verdict.
   - `[H5: Ikhtiyārāt]` (Ibn Taymiyyah): Independent *tarjīḥ*; must be rendered in a separate `Ikhtiyār` clause.

**Failure Mode Prevented:** Stops the model from presenting an isolated NB 06 *Masāʾil* narration, Ibn Qudāmah’s comparative *dalīl* preference in *al-Mughnī*, or Ibn Taymiyyah’s *ikhtiyār* as the settled `[H4]` Hanbali *muʿtamad*, while preserving NB 05 vs. NB 06 provenance via the `00` anchor indices.
