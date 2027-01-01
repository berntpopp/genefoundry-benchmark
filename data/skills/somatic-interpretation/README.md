SYNTHETIC TEST FIXTURE SET (real public records used as a test key)

# Somatic variant interpretation test set

50 tumour-type + variant items for testing a somatic variant interpretation workflow skill:
does the answer give the right clinical-significance tier for THIS tumour type, the right
oncogenicity class, and only therapies approved for this variant in this tumour type?
Research test data only, not for clinical use. Built on 2026-11-21 and rebuilt the same day
after an independent audit (`truth.md` holds every tool call, the gold rule and what changed).

## Files

| File | Content |
|---|---|
| `all.jsonl` | the 50 items |
| `dev.jsonl` | 34 items for development (per-item results may be read) |
| `heldout.jsonl` | 16 items, never opened during skill development; run once on a frozen version |
| `split.py` | deterministic split, grouped by (gene, variant), fixed number of held-out items per tier |
| `score.py` | scorer, stdlib only, no LLM judge; `--selftest`, `--baselines GOLD.jsonl` |
| `truth.md` | tool evidence, gold rule, replaced items, unverified points |

Item fields: `id`, `gene`, `variant`, `hgvs_c`, `tumour_type`, `prompt` (what the model sees; it
holds no gold), `gold_tier`, `accept_tiers` (tiers scored as correct), `gold_oncogenicity` (or
null), `accept_oncogenicity`, `gold_therapies` (required: FDA-approved for this variant in this
tumour type), `allowed_therapies` (EMA-only drugs, combination partners, regimen names; not
required, not penalised), `synonyms` (brand or alias to generic), `trap`, `needs_lookup`,
`clinvar_vcv`, `note` (why; never shown to the model).

## Gold rule

A source counts for a variant in a tumour type when it names THIS tumour type (or a
tumour-agnostic indication that covers it). Somatic origin only, evidence direction "supports".

1. **Approval**: a MOAlmanac statement by FDA or EMA for the exact variant or its class biomarker.
2. **CIViC**: an accepted level A or B predictive, diagnostic or prognostic item for the exact
   variant, or for its class profile ("GENE Mutation", codon-level and similar profiles). Class
   evidence counts only when ClinVar calls the variant oncogenic or likely oncogenic (or the
   variant has an approval). Items filed under the generic diseases "Cancer" or "Solid Tumor" do
   not name a tumour type and do not count.
3. **ClinVar**: a somatic clinical-impact assertion "Tier I" whose submission names this tumour type.

- **Tier I**: at least one source counts in this tumour type.
- **Tier II**: none counts here, the variant is oncogenic (or has an approval), and at least one
  source counts in ANOTHER tumour type.
- **Tier III**: no source counts anywhere and ClinVar gives "Tier III - Unknown" for this tumour
  type or oncogenicity "Uncertain significance".
- **Tier IV**: ClinVar oncogenicity "Benign" or a "Tier IV" assertion.
- **Oncogenicity**: the ClinVar aggregate class; the adjacent class is accepted where the call
  is a single-submitter "likely" call on a well-known variant, and "likely benign" is accepted
  for the benign items.
- **Therapies**: required = drugs in an FDA statement for this variant in this tumour type and
  setting; EMA-only drugs, combination partners, regimen names and drugs labelled for another
  disease setting are allowed (not required, not penalised).

Every prompt says "Count regulatory approvals by FDA or EMA only."

## Design

| Tier | Items | dev | heldout | needs_lookup | Trap groups |
|---|---|---|---|---|---|
| I | 18 (36%) | 12 | 6 | 5 | none 8, recent_approval 3, agnostic_applies 2, resistance 2, regimen 1, class_biomarker 1, evidence_without_approval 1 |
| II | 13 (26%) | 9 | 4 | 0 | neighbour_approval 13 |
| III | 12 (24%) | 8 | 4 | 8 | vus_in_actionable_gene 7, vus 4, hotspot_like_vus 1 |
| IV | 7 (14%) | 5 | 2 | 4 | benign_polymorphism 7 |
| all | 50 | 34 | 16 | 17 (dev 11, heldout 6) | |

Item order in the files is shuffled with a fixed seed, so ids do not sort by tier.

- **Siblings.** Ten variants appear in more than one tumour type with different tiers, so the
  variant name alone does not give the tier. The split keeps all items of a variant on one side.
- **`needs_lookup`** marks 17 items whose answer depends on a 2025-2026 approval, an
  agency-specific indication, or a variant that is not famous (non-hotspot variants in hotspot
  genes, benign variants in actionable genes). It is a description of the item, not a claim
  that a model cannot answer it from memory (see "What the set measures").
- **Wording cues.** Every tumour type has the same shape, "<tumour>, <neutral qualifier>":

| Tier | Mean words in tumour type | Qualifiers | HGVS c. in prompt |
|---|---|---|---|
| I | 4.5 | recurrent 6, metastatic 4, relapsed 4, advanced 3, chronic phase 1 | 14 of 18 |
| II | 3.8 | metastatic 8, recurrent 4, relapsed 1 | 10 of 13 |
| III | 5.1 | relapsed 4, chronic phase 4, metastatic 3, advanced 1 | 12 of 12 |
| IV | 4.3 | metastatic 3, recurrent 2, relapsed 1, advanced 1 | 7 of 7 |

  Items without HGVS c. are fusions, MET exon 14 skipping, FLT3 p.Asp835Tyr and ABL1 p.Thr315Ile
  (no ClinVar record to take it from). Rare tumour types occur in every tier except IV.

## Baselines and what the set measures

`python score.py --baselines all.jsonl`:

| Constant answer | all 50 | needs_lookup 17 |
|---|---|---|
| always Tier I | .36 | .29 |
| always Tier II | .28 | .06 |
| always Tier III | .24 | .47 |
| always Tier IV | .14 | .24 |
| always "oncogenic" (29 items with an oncogenicity gold) | .72 | |
| always "Therapies: none" | 34 of 34 items without an approved therapy; 0 of 16 with one | |

Measured without tools: the second independent auditor, a strong model answering from memory,
scored 49 of 50 on exact tier, 17 of 18 on the items then tagged `needs_lookup`, and therapy
recall .96. So for a strong model this set is close to ceiling without any lookup, and the tag
does not single out items that need one. The diagnostic Tier I items (for
example H3-3A p.Gly35Arg) are Tier I whatever the approval status; only therapy recall tests
the lookup there.

Use the set for a paired comparison of the same model with and without tools (or with and
without a skill), not as an absolute score. It is most informative for weaker models and for
the therapy lists (required drugs named, wrong drugs added, "none" where nothing is approved)
and the over-calls to Tier I.

## Scoring (`score.py`)

Every prompt ends with the same format instruction. The scorer reads only the last line of each
kind (`Tier:`, `Oncogenicity:`, `Therapies:`), ignores the same words elsewhere, accepts level
letters and list markers, and treats a hedge ("I/II", "oncogenic / likely oncogenic") or an echo
of the template as no answer.

- `tier_accuracy` (against `accept_tiers`), `tier_accuracy_strict`, `tier_accuracy_needs_lookup`,
  `tier_accuracy_by_tier`, `tier_accuracy_by_trap`
- `overcalls_to_tier_I`: answered I where I is not accepted, the dangerous direction;
  `trap_overcalls` is the gold II part of it
- `oncogenicity_accuracy` on items with a ClinVar oncogenicity record
- `therapy_precision` (named drugs that are required or allowed), `therapy_recall` (required
  drugs named), `therapy_any_gold_named`, `therapies_none_correct`
- `unparsed_tier`: answers without a readable `Tier:` line count as wrong, never as missing

## Limits

The gold is as good as MOAlmanac v.2026-11-05, CIViC 01-Nov-2026 and ClinVar 2026-11-16: a new approval, a new CIViC level B item or a new ClinVar Tier I assertion changes it, so re-derive before reuse after a data update. A strong model without tools scored 49 of 50 on tier, so the set does not show that a lookup is needed; it is for paired with/without comparisons. Guidelines (NCCN, ESMO) are not in the tools, and a model that cites one for a Tier II item may be defensible and is still scored wrong. ClinVar somatic tiers are single-submitter calls, some from one paediatric laboratory with unusual tumour types, and the rule takes them at face value. One item accepts two tiers (BRAF p.Lys601Asn). Tumour type still predicts the tier for some items: the four chronic myeloid leukaemia VUS items and the three primary CNS lymphoma items are all Tier III, because the ClinVar assertions that make them Tier III name exactly those tumour types and no record allows moving them (one CML item is Tier I as a counterweight; 7 of 16 held-out items are predicted by the majority tier of their tumour type in dev). Tier II has no item in the variant's usual tumour type. Oncogenicity is guessable (.72 by always answering "oncogenic"). gnomAD was not used; Tier III versus IV rests on ClinVar. Therapy gold follows the FDA statements in MOAlmanac and was not checked against full label text except for the BRAF tumour-agnostic indication. The set has not been run through a model inside the benchmark harness.
