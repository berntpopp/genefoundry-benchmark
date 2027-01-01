"""Hosted rerankers / LLM judges via OpenRouter on the saved shortlists. hosted.py MODEL KIND OUT.json
KIND: rerank (/rerank endpoint, per-candidate score) | choice (chat: pick one tool number or 0 for none)."""
import asyncio, json, os, re, sys, time
import httpx
model, kind, out = sys.argv[1:4]
rows = [json.loads(l) for l in open("sweep.jsonl")]
raw = json.load(open("catalog.json")); tools = raw if isinstance(raw, list) else raw["tools"]
doc = {t["name"]: f'{t["name"]}: ' + " ".join((t.get("description") or "").split())[:300] for t in tools}
H = {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]}
SYS = ("You route a user request to one tool. Reply with ONLY the number of the single tool that can directly "
       "fulfil the request, or 0 if none of the tools can.")
async def main():
    gate = asyncio.Semaphore(8); lat = []; res = []
    async with httpx.AsyncClient(timeout=60, headers=H) as c:
        async def one(r):
            names = [n for n in r["bm25"] if n in doc]; rec = {k: r.get(k) for k in ("set", "query", "expected", "prod_empty", "prod_ok")}
            if not names: rec["scores"] = {}; res.append(rec); return
            async with gate:
                for attempt in range(4):
                    try:
                        t = time.perf_counter()
                        if kind == "rerank":
                            j = (await c.post("https://openrouter.ai/api/v1/rerank", json={"model": model, "query": r["query"], "documents": [doc[n] for n in names]})).json()
                            rec["scores"] = {names[x["index"]]: x["relevance_score"] for x in j["results"]}
                        else:
                            listing = "\n".join(f"{i+1}. {doc[n]}" for i, n in enumerate(names))
                            j = (await c.post("https://openrouter.ai/api/v1/chat/completions", json={"model": model, "temperature": 0, "max_tokens": 8, "messages": [{"role": "system", "content": SYS}, {"role": "user", "content": f"Request: {r['query']}\n\nTools:\n{listing}"}]})).json()
                            m = re.search(r"\d+", j["choices"][0]["message"]["content"] or "")
                            k = int(m.group()) if m else -1
                            rec["choice"] = names[k - 1] if 1 <= k <= len(names) else None; rec["raw"] = k
                        lat.append((time.perf_counter() - t) * 1000); break
                    except Exception as e:
                        rec["error"] = str(e)[:120]; await asyncio.sleep(2 * (attempt + 1))
            res.append(rec)
        await asyncio.gather(*(one(r) for r in rows))
    lat.sort()
    json.dump({"model": model + " (hosted)", "cpu_ms_p50": None, "api_ms_p50": lat[len(lat) // 2] if lat else None, "rows": res}, open(out, "w"))
    print(model, "done", len(res), "api p50 ms", round(lat[len(lat) // 2]) if lat else None, "failed", sum("scores" not in r and "choice" not in r for r in res))
asyncio.run(main())
