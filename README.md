<!-- Generated from docs/README.template.md and benchmark.toml. Do not edit. -->

# GeneFoundry Benchmark

[![CI](https://github.com/berntpopp/genefoundry-benchmark/actions/workflows/ci.yml/badge.svg)](https://github.com/berntpopp/genefoundry-benchmark/actions/workflows/ci.yml)
[![GeneFoundry](https://img.shields.io/badge/GeneFoundry-genefoundry.org-a4316f)](https://genefoundry.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Research use only](https://img.shields.io/badge/use-research%20only-lightgrey)

**Looking it up beats remembering.** [GeneFoundry](https://genefoundry.org) connects language models to
30 genetics databases through one MCP server. With it, three models answered 80% to 95% of held-out
genetics questions correctly. From memory, they reached 4% to 59%.

**[genefoundry.org](https://genefoundry.org)** ·
**[Source code](https://github.com/berntpopp/genefoundry-router)** ·
**[All databases](https://github.com/berntpopp/genefoundry-router#federated-backends)** ·
**[Full report](experiments/2026-11-20-final/README.md)**

## Key results

| | |
|---|---|
| **+33 to +81 points** | Every model improved on every question set |
| **16 of 18** | comparisons with other tool servers clearly won on multi-step and patient gene questions |
| **4 to 5 tool calls** | solve a patient gene case; other servers need 14 to 34 |
| **5% → 87%** | on patient gene cases for an open model running on a single GPU |

## Every model gets better

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/lookup-dark.svg">
  <img src="docs/figures/lookup-light.svg" alt="Correct answers without tools and with GeneFoundry" width="100%">
</picture>

<details>
<summary>Numbers, confidence intervals and tokens</summary>

| Set | Model | No tools | GeneFoundry | Gain in points (95% CI) | Tokens per question |
|---|---|---:|---:|---:|---:|
| Gene facts | Claude Haiku 5.5 | 31% | **90%** | +59 (51 to 66) | 0.4k → 87k |
| Gene facts | gpt-oss 120B | 28% | **85%** | +57 (50 to 65) | 0.5k → 69k |
| Gene facts | GPT-6 Luna | 32% | **92%** | +60 (52 to 67) | 0.9k → 71k |
| Multi-step | Claude Haiku 5.5 | 54% | **95%** | +41 (21 to 59) | 0.7k → 124k |
| Multi-step | gpt-oss 120B | 38% | **86%** | +48 (32 to 65) | 0.7k → 106k |
| Multi-step | GPT-6 Luna | 59% | **92%** | +33 (17 to 50) | 0.8k → 100k |
| Patient gene | Claude Haiku 5.5 | 5% | **87%** | +81 (67 to 95) | 1.7k → 88k |
| Patient gene | gpt-oss 120B | 4% | **80%** | +76 (61 to 89) | 2.9k → 119k |
| Patient gene | GPT-6 Luna | 16% | **85%** | +69 (47 to 89) | 4.9k → 79k |

</details>

## The lead grows with the difficulty

On single facts, GeneFoundry and ToolUniverse are level. When a question needs several steps,
GeneFoundry leads, and the choice of model matters far less.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/servers-dark.svg">
  <img src="docs/figures/servers-light.svg" alt="Correct answers by tool server, question set and model" width="100%">
</picture>

<details>
<summary>Numbers per model</summary>

| Set | Model | [GeneFoundry](https://genefoundry.org) | [MARRVEL-MCP](https://github.com/hyunhwan-bcm/MARRVEL_MCP) | [ToolUniverse](https://github.com/mims-harvard/ToolUniverse) | [BioMCP](https://github.com/genomoncology/biomcp) |
|---|---|---:|---:|---:|---:|
| Gene facts | Claude Haiku 5.5 | **90%** | 85% ~ | 86% ~ | 70% |
| Gene facts | gpt-oss 120B | 85% | 82% ~ | **89%** ~ | 68% |
| Gene facts | GPT-6 Luna | 92% | 84% | **95%** ~ | 74% |
| Multi-step | Claude Haiku 5.5 | **95%** | 79% | 67% | 64% |
| Multi-step | gpt-oss 120B | **86%** | 61% | 56% | 47% |
| Multi-step | GPT-6 Luna | **92%** | 72% ‡ | 85% ~ ‡ | 56% |
| Patient gene | Claude Haiku 5.5 | **87%** | 45% | 51% | 9% † |
| Patient gene | gpt-oss 120B | **80%** | 5% † | 15% † | 5% † |
| Patient gene | GPT-6 Luna | **85%** | 32% † | 73% ~ | 9% † |

**Bold**: highest. **~**: no clear difference to GeneFoundry (95% interval includes zero). **†**: over 20% of samples reached the message or time limit. **‡**: fewer repeats than planned.

</details>

## Fewer steps to the answer

| Tool calls per case | GeneFoundry | MARRVEL-MCP | ToolUniverse | BioMCP |
|---|---:|---:|---:|---:|
| Claude Haiku 5.5 | **3.6** | 16.7 | 15.0 | 23.1 |
| gpt-oss 120B | **5.0** | 18.1 | 13.7 | 15.5 |
| GPT-6 Luna | **3.7** | 31.3 | 18.9 | 34.1 |

With three times the message and time limits, GPT-6 Luna comes close to GeneFoundry's 85% using
ToolUniverse (84%) or MARRVEL-MCP (77%), but needs 5 to 10 times as many calls.

## One tool makes the difference

GeneFoundry ranks all candidate genes against a patient's phenotype in a single call
([hpo-link](https://github.com/berntpopp/hpo-link)). Take this tool away and accuracy falls. Give it to
MARRVEL-MCP and accuracy rises.

| Model | GeneFoundry | without the ranking tool | MARRVEL-MCP | with the ranking tool |
|---|---:|---:|---:|---:|
| Claude Haiku 5.5 | 87% | 49% (−37) | 45% | 84% (+39) |
| gpt-oss 120B | 71% | 43% (−28) | 5% | 49% (+44) |
| GPT-6 Luna | 88% | 67% (−21) | 32% | 92% (+60) |

Patient gene cases, points gained or lost in brackets.

## It works on your own hardware

| No tools → GeneFoundry | Gene facts | Multi-step | Patient gene |
|---|---:|---:|---:|
| gpt-oss 120B | 27% → **89%** | 43% → **87%** | 5% → **87%** |
| Gemma 4 31B | 18% → **84%** | 4% → **82%** | 8% → **60%** |

Open-weight models, each on a single GPU.

## The questions

| Set | Questions | Task | Example |
|---|---:|---|---|
| **Gene facts**<br>[GeneTuring](https://github.com/Winnie09/GeneTuring) | 175 | One lookup: aliases, identifiers, gene and SNP locations | *Convert ENSG00000091592 to official gene symbol.* |
| **Multi-step**<br>[GeneHop](https://github.com/ncbi/GeneGPT) | 23 | Chained lookups: from a disease to its genes to their chromosome bands | *List chromosome locations of the genes related to Distal renal tubular acidosis.* |
| **Patient gene**<br>[Biomni-Eval1](https://huggingface.co/datasets/biomni/Eval1) | 25 | Find the causal gene among 8 to 20 candidates from a patient's phenotype terms | *Phenotypes HP:0000348, HP:0000407, … Candidate genes ENSG00000066279, …* |

Another set, 21 lookups from [MARRVEL-MCP](https://github.com/hyunhwan-bcm/MARRVEL_MCP), was used during development.
Its results are in the [full report](experiments/2026-11-20-final/README.md).

## Method

- **Fair comparison:** same questions, model, limits and scoring. Only the tools change.
- **Held-out questions:** tools were developed on one half of each set; all results here come from the other.
- **Repeats:** gene facts once, multi-step three times, patient gene three times. Local models ran every set three times.
- **Scoring:** fixed rules for gene facts and patient gene; Claude Sonnet 5 grades multi-step answers.
- **Statistics:** paired by question, 95% bootstrap intervals, no correction for multiple tests.
- **Versions:** November 2026, GeneFoundry router 0.13.12. The ranking tool and local model runs used 0.14.9.

Every number, table and figure on this page is generated from [`benchmark.toml`](benchmark.toml) and the
recorded [results](experiments/2026-11-20-final/results).

## Learn more

| | |
|---|---|
| **Use GeneFoundry** | [genefoundry.org](https://genefoundry.org) · [Connect a client](https://github.com/berntpopp/genefoundry-router#quick-start) |
| **Explore the evidence** | [Full report](experiments/2026-11-20-final/README.md) · [All experiments](experiments/README.md) · [Registered protocols](docs/prereg/README.md) |
| **Check the numbers** | [Protocols](docs/protocols.md) · [Reproducibility](docs/reproducibility.md) · [Running](docs/running.md) · [Data sources](data/PROVENANCE.md) · [Data availability](docs/data-availability.md) |

## Citation

```bibtex
@software{popp_genefoundry_benchmark,
  author = {Popp, Bernt},
  title  = {GeneFoundry Benchmark},
  url    = {https://github.com/berntpopp/genefoundry-benchmark},
  year   = {2026}
}
```

Code: [MIT](LICENSE). Question sets keep their [own licences](data/PROVENANCE.md).
