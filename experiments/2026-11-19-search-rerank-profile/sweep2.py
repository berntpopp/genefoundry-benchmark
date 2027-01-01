"""As rerank_sweep.py, with optional description patches (JSON name->description) and latency."""
import asyncio, json, sys, time
from pathlib import Path
ROOT = Path(sys.argv[1]); sys.path.insert(0, str(ROOT))
from genefoundry_router.config import RouterSettings
from genefoundry_router.devtools.discoverability import load_catalog
from genefoundry_router.search_expansion import expansion_texts
from genefoundry_router.search_rerank import build_reranker
from genefoundry_router.tool_search import CompactBM25SearchTransform
async def main():
    s = RouterSettings(); rr = build_reranker(s); catalog = load_catalog()
    patch = json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) > 4 else {}
    catalog = [t.model_copy(update={"description": patch[t.name]}) if t.name in patch else t for t in catalog]
    t = CompactBM25SearchTransform(max_results=s.GF_SEARCH_MAX_RESULTS, expansions=expansion_texts(s.GF_SEARCH_EXPANSIONS), reranker=rr, rerank_pool=s.GF_SEARCH_RERANK_POOL)
    items = [json.loads(l) for l in open(sys.argv[2])]
    gate = asyncio.Semaphore(4); out = open(sys.argv[3], "w")
    async def one(it):
        async with gate:
            short = list(await t._search(catalog, it["query"], depth=max(t.served_results, t._max_results)))
            t0 = time.perf_counter(); ranked = await rr.rerank(it["query"], short) if short else []
            rec = {k: it.get(k) for k in ("set", "query", "expected", "prod_empty", "prod_ok")}
            rec |= {"bm25": [x.name for x in short], "scores": None if ranked is None else {x.name: sc for x, sc in ranked}, "ms": (time.perf_counter() - t0) * 1000}
            out.write(json.dumps(rec) + "\n"); out.flush()
    await asyncio.gather(*(one(i) for i in items))
asyncio.run(main())
