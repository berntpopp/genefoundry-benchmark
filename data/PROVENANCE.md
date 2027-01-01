# Source data provenance

## MARRVEL test cases

- Source URL: https://huggingface.co/datasets/hjeong84/marrvel-mcp-benchmark-data/resolve/8e895924b1b19dc5ede19669bbf66c2d8d2eb5f0/test_cases.json
- Pinned revision: `8e895924b1b19dc5ede19669bbf66c2d8d2eb5f0`
- Local file: `data/marrvel/test_cases.json`
- SHA-256: `1ad7295ba181f92f3fc11320e8f7250a7400af6f48ac6f00c84bd56ff55b870e`
- Retrieved: 2026-07-26
- License: MIT (dataset card; the MARRVEL-MCP notice is in `data/licenses/MARRVEL-MCP-MIT.txt`)

`data/marrvel/compatible_ids.json` is a 26-item compatibility filter for this
benchmark. It is not a new gold standard and does not alter the source test
cases.

## GeneHop

- Source URL: https://raw.githubusercontent.com/ncbi/GeneGPT/0a2a327a507be49e660597769cc53431abd6613a/data/genehop.json
- Pinned revision: `0a2a327a507be49e660597769cc53431abd6613a`
- Local file: `data/genehop/genehop.json`
- SHA-256: `99c3a955801ca40f47cb69f638a87c0f3b53dc6427423bf4fd33cf355c0bfb92`
- Retrieved: 2026-07-26
- Status: GeneHop/GeneGPT data from NCBI is public domain (`data/licenses/NCBI-GeneGPT.txt`).

## GeneTuring

- Source URL: https://raw.githubusercontent.com/ncbi/GeneGPT/0a2a327a507be49e660597769cc53431abd6613a/data/geneturing.json
- Pinned revision: `0a2a327a507be49e660597769cc53431abd6613a` (same commit as GeneHop)
- Local file: `data/geneturing/geneturing.json` (unmodified)
- SHA-256: `c9687cea4c7651722919fbdfda4c5c1f3b3538d5224278de00c8e6a8742ba06b`
- Retrieved: 2026-11-18
- Status: public domain. The repository `LICENSE` at the pinned commit is the NCBI
  Public Domain Notice (United States Government Work).
- Scoring reference: `evaluate.py` at the same commit
  (https://github.com/ncbi/GeneGPT/blob/0a2a327a507be49e660597769cc53431abd6613a/evaluate.py).

The file holds 9 tasks of 50 questions. The loader uses 7; the two alignment tasks
(`Human genome DNA aligment`, `Multi-species DNA aligment`) stay in the file but are
not loaded.

## Biomni-Eval1 patient gene detection

- Source URL: https://huggingface.co/datasets/biomni/Eval1/resolve/51f97feb9e377fac7384faae49046bc067283c38/biomni_eval1_dataset.parquet
- Pinned revision: `51f97feb9e377fac7384faae49046bc067283c38`
- Source file SHA-256: `cb8443b059cfc81d3d94bab35473bb271b4e7e1935473f2b61b5fae58a2db861`
- Local file: `data/biomni/patient_gene_detection.json`
- Local file SHA-256: `487217506c5b09ca4716092d4b633f90b92858d9e66934cc573559200efbf03d`
- Retrieved: 2026-11-18
- License: Apache-2.0 (copy in `data/licenses/Apache-2.0.txt`; dataset card; https://www.apache.org/licenses/LICENSE-2.0).
  Source: Biomni (https://github.com/snap-stanford/Biomni).
- Scoring reference: `biomni/eval/biomni_eval1.py` in that repository (branch `main`
  as read on 2026-11-18; not pinned to a commit).

Modified from the source: the local file is a format conversion (parquet to JSON)
filtered to the 50 rows with `task_name == "patient_gene_detection"`; rows are in
source order and all six columns are kept unchanged. It was produced once with
pyarrow 26.0.1, which is not a project dependency:

```bash
uv run --no-project --with pyarrow python -I -c "
import json, sys, pyarrow.parquet as pq
rows = [r for r in pq.read_table(sys.argv[1]).to_pylist() if r['task_name'] == 'patient_gene_detection']
open(sys.argv[2], 'w').write(json.dumps(rows, indent=1) + '\n')
" biomni_eval1_dataset.parquet data/biomni/patient_gene_detection.json
```

## Workflow-skill sets (`data/skills`)

Written for this benchmark. The somatic and report-review keys use facts from these releases:

| Source | Release | Licence |
|---|---|---|
| [CIViC](https://civicdb.org) | 2026-11-01 | CC0 1.0 |
| [Molecular Oncology Almanac](https://moalmanac.org) (Van Allen lab) | v.2026-11-05 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); statements were reduced to tier, drug and approval |
| [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) | 2026-11-16 | NCBI, public domain |

Each set's README names its other sources.
