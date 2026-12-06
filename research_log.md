
## Run: 2026-12-06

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
