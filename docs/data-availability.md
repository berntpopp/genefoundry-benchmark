# Data availability

## Available here

- Development items of every question set, and the public sources of all sets ([provenance](../data/PROVENANCE.md))
- Scores per question, summaries and run manifests for every published result
- Code, prompts, scorers, configuration and registered protocols

## Withheld

| Material | Reason |
|---|---|
| Held-out items and answer keys of the five workflow-skill sets | Further held-out runs are planned. Item ids are in `data/skills/withheld_ids.json` |
| Material of studies W2 to W4 (`experiments/2026-12-*`) | Studies not finished when this snapshot was made. Their [protocols](prereg/README.md) are public |
| W2 case-report texts | Mixed licences. PMIDs and DOIs will be published, as the protocol states |
| Raw model logs | They contain held-out items. Each result has a `manifest.json` with the SHA-256 of its logs |
| Logbook and cluster files | Internal infrastructure |

## Checking withheld files

[withheld.sha256](withheld.sha256) fixes the content of 65 withheld files. Once they are released, check
them from the repository root:

```bash
sha256sum -c docs/withheld.sha256
```

Study folders are fixed by their git tree ids:

| Folder | Tree |
|---|---|
| `experiments/2026-12-w2-case-reports/` | `75329bb7bfef2023320b0184e6393acbb39a48f6` |
| `experiments/2026-12-w3/` | `8a23bbcf3e5cba7691c34478c3653a2dad8e0f2f` |
| `experiments/2026-12-w4/` | `e2a3d2f623867f9971e7cd2da53bf6471fa0b9dc` |

## Differences from the private release v0.1.3

- Scorer self-tests cover development items only. `split.py` and the multilingual `build.py` need withheld files.
- The somatic scorer takes its drug list from development items. This can change secondary therapy metadata,
  not the tier score.
- The literature scorer's self-test uses invented PubMed ids in place of held-out ones.
- Held-out rows and examples were removed from answer keys and set descriptions.
- Entries `catalogue.*` of `manuscript_results.yml` and held-out skill scores cannot be recomputed here.
- Local paths and one host name were shortened in three manifests and `manuscript_results.yml`. No score changed.
- The registered protocols are kept byte for byte, so some of their links point to withheld folders.
