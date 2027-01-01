"""Score the saved BM25 shortlists with local rerankers. Usage: bake.py MODEL_ID KIND OUT.json
KIND: ce (sentence-transformers CrossEncoder) | qwen (Qwen3-Reranker yes/no logits)."""
import json, sys, time
import torch
model_id, kind, out = sys.argv[1:4]
rows = [json.loads(l) for l in open("sweep.jsonl")]
raw = json.load(open("catalog.json")); tools = raw if isinstance(raw, list) else raw["tools"]
# same candidate text the router sends to Jev: name + first 300 chars of the description
doc = {t["name"]: f'{t["name"]}: ' + " ".join((t.get("description") or "").split())[:300] for t in tools}
INSTRUCT = "Given a user request, judge whether this tool can directly fulfil the request."

def make(device):
    if kind == "ce":
        from sentence_transformers import CrossEncoder
        m = CrossEncoder(model_id, device=device, trust_remote_code=True)
        return lambda q, ds: [float(x) for x in m.predict([(q, d) for d in ds], batch_size=32, show_progress_bar=False)]
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_id, padding_side="left")
    m = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.float16 if device == "cuda" else torch.float32).to(device).eval()
    yes, no = tok.convert_tokens_to_ids("yes"), tok.convert_tokens_to_ids("no")
    pre = '<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n'
    suf = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    def score(q, ds):
        texts = [f"{pre}<Instruct>: {INSTRUCT}\n<Query>: {q}\n<Document>: {d}{suf}" for d in ds]
        enc = tok(texts, padding=True, truncation=True, max_length=512, return_tensors="pt").to(device)
        with torch.no_grad():
            logits = m(**enc).logits[:, -1, :]
        return [float(x) for x in torch.softmax(logits[:, [no, yes]].float(), dim=1)[:, 1]]
    return score

dev = "cuda" if torch.cuda.is_available() else "cpu"
score = make(dev)
res = []
for r in rows:
    names = [n for n in r["bm25"] if n in doc]
    s = score(r["query"], [doc[n] for n in names]) if names else []
    res.append({k: r.get(k) for k in ("set", "query", "expected", "prod_empty", "prod_ok")} | {"scores": dict(zip(names, s))})
# CPU latency: 30 full searches of up to 20 candidates
del score; torch.cuda.empty_cache()
torch.set_num_threads(4)  # a small VPS
cpu = make("cpu"); lat = []
for r in rows[:32]:
    names = [n for n in r["bm25"] if n in doc]
    t = time.perf_counter(); cpu(r["query"], [doc[n] for n in names]); lat.append((time.perf_counter() - t) * 1000)
lat = sorted(lat[2:])
json.dump({"model": model_id, "cpu_ms_p50": lat[len(lat) // 2], "cpu_ms_p95": lat[int(len(lat) * 0.95) - 1], "rows": res}, open(out, "w"))
print(model_id, "done; cpu p50 ms", round(lat[len(lat) // 2]), "gpu rows", len(res))
