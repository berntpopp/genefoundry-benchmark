"""Rescore full-text queries after rewriting one tool description; nothing else changes."""
import asyncio, json, re, sys
from pathlib import Path
ROOT = Path(sys.argv[1]); sys.path.insert(0, str(ROOT))
from genefoundry_router.config import RouterSettings
from genefoundry_router.devtools.discoverability import load_catalog
from genefoundry_router.search_rerank import build_reranker
T = "pubtator_get_publication_passages"
NEW = ("Return citable passages of a publication by PMID: title, abstract and, for open-access "
       "articles in PubMed Central (PMC), the full text by section: introduction, methods, results, "
       "discussion, figure captions, tables and references. Use it to read an article's full text, "
       "its figures or its tables. Convert a PMCID or DOI to a PMID first with convert_article_ids.")
async def main():
    rr = build_reranker(RouterSettings()); cat = {t.name: t for t in load_catalog()}
    new_tool = cat[T].model_copy(update={"description": NEW})
    rows = [json.loads(l) for l in open(sys.argv[2])]
    rows = [x for x in rows if x["set"] == "agent" and T in x["bm25"] and re.search(r"pmc|full.?text|figure|table|europe ?pmc|caption|supplement", x["query"].lower())]
    gate = asyncio.Semaphore(4); out = []
    async def one(x):
        async with gate:
            tools = [new_tool if n == T else cat[n] for n in x["bm25"]]
            ranked = await rr.rerank(x["query"], tools)
            sc = {t.name: s for t, s in ranked}
            out.append({"query": x["query"], "old": x["scores"][T], "new": sc[T], "old_max": max(x["scores"].values()), "new_top": max(sc, key=sc.get), "new_max": max(sc.values())})
    await asyncio.gather(*(one(x) for x in rows))
    Path(sys.argv[3]).write_text(json.dumps(out))
asyncio.run(main())
