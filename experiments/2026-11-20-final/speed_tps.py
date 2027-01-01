"""Generation speed per arm: output tokens per second over model calls only (tool time excluded).

Sums output tokens and working time of every model event in the given Inspect logs, per
task (suite-arm). Totals only; no message content is read.

Usage: python experiments/2026-11-20-final/speed_tps.py LOG_DIR [LOG_DIR ...]
"""

import sys
from collections import defaultdict
from pathlib import Path

from inspect_ai.log import read_eval_log


def main() -> None:
    tok: dict[str, float] = defaultdict(float)
    sec: dict[str, float] = defaultdict(float)
    for d in sys.argv[1:]:
        for f in sorted(Path(d).glob("*.eval")):
            log = read_eval_log(str(f))
            for s in log.samples or []:
                for e in s.events:
                    if e.event == "model" and e.output.usage and e.working_time:
                        tok[log.eval.task] += e.output.usage.output_tokens
                        sec[log.eval.task] += e.working_time
    for t in sorted(tok):
        print(f"{t}\t{tok[t] / sec[t]:.1f}")


if __name__ == "__main__":
    main()
