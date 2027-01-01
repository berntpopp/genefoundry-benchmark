{#- Wording and layout of README.md. Scores come from the files named in benchmark.toml: type none here. -#}
{%- macro cell(r, arm, suite) -%}
{%- set s = r.arms.get(arm) if r else none -%}
{%- if not s %}–{% else -%}
{%- set best = r.arms.items() | rejectattr("0", "equalto", "closed_book") | map(attribute="1.accuracy") | max -%}
{%- set versus = r.get("genefoundry_vs_" ~ arm) -%}
{{ "**" if s.accuracy == best }}{{ s.accuracy | pct }}{{ "**" if s.accuracy == best }}
{{- " ~" if versus and versus.delta_ci_low <= 0 <= versus.delta_ci_high }}
{{- " †" if s.limit_rate > report.limit_flag }}
{{- " ‡" if s.epochs < suite.passes }}
{%- endif %}
{%- endmacro -%}
{%- macro calls(r, arm) -%}
{%- set s = r.arms.get(arm) if r else none -%}
{%- if not s %}–{% else -%}
{%- set best = r.arms.items() | rejectattr("0", "equalto", "closed_book") | map(attribute="1.tool_calls_mean") | min -%}
{{ "**" if s.tool_calls_mean == best }}{{ "%.1f" | format(s.tool_calls_mean) }}{{ "**" if s.tool_calls_mean == best }}
{%- endif %}
{%- endmacro -%}
<!-- Generated from docs/README.template.md and benchmark.toml. Do not edit. -->

# GeneFoundry Benchmark

[![CI](https://github.com/berntpopp/genefoundry-benchmark/actions/workflows/ci.yml/badge.svg)](https://github.com/berntpopp/genefoundry-benchmark/actions/workflows/ci.yml)
[![GeneFoundry](https://img.shields.io/badge/GeneFoundry-genefoundry.org-a4316f)](https://genefoundry.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Research use only](https://img.shields.io/badge/use-research%20only-lightgrey)

**Looking it up beats remembering.** [GeneFoundry](https://genefoundry.org) connects language models to
{{ report.databases }} genetics databases through one MCP server. With it, {{ models | length | word }} models answered {{ tools_low }}% to {{ tools_high }}% of held-out
genetics questions correctly. From memory, they reached {{ closed_low }}% to {{ closed_high }}%.

**[genefoundry.org](https://genefoundry.org)** ·
**[Source code](https://github.com/berntpopp/genefoundry-router)** ·
**[All databases](https://github.com/berntpopp/genefoundry-router#federated-backends)** ·
**[Full report](experiments/2026-11-20-final/README.md)**

## Key results

| | |
|---|---|
| **+{{ gain_low }} to +{{ gain_high }} points** | Every model improved on every question set |
| **{{ hard_won }} of {{ hard_all }}** | comparisons with other tool servers clearly won on multi-step and patient gene questions |
| **{{ calls_low }} to {{ calls_high }} tool calls** | solve a patient gene case; other servers need {{ calls_other_low }} to {{ calls_other_high }} |
| **{{ local_best.closed | pct }} → {{ local_best.enabled | pct }}** | on patient gene cases for an open model running on a single GPU |

## Every model gets better

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{{ report.figures }}/lookup-dark.svg">
  <img src="{{ report.figures }}/lookup-light.svg" alt="Correct answers without tools and with GeneFoundry" width="100%">
</picture>

<details>
<summary>Numbers, confidence intervals and tokens</summary>

| Set | Model | No tools | GeneFoundry | Gain in points (95% CI) | Tokens per question |
|---|---|---:|---:|---:|---:|
{% for s in suites %}{% for m in models %}{% set r = results[m.id, s.id] %}
{% if r %}{% set p = r.paired %}
| {{ s.name }} | {{ m.name }} | {{ p.closed | pct }} | **{{ p.enabled | pct }}** | {{ "%+.0f" | format(100 * p.delta) }} ({{ "%.0f to %.0f" | format(100 * p.delta_ci_low, 100 * p.delta_ci_high) }}) | {{ r.arms.closed_book.tokens_mean | k }} → {{ r.arms.genefoundry.tokens_mean | k }} |
{% else %}
| {{ s.name }} | {{ m.name }} | – | – | – | – |
{% endif %}
{% endfor %}{% endfor %}

</details>

## The lead grows with the difficulty

On single facts, GeneFoundry and ToolUniverse are level. When a question needs several steps,
GeneFoundry leads, and the choice of model matters far less.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{{ report.figures }}/servers-dark.svg">
  <img src="{{ report.figures }}/servers-light.svg" alt="Correct answers by tool server, question set and model" width="100%">
</picture>

<details>
<summary>Numbers per model</summary>

| Set | Model |{% for a in servers %} [{{ a.name }}]({{ a.url }}) |{% endfor +%}
|---|---|{{ "---:|" * servers | length }}
{% for s in suites %}{% for m in models %}{% set r = results[m.id, s.id] %}
| {{ s.name }} | {{ m.name }} |{% for a in servers %} {{ cell(r, a.id, s) }} |{% endfor +%}
{% endfor %}{% endfor %}

**Bold**: highest. **~**: no clear difference to GeneFoundry (95% interval includes zero). **†**: over {{ report.limit_flag | pct }} of samples reached the message or time limit. **‡**: fewer repeats than planned.

</details>

## Fewer steps to the answer

| Tool calls per case |{% for a in servers %} {{ a.name }} |{% endfor +%}
|---|{{ "---:|" * servers | length }}
{% for m in models %}{% set r = results[m.id, main_suite.id] %}
| {{ m.name }} |{% for a in servers %} {{ calls(r, a.id) }} |{% endfor +%}
{% endfor %}

With {{ raised.factor }} times the message and time limits, {{ raised.model }} comes close to GeneFoundry's {{ raised.run.gf | pct }} using
{% for key, name in raised.servers.items() %}{{ name }} ({{ raised.run[key] | pct }}){{ " or " if not loop.last }}{% endfor %}, but needs {{ ratio_low }} to {{ ratio_high }} times as many calls.

## One tool makes the difference

GeneFoundry ranks all candidate genes against a patient's phenotype in a single call
([hpo-link](https://github.com/berntpopp/hpo-link)). Take this tool away and accuracy falls. Give it to
MARRVEL-MCP and accuracy rises.

| Model | GeneFoundry | without the ranking tool | MARRVEL-MCP | with the ranking tool |
|---|---:|---:|---:|---:|
{% for m in models if m.curated_key is defined %}
{% set cut = curated["ablation.rank.heldout." ~ m.curated_key] %}{% set added = curated["transplant.heldout." ~ m.curated_key] %}
| {{ m.name }} | {{ cut.full | pct }} | {{ cut.without | pct }} (−{{ "%.0f" | format(100 * cut.diff) }}) | {{ added.marrvel_mcp | pct }} | {{ added.marrvel_plus_rank | pct }} (+{{ "%.0f" | format(100 * added.diff_transplant_marrvel_mcp) }}) |
{% endfor %}

Patient gene cases, points gained or lost in brackets.

## It works on your own hardware

| No tools → GeneFoundry |{% for s in suites %} {{ s.name }} |{% endfor +%}
|---|{{ "---:|" * suites | length }}
{% for m in local_models %}
| {{ m.name }} |{% for s in suites %}{% set r = m.rows.get(s.id) %} {% if r %}{{ r.paired.closed | pct }} → **{{ r.paired.enabled | pct }}**{% else %}–{% endif %} |{% endfor +%}
{% endfor %}

Open-weight models, each on a single GPU.

## The questions

| Set | Questions | Task | Example |
|---|---:|---|---|
{% for s in suites %}
| **{{ s.name }}**<br>[{{ s.source }}]({{ s.url }}) | {{ s.n }} | {{ s.asks }} | *{{ s.example }}* |
{% endfor %}

{% for s in development_suites %}
Another set, {{ s.n }} lookups from [{{ s.source }}]({{ s.url }}), was used during development.
Its results are in the [full report](experiments/2026-11-20-final/README.md).
{% endfor %}

## Method

- **Fair comparison:** same questions, model, limits and scoring. Only the tools change.
- **Held-out questions:** tools were developed on one half of each set; all results here come from the other.
- **Repeats:** {% for s in suites %}{{ s.name | lower }} {{ s.passes | times }}{{ ", " if not loop.last }}{% endfor %}. Local models ran every set {{ local_passes | times }}.
- **Scoring:** fixed rules for gene facts and patient gene; {{ report.grader }} grades multi-step answers.
- **Statistics:** paired by question, 95% bootstrap intervals, no correction for multiple tests.
- **Versions:** {{ report.date }}, GeneFoundry router {{ report.router }}. The ranking tool and local model runs used {{ report.router_followup }}.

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
