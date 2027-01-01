"""Statistics fixed by the W4 protocols (docs/prereg/): one estimand, bootstrap only.

Input everywhere is ``Scores``: item id -> the item's mean score over passes, one dict per
(arm, model). Arm labels are kept as given (``closed_book``, ``genefoundry``,
``competitor_<name>``), so two comparator servers never share a label.
"""

import math
import random
from collections.abc import Callable, Mapping, Sequence
from statistics import mean, stdev
from typing import Any

Scores = Mapping[str, float]
Panel = Mapping[str, Mapping[str, Scores]]  # arm -> model -> scores

SEED = 20261126
DRAWS = 10_000


def _resampler(
    items: Sequence[str], clusters: Mapping[str, str] | None, seed: int
) -> Callable[[], list[str]]:
    """Draw items with replacement, or whole clusters (all their items) with replacement."""
    rng = random.Random(seed)
    if clusters is None:
        return lambda: rng.choices(items, k=len(items))
    groups: dict[str, list[str]] = {}
    for item in items:
        groups.setdefault(clusters[item], []).append(item)
    blocks = [groups[k] for k in sorted(groups)]

    def draw() -> list[str]:
        return [i for block in rng.choices(blocks, k=len(blocks)) for i in block]

    return draw


def _interval(draws: list[float], level: float) -> tuple[float, float]:
    draws = sorted(draws)
    tail = (1 - level) / 2
    return draws[int(tail * len(draws))], draws[math.ceil((1 - tail) * len(draws)) - 1]


def bootstrap_diff(
    a: Scores,
    b: Scores,
    clusters: Mapping[str, str] | None = None,
    *,
    level: float = 0.95,
    draws: int = DRAWS,
    seed: int = SEED,
) -> dict[str, float]:
    """b minus a, paired on shared items: mean difference, percentile interval, two-sided p.

    With ``clusters`` (item -> gene or report), whole clusters are resampled.
    """
    items = sorted(set(a) & set(b))
    if not items:
        raise ValueError("no shared items")
    diff = {i: b[i] - a[i] for i in items}
    draw = _resampler(items, clusters, seed)
    boot = [mean(diff[i] for i in draw()) for _ in range(draws)]
    lo, hi = _interval(boot, level)
    p = min(1.0, 2 * min(sum(d <= 0 for d in boot), sum(d >= 0 for d in boot)) / draws)
    return {
        "n_items": len(items),
        "n_clusters": len({clusters[i] for i in items}) if clusters else len(items),
        "a": mean(a[i] for i in items),
        "b": mean(b[i] for i in items),
        "delta": mean(diff.values()),
        "lo": lo,
        "hi": hi,
        "p": p,
    }


def ratio_diff(
    a: Mapping[str, tuple[float, float]],
    b: Mapping[str, tuple[float, float]],
    *,
    level: float = 0.95,
    draws: int = DRAWS,
    seed: int = SEED,
) -> dict[str, float]:
    """Cluster ratio estimator, b minus a: per cluster (report) a (numerator, denominator),
    e.g. (errors found, errors planted). Each draw resamples clusters and recomputes
    sum(num) / sum(den) per arm (micro ratio). A draw whose denominator is 0 is redrawn.
    """
    keys = sorted(set(a) & set(b))
    if not keys or sum(a[k][1] for k in keys) == 0:
        raise ValueError("no shared clusters with a positive denominator")

    def ratio(x: Mapping[str, tuple[float, float]], ks: Sequence[str]) -> float:
        return sum(x[k][0] for k in ks) / sum(x[k][1] for k in ks)

    rng = random.Random(seed)
    boot: list[float] = []
    while len(boot) < draws:
        ks = rng.choices(keys, k=len(keys))
        if sum(a[k][1] for k in ks) and sum(b[k][1] for k in ks):
            boot.append(ratio(b, ks) - ratio(a, ks))
    lo, hi = _interval(boot, level)
    return {
        "n_clusters": len(keys),
        "a": ratio(a, keys),
        "b": ratio(b, keys),
        "delta": ratio(b, keys) - ratio(a, keys),
        "lo": lo,
        "hi": hi,
    }


def tost(
    a: Scores,
    b: Scores,
    margin: float,
    clusters: Mapping[str, str] | None = None,
    **kw: int,
) -> dict[str, float | bool]:
    """Equivalence at alpha 0.05: the 90% interval of b minus a lies inside +/- margin."""
    out: dict[str, float | bool] = dict(
        bootstrap_diff(a, b, clusters, level=0.90, **kw)
    )
    out["margin"] = margin
    out["equivalent"] = -margin < out["lo"] and out["hi"] < margin
    return out


def every_model(results: Sequence[Mapping[str, float]]) -> bool:
    """The W4 decision rule: the interval excludes zero, in the positive direction, for every model."""
    return bool(results) and all(r["lo"] > 0 for r in results)


def _logit(p: float, n: int) -> float:
    p = (p * n + 0.5) / (n + 1)  # keeps 0 and 1 finite
    return math.log(p / (1 - p))


def _spread(values: list[float]) -> tuple[float, float]:
    return stdev(values), max(values) - min(values)


def _arm_mean(
    panel: Panel, arm: str, models: Sequence[str], items: Sequence[str]
) -> float:
    return mean(mean(panel[arm][m][i] for i in items) for m in models)


def best_comparator(
    panel: Panel,
    comparators: Sequence[str],
    models: Sequence[str] | None = None,
    items: Sequence[str] | None = None,
) -> str:
    """The comparator with the highest mean accuracy over models (ties: first in name order).

    With ``items`` it is chosen on those items only, which is how every bootstrap draw
    re-selects it.
    """

    def score(arm: str) -> float:
        ms = models if models is not None else sorted(panel[arm])
        its = (
            items
            if items is not None
            else sorted(set.intersection(*(set(panel[arm][m]) for m in ms)))
        )
        return _arm_mean(panel, arm, ms, its)

    return max(sorted(comparators), key=score)


def above_floor(panel: Panel, arms: Sequence[str], floor: float = 0.10) -> list[str]:
    """Arms whose mean accuracy exceeds ``floor`` for at least one model (the floor rule)."""
    return [a for a in arms if any(mean(s.values()) > floor for s in panel[a].values())]


def _shared(panel: Panel, arms: Sequence[str]) -> tuple[list[str], list[str]]:
    models = sorted(set.intersection(*(set(panel[a]) for a in arms)))
    if len(models) < 2:
        raise ValueError("convergence needs at least two models in every arm")
    items = sorted(set.intersection(*(set(panel[a][m]) for a in arms for m in models)))
    return models, items


_Stat = Callable[[list[str]], tuple[float, float, float, float]]


def _sd_contrast(
    panel: Panel, arm: str, refs: Sequence[str], models: list[str], logit: bool
) -> _Stat:
    """Spread under ``arm`` and under the best of ``refs`` on the same items."""

    def spread(a: str, items: list[str]) -> tuple[float, float]:
        means = [mean(panel[a][m][i] for i in items) for m in models]
        if logit:
            means = [_logit(p, len(items)) for p in means]
        return _spread(means)

    def stat(items: list[str]) -> tuple[float, float, float, float]:
        ref = refs[0] if len(refs) == 1 else best_comparator(panel, refs, models, items)
        return (
            *spread(arm, items),
            *spread(ref, items),
        )  # sd_arm, range_arm, sd_ref, range_ref

    return stat


def _as_list(ref: str | Sequence[str]) -> list[str]:
    return [ref] if isinstance(ref, str) else list(ref)


def convergence(
    panel: Panel,
    arm: str,
    ref: str | Sequence[str],
    clusters: Mapping[str, str] | None = None,
    *,
    logit: bool = False,
    draws: int = DRAWS,
    seed: int = SEED,
) -> dict[str, Any]:
    """Between-model SD and range of accuracy under ``arm`` minus the same under ``ref``.

    ``ref`` is one arm, or a list of comparator arms: then the best of them is re-selected
    inside every bootstrap draw (and on the full data for the point estimate). Paired: every
    draw resamples the same items for every model and both arms. Negative = the models agree
    more under ``arm``. Logit scale: Haldane-Anscombe (k + 0.5) / (n + 1), finite at 0 and 1.
    """
    refs = _as_list(ref)
    models, items = _shared(panel, [arm, *refs])
    stat = _sd_contrast(panel, arm, refs, models, logit)
    draw = _resampler(items, clusters, seed)
    sd_d, rg_d = [], []
    for _ in range(draws):
        s_a, r_a, s_r, r_r = stat(draw())
        sd_d.append(s_a - s_r)
        rg_d.append(r_a - r_r)
    s_a, r_a, s_r, r_r = stat(items)
    sd_lo, sd_hi = _interval(sd_d, 0.95)
    rg_lo, rg_hi = _interval(rg_d, 0.95)
    return {
        "models": len(models),
        "n_items": len(items),
        "ref": refs[0]
        if len(refs) == 1
        else best_comparator(panel, refs, models, items),
        "sd_arm": s_a,
        "sd_ref": s_r,
        "sd_diff": s_a - s_r,
        "sd_lo": sd_lo,
        "sd_hi": sd_hi,
        "range_arm": r_a,
        "range_ref": r_r,
        "range_diff": r_a - r_r,
        "range_lo": rg_lo,
        "range_hi": rg_hi,
    }


def pooled_convergence(
    streams: Sequence[tuple[Panel, str, str | Sequence[str]]],
    *,
    draws: int = DRAWS,
    seed: int = SEED,
) -> dict[str, float]:
    """Headline test: mean over streams of (SD under arm minus SD under the best ref).

    Items are resampled within each stream (stratified bootstrap); equal stream weights; the
    best comparator is re-selected per stream inside every draw.
    """
    parts = []
    for k, (panel, arm, ref) in enumerate(streams):
        refs = _as_list(ref)
        models, items = _shared(panel, [arm, *refs])
        stat = _sd_contrast(panel, arm, refs, models, logit=False)
        parts.append((stat, items, _resampler(items, None, seed + k)))
    boot = []
    for _ in range(draws):
        vals = [stat(d()) for stat, _, d in parts]
        boot.append(mean(v[0] - v[2] for v in vals))
    point = mean(v[0] - v[2] for v in (stat(items) for stat, items, _ in parts))
    lo, hi = _interval(boot, 0.95)
    return {"streams": len(streams), "sd_diff": point, "lo": lo, "hi": hi}


def dated_memory(
    pairs: Sequence[tuple[str, str, str]],
    answers: Mapping[str, Sequence[str]],
    clusters: Mapping[str, str] | None = None,
    **kw: int,
) -> dict[str, float]:
    """W4-3 H2. ``pairs``: (changed item, matched unchanged item, old class of the changed item);
    the unchanged item's class equals the changed item's new class. ``answers``: item -> the
    closed-book class answered in each pass.

    Per pair: share of passes answering the old class on the changed item minus the same share
    on its unchanged partner. A dated-memory oracle scores +1, a current oracle and any fixed
    class prior score 0. ``clusters`` maps the pair's changed item to its gene.
    """

    def share(item: str, cls: str) -> float:
        return mean(float(a == cls) for a in answers[item])

    changed = {c: share(c, old) for c, _, old in pairs}
    partner = {c: share(u, old) for c, u, old in pairs}
    return bootstrap_diff(partner, changed, clusters, **kw)


def flip_rate(pass1: Scores, pass2: Scores) -> float:
    """Share of shared items whose 0/1 outcome (cut at 0.5) differs between two passes."""
    items = sorted(set(pass1) & set(pass2))
    if not items:
        raise ValueError("no shared items")
    return mean(float((pass1[i] >= 0.5) != (pass2[i] >= 0.5)) for i in items)


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Cohen's kappa of two raters' labels on the same items (1.0 if chance agreement is 1)."""
    if len(a) != len(b) or not a:
        raise ValueError("kappa needs two equal-length, non-empty label lists")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / n
    labels = set(a) | set(b)
    chance = sum((a.count(k) / n) * (b.count(k) / n) for k in labels)
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)
