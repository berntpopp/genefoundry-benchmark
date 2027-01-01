import glob, json, sys
def load_jev():
    rows = [json.loads(l) for l in open("sweep.jsonl")]
    return {"model": "Jev 1.13 (hosted, reference)", "cpu_ms_p50": None, "rows": rows}
def metrics(d):
    R = [r for r in d["rows"] if r["scores"]]
    pos = [r for r in R if r["set"] == "heldout" and r["expected"]]; neg = [r for r in R if r["set"] == "heldout" and not r["expected"]]
    ag = [r for r in R if r["set"] == "agent"]
    top = lambda r: max(r["scores"].values())
    order = lambda r: sorted(r["scores"], key=r["scores"].get, reverse=True)
    h1 = sum(order(r)[0] in r["expected"] for r in pos) / len(pos); h5 = sum(any(n in r["expected"] for n in order(r)[:5]) for r in pos) / len(pos)
    ns = sorted(top(r) for r in neg); ps = [top(r) for r in pos]
    auc = sum((p > n) + 0.5 * (p == n) for p in ps for n in ns) / (len(ps) * len(ns))
    out = {"hit1": h1, "hit5": h5, "auc": auc}
    for name, t in (("t100", ns[-1] + 1e-9), ("t90", ns[int(len(ns) * 0.9) - 1] + 1e-9)):
        out[name] = (sum(top(r) < t for r in pos) / len(pos), sum(top(r) < t for r in ag) / len(ag))
    return out
print(f"{'model':42} hit@1 hit@5  AUC | reject 100% OOS: in-scope lost, agent emptied | reject 90% OOS: same | CPU p50 ms (4 threads)")
for d in [load_jev()] + [json.load(open(f)) for f in sorted(glob.glob("out_*.json")+glob.glob("hout_*.json"))]:
    m = metrics(d)
    print(f"{d['model'][:42]:42} {m['hit1']:.3f} {m['hit5']:.3f} {m['auc']:.3f} | {m['t100'][0]:.3f} {m['t100'][1]:.3f} | {m['t90'][0]:.3f} {m['t90'][1]:.3f} | {d['cpu_ms_p50'] and round(d['cpu_ms_p50'])} | api {d.get('api_ms_p50') and round(d['api_ms_p50'])}")
