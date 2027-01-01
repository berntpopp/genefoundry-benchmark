"""Raw Jev scores for held-out tasks and agent-written queries, so any floor can be evaluated offline."""
import asyncio, json, sys
from pathlib import Path
ROOT = Path(sys.argv[1]); sys.path.insert(0, str(ROOT))
from genefoundry_router.config import RouterSettings
from genefoundry_router.devtools.discoverability import HELDOUT_TASKS, load_catalog, load_tasks
from genefoundry_router.search_expansion import expansion_texts
from genefoundry_router.search_rerank import build_reranker
from genefoundry_router.tool_search import CompactBM25SearchTransform

async def main():
    s = RouterSettings(); rr = build_reranker(s); catalog = load_catalog()
    t = CompactBM25SearchTransform(max_results=s.GF_SEARCH_MAX_RESULTS, expansions=expansion_texts(s.GF_SEARCH_EXPANSIONS), reranker=rr, rerank_pool=s.GF_SEARCH_RERANK_POOL)
    items = [{"set": "heldout", "id": x.id, "category": x.category, "style": x.style, "query": x.query, "expected": list(x.expected)} for x in load_tasks(HELDOUT_TASKS, include_negatives=True)]
    for q, (n_empty, n_ok) in json.loads(Path(sys.argv[2]).read_text()).items():
        items.append({"set": "agent", "query": q, "prod_empty": n_empty, "prod_ok": n_ok})
    gate = asyncio.Semaphore(4); out = Path(sys.argv[3]).open("w")
    async def one(it):
        async with gate:
            short = list(await t._search(catalog, it["query"], depth=max(t.served_results, t._max_results)))
            ranked = await rr.rerank(it["query"], short) if short else []
            it["bm25"] = [x.name for x in short]
            it["scores"] = None if ranked is None else {x.name: sc for x, sc in ranked}
            out.write(json.dumps(it) + "\n"); out.flush()
    await asyncio.gather(*(one(i) for i in items))
asyncio.run(main())
