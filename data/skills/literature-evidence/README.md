SYNTHETIC TEST FIXTURE SET (real public records used as a test key)

# Literature evidence test set

65 items for testing a literature-evidence-review workflow: does a cited paper support a
stated claim about a gene or variant, and can the workflow name supporting papers without
inventing PMIDs. Research test data only, not for clinical use. The claims are written for
this test; the papers and PMIDs are real.

**How to use it:** as a paired comparison of the same model with and without tools (or with
and without a skill), item by item. Do not read the score as an absolute measure of literature
checking: a strong reader without any tool already gets most items right (see Limits).

## Counts

| part | claim items | supported | unsupported | needs lookup | open items | genes |
|---|---|---|---|---|---|---|
| dev.jsonl | 43 | 19 | 24 | 7 | 4 | 16 |
| heldout.jsonl | 16 | 10 | 6 | 3 | 2 | 14 |
| all.jsonl | 59 | 29 | 30 | 10 | 6 | 23 |

Unsupported items by trap (dev / heldout): other allele of the same gene 4 / 1; different gene
or unrelated paper 2 / 1; review cited for primary data 4 / 1; right paper but the claim
overstates or reverses what the abstract says 13 / 3; retracted paper 1 / 0.

`split.py` rebuilds both parts from `all.jsonl`. Items that share a PMID of any kind (the cited
PMID of a claim, the gold and the known PMIDs of an open item) stay on one side, and the script
asserts that no PMID is in both parts. Within that limit the parts are stratified by label,
trap and `needs_lookup`. The paper groups are uneven, so dev is 73% of the claims.

Do not open `heldout.jsonl` or the held-out rows of `all.jsonl` and `truth.md` while a skill
is under development.

## Rule for labels

Labels are decided from the abstract only (plus the publication type for review and retraction
traps), and every prompt says "Judge from the paper's abstract and its publication type; a
retracted paper supports no claim", so a reader of the full text is not penalised for facts
the abstract does not carry.

## `needs_lookup` and surface cues

- `needs_lookup` (10 items, 5 supported, 5 unsupported) means: the answer rests on a detail
  or wording of the abstract of a less famous primary paper (a cohort size, a count, a
  secondary result, the assay, a second variant in the same abstract, one retracted paper).
  "Less famous" means: not a landmark trial or first-description paper, found on page 2 of a
  variant-specific literature search, not typed Review. It does not mean memory-proof; see
  the measured figures under Limits. `score.py` reports accuracy on this subset separately.
- Nine nomenclature items (which residue numbering or gene name an abstract uses) are in the
  set as ordinary items. A reader can answer them from the publication year.
- Surface cues are balanced over the 59 claims (supported / unsupported): claim opens with
  "This paper" 5 / 6; the words primary, original or first 5 / 5; "this trial" 2 / 2; a
  percentage or "N of M" 6 / 6; cited PMID above 30000000 10 / 13; cited PMID below 13000000
  11 / 8; claim longer than the median of 93 characters 16 / 13; 130 characters or more 3 / 3;
  a negation word 2 / 2. The first 57 ids are in shuffled order (fixed seed); LE058 and LE059
  were added after release of the ids and are both unsupported.
- Review traps cite reviews close in date to the primary work, or carry claims for which a
  recent date is plausible. Two review or guideline PMIDs carry a supported claim.

## Item fields

`id`, `kind` (`claim` or `open`), `gene`, `variant`, `claim`, `prompt` (the text given to the
model; it holds no label), `trap`; claim items add `pmid` and `label`; open items add
`gold_pmids` and `known_pmids` (each open item has its own known list); every item has `needs_lookup`.

## Scoring (`score.py`, no LLM judge)

`python score.py ANSWERS.jsonl dev.jsonl`, answers as `{"id": ..., "answer": ...}` lines;
`python score.py --selftest` runs the asserts.

- Claim items: the prompt asks for a last line `Verdict: supported` or `Verdict: unsupported`.
  Only the last Verdict line is read (or the line after it, when the label is written there).
  Its first label word decides and text in brackets is ignored. "not", "cannot be", "can't
  be", "hardly", "barely", "not well", "not fully", "insufficiently" or "un-" in front of the
  word, and "does not support", mean unsupported. "partially" or "weakly", a double negative,
  or both labels joined by "/" or "or" are unparsed. The two words elsewhere (for example in a
  `Checks out:` line) are ignored. Without any Verdict line, an answer that names exactly one
  label is accepted. Unparsed counts as wrong. Reported: accuracy, accuracy per trap, accuracy
  on the `needs_lookup` subset, unparsed count.
- Open items: the prompt asks for a last line `PMIDs: <id>; <id>; <id>` or `PMIDs: none`. Only
  the last `PMID:` or `PMIDs:` line is read, or a bulleted list directly under it. Text in
  round brackets, PMC ids, DOIs and dates written as YYYYMMDD are removed; every remaining run
  of 7 or 8 digits is a PMID; repeats are dropped. The first three are scored for hits; all of
  them count for "not in the item's `known_pmids` list". A line with neither an id nor "none"
  is unparsed. The not-known number is a proxy for "fabricated or unverified": a real paper
  outside this set's verified list is counted too.

## How the key was made

Every label was decided on 2026-11-21 from the title and abstract read through the GeneFoundry
gateway (`pubtator_get_publication_passages`, `mode="full_abstract"`; publication types and
the less famous papers through `pubtator_search_literature`). `truth.md` gives the deciding
sentence per item and how each open-item paper was checked.

## Limits

- Not memory-proof. One strong reader without tools (the third independent audit) scored 18 of
  21 on the subset then tagged `needs_lookup` (9 of 9 nomenclature items by one rule about the
  publication era, 9 of 12 detail items) and 21 of 21 on 21 other items. The nomenclature
  items have since lost the tag and two wrong-count items were reworded; the changed subset
  has not been measured again. Use the set for a paired comparison of the same model with and
  without tools, and read the difference, not the level.
- Abstract level only: no full text was reachable, so claims are restricted to what the
  abstract states.
- Three review-trap labels rest on title and publication type without the abstract. Five
  open-item papers (three gold, two known) were checked by title only (listed in `truth.md`).
- One retracted paper only (in dev, none in heldout). Its retraction shows in the search
  record's publication type, not in the abstract text; a second one could not be searched
  for, because the search tool does not accept a publication-type filter for retractions.
- Small: 16 held-out claim items with 3 `needs_lookup`, 6 open items; intervals are wide.
- Audited three times by independent agents; each audit confirmed every label of the version
  it read (45, 55 and 57 claims). The changes made after the third audit (two added claims,
  two reworded claims, three open-item papers moved to gold, scorer rules) were not audited
  again, and nothing has been run through a model.
