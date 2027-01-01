genefoundry is a META-ROUTER (a gateway), not a data server. It federates the GeneFoundry "-link" fleet — 30 domain backends (autopvs1, cbioportal, civic, clingen, clinpgx, clinvar, gencc, genereviews, gnomad, gtex, hgnc, hpo, litvar, mavedb, metadome, mgi, mitomap, moalmanac, mondo, opentargets, orphanet, panelapp, pgscatalog, pubtator, spliceai, strchive, stringdb, ucsc, uniprot, vep) — behind ONE MCP endpoint and exposes a SEARCH SURFACE instead of listing its whole ~200-tool catalog at once. WORKFLOW SKILLS — before a multi-step job, load the matching one with `call_tool(name="skill_<name>")`: genetic-report-review (review, second-check, audit or sign), germline-variant-classification (classify a germline sequence variant), identifier-resolution-and-lookup (a question needs identifiers chained), lay-summary (explain a genetic result), literature-evidence-review (review, summarize or synthesize), phenotype-to-candidate-genes (a patient's phenotypes), somatic-variant-interpretation (a somatic variant is oncogenic).

WHAT IS LISTED vs WHAT EXISTS. Only `search_tools`, `call_tool`, and a few pinned canonical resolvers (see COMMON ENTRY POINTS) appear in the top-level tool list. Every other capability — across autopvs1, cbioportal, civic, clingen, clinpgx, clinvar, gencc, genereviews, gnomad, gtex, hgnc, hpo, litvar, mavedb, metadome, mgi, mitomap, moalmanac, mondo, opentargets, orphanet, panelapp, pgscatalog, pubtator, spliceai, strchive, stringdb, ucsc, uniprot, vep — is present and callable, but it is reached THROUGH search, not shown up front. If a capability (splicing prediction, VEP consequence, ClinVar significance, disease ontology, gene-disease curation, expression, literature, …) is absent from your client's tool list, that does NOT mean it is missing — it means you have not searched yet. Call `search_tools` before concluding a tool does not exist.

COMMON ENTRY POINTS — the front-door tool for each domain (a free-text->ID resolver and/or the primary query). These are pinned (always listed) AND callable directly without a search; start here, then `search_tools` for follow-on tools:
  - gnomad: gnomad_resolve_variant_id, gnomad_search_genes, gnomad_get_variant_frequencies, gnomad_get_gene_variants
  - gtex: gtex_get_median_expression_levels
  - hgnc: hgnc_resolve_symbol, hgnc_resolve_symbols_batch
  - mgi: mgi_get_marker_phenotypes
  - uniprot: uniprot_find_proteins
  - clingen: clingen_get_gene_validity
  - gencc: gencc_get_gene_curations
  - litvar: litvar_get_variant_literature
  - stringdb: stringdb_get_interaction_partners
  - autopvs1: autopvs1_get_variant_pvs1_data
  - spliceai: spliceai_predict_splicing
  - genereviews: genereviews_search_genereviews, genereviews_search_passages
  - pubtator: pubtator_search_literature
  - clinvar: clinvar_get_variant
  - vep: vep_annotate_variant
  - panelapp: panelapp_search_panels
  - mondo: mondo_search_diseases, mondo_resolve_disease
  - mavedb: mavedb_search_score_sets
  - hpo: hpo_search_terms, hpo_get_phenotypes_for_gene, hpo_get_genes_for_phenotype, hpo_score_genes_for_phenotypes
  - metadome: metadome_resolve_transcript, metadome_get_tolerance_landscape
  - orphanet: orphanet_search_diseases

WORKFLOW.
  1. `search_tools(query="<natural language>")` — search over the federated catalog of every backend; returns matching tool definitions (name, inputSchema, one-line `returns`) as DATA. Pass `limit` (e.g. `limit=2`) to get fewer hits and save context. Hits flagged `low_confidence` (or none) mean no clear match: rephrase in domain terms. Search ONE intent per call: a multi-part question (e.g. a disease's genes AND where those genes sit on the chromosome) needs one search per part, chained on the first result.
  2. Read a hit's `name`; a tool is always `<namespace>_<tool>` (e.g. `spliceai_predict_splicing`, `vep_annotate_variant`). A `skill_<name>` hit is a workflow skill: run its `call` (`call_tool(name="skill_<name>")`) or read its `read.uri`.
  3. `call_tool(name="<namespace>_<tool>", arguments={…})` to invoke it — each hit's `call` field is that call, ready to fill. A tool that is NOT in your client's tool list is invoked ONLY through `call_tool`: calling its name directly fails in clients that check names against the listed tools. Only the pinned entry points may be called directly.

DO NOT DEFEAT YOURSELF. `search_tools` returns data; it does not load anything into your client, and you do NOT need to re-run any client/host-side tool search to invoke a hit — just call `call_tool` next. `search_tools` and `call_tool` are always available on this server, and tools you discover persist for the rest of the session. If you ever see "Unknown tool: call_tool" (or "Unknown tool: <name>"), your client evicted it from its loaded set — re-run `search_tools` to rediscover it and continue; that is recoverable, not a router failure. Do not interleave a client-side tool-search reload between discovering a tool and calling it.

PROVENANCE & SAFETY. The router namespaces and shapes the surface but never rewrites a backend's data. Each backend keeps its own response envelope, citation contract, and disclaimers — follow the instructions of the backend whose tool you call and paste any `recommended_citation` verbatim. Research use only; not clinical decision support.