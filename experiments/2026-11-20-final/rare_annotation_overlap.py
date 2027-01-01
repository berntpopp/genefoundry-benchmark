"""Dev items only: how much of each patient's HPO set is in the gold gene's HPO annotations?"""
import csv, re, sys, statistics as st, collections
from gfbench.datasets import load_rare_samples
S=sys.argv[1]
ens={}
for r in csv.DictReader(open(f"{S}/hgnc.txt"),delimiter="\t"):
    if r["ensembl_gene_id"]: ens[r["ensembl_gene_id"]]=r["symbol"]
ann=collections.defaultdict(set)
for r in csv.DictReader(open(f"{S}/g2p.txt"),delimiter="\t"): ann[r["gene_symbol"]].add(r["hpo_id"])
par=collections.defaultdict(set); cur=None
for line in open(f"{S}/hp.obo"):
    if line.startswith("id: HP:"): cur=line[4:].strip()
    elif line.startswith("is_a: HP:") and cur: par[cur].add(line[6:16])
    elif line.startswith("[Typedef]"): cur=None
def anc(t,seen=None):
    seen=seen or set()
    for p in par[t]:
        if p not in seen: seen.add(p); anc(p,seen)
    return seen
def closure(ts): return set().union(*[{t}|anc(t) for t in ts]) if ts else set()
exact=[];sem=[];rank=[];n_terms=[];unmapped=0
for s in load_rare_samples("dev"):
    pt=set(re.findall(r"HP:\d{7}",s.input.split("Candidate genes:")[0]))
    cands=re.findall(r"ENSG\d{11}",s.input.split("Candidate genes:")[1]); gold=s.target[0] if isinstance(s.target,list) else s.target
    def score(g):
        a=ann.get(ens.get(g,""),set()); ac=closure(a)
        return len(pt&a)/len(pt), sum(1 for t in pt if t in ac)/len(pt)  # exact; patient term is an annotated term or ancestor of one
    if ens.get(gold) not in ann: unmapped+=1
    e,m=score(gold); exact.append(e); sem.append(m); n_terms.append(len(pt))
    sc=sorted(((score(g)[1],g) for g in cands),reverse=True); rank.append([g for _,g in sc].index(gold)+1)
    print(s.id[-3:],f"terms={len(pt):2d} exact={e:.2f} subsumed={m:.2f} gold_rank_by_overlap={rank[-1]}/{len(cands)}")
print("cases",len(exact),"gold without HPO annotations",unmapped)
print("median terms",st.median(n_terms),"exact overlap mean",round(st.mean(exact),2),"median",round(st.median(exact),2),"cases with exact=1.0:",sum(e==1 for e in exact))
print("subsumed overlap mean",round(st.mean(sem),2),"cases =1.0:",sum(m==1 for m in sem))
print("gold ranked 1 by plain overlap:",sum(r==1 for r in rank),"of",len(rank))
