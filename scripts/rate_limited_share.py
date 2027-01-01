"""Share of samples with a rate-limit or upstream-unavailable tool error, per eval log (counts only)."""

import glob
import re
import sys

from inspect_ai.log import read_eval_log

for f in sorted(glob.glob(f"{sys.argv[1]}/**/*.eval", recursive=True)):
    log = read_eval_log(f)
    if not log.samples or "genefoundry" not in log.eval.task:
        continue
    hit = sum(
        any(
            m.role == "tool"
            and m.error
            and re.search("rate_limited|upstream_unavailable", m.error.message)
            for m in s.messages
        )
        for s in log.samples
    )
    print(
        f.split("/")[1],
        f.split("/")[2],
        log.eval.task,
        f"n={len(log.samples)} rate_limited={hit / len(log.samples):.2f}",
    )
