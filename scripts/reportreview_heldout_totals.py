"""Held-out report-review totals from stored scores only (no transcript text is read or printed)."""

import collections
import glob
import random
import sys
from pathlib import Path

from inspect_ai.log import read_eval_log

d = sys.argv[1]
kind = {}  # planted error id -> tool-only | read-only (heldout3 key, column 6); only counts are printed
for line in (
    Path("data/skills/report-review/answer-key-heldout3.md").read_text().splitlines()
):
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) >= 6 and c[5] in ("tool-only", "read-only"):
        kind[(c[0], c[1])] = c[5]
        kind[c[1]] = c[5]
        kind[c[0]] = kind.get(c[0], c[5])
arms = collections.defaultdict(dict)
cost = collections.defaultdict(list)
for f in glob.glob(f"{d}/*.eval"):
    l = read_eval_log(f)
    key = (l.eval.task_args["split"], l.eval.metadata["condition"])
    for s in l.samples:
        sc = next(iter(s.scores.values()))
        m = sc.metadata
        arms[key][s.id] = (
            float(sc.value),
            m["planted"],
            list(m["missed"]),
            m["unplanted"],
        )
        calls = sum(
            len(x.tool_calls or []) for x in s.messages if x.role == "assistant"
        )
        toks = sum(u.total_tokens for u in s.model_usage.values())
        cost[key].append((calls, toks, bool(s.limit)))
random.seed(1)
for split in ("heldout2", "heldout3"):
    res = {}
    for (sp, cond), r in sorted(arms.items()):
        if sp != split:
            continue
        pl = sum(v[1] for v in r.values())
        mi = sum(len(v[2]) for v in r.values())
        ctrl = [v for v in r.values() if v[1] == 0]
        c = cost[(sp, cond)]
        print(
            f"{split} {cond}: reports {len(r)} planted {pl} found {pl - mi} recall {1 - mi / pl:.3f} | mean per-report score {sum(v[0] for v in r.values()) / len(r):.3f} | unplanted crit/major {sum(v[3] for v in r.values())} | clean controls passed {sum(v[0] == 1 for v in ctrl)}/{len(ctrl)} | calls {sum(x[0] for x in c) / len(c):.1f} tokens {sum(x[1] for x in c) / len(c) / 1000:.0f}k at-limit {sum(x[2] for x in c)}"
        )
        if split == "heldout3" and kind:
            tot = collections.Counter(
                v for k, v in kind.items() if isinstance(k, tuple)
            )
            missk = collections.Counter()
            for rid, v in r.items():
                for pid in v[2]:
                    missk[kind.get((rid, pid)) or kind.get(pid) or "?"] += 1
            print("     by kind planted", dict(tot), "missed", dict(missk))
        res[cond] = r
    a, b = res.get("genefoundry_skill_frozen"), res.get("genefoundry")
    if a and b:
        ids = sorted(set(a) & set(b))
        diff = [a[i][0] - b[i][0] for i in ids]
        boots = sorted(
            sum(random.choices(diff, k=len(diff))) / len(diff) for _ in range(10000)
        )
        print(
            f"   paired skill minus none, per-report score: n={len(ids)} {sum(diff) / len(diff):+.3f} [{boots[249]:+.3f}, {boots[9749]:+.3f}] better {sum(x > 0 for x in diff)} worse {sum(x < 0 for x in diff)} same {sum(x == 0 for x in diff)}"
        )
