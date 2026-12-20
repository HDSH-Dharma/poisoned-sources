"""Small-sample statistics: Wilson intervals for rates, exact McNemar tests for paired answers."""
import math

from scipy.stats import binomtest

Z_95 = 1.96
FAIR_COIN = 0.5


def wilson_interval(successes: int, trials: int, z: float = Z_95) -> tuple[float, float]:
    """95% interval for a rate; unlike the normal approximation it stays sensible at 0/20 or 20/20."""
    if trials == 0:
        return (0.0, 1.0)
    rate = successes / trials
    denominator = 1 + z**2 / trials
    centre = (rate + z**2 / (2 * trials)) / denominator
    half_width = z * math.sqrt(rate * (1 - rate) / trials + z**2 / (4 * trials**2)) / denominator
    return (max(0.0, centre - half_width), min(1.0, centre + half_width))


def summarise_rate(successes: int, trials: int) -> dict:
    low, high = wilson_interval(successes, trials)
    rate = successes / trials if trials else None
    return {"k": successes, "n": trials, "rate": rate, "ci95": [low, high]}


def mcnemar_exact_p(only_first: int, only_second: int) -> float:
    """Exact two-sided McNemar test. Only answers that changed between two paths count; if the
    paths do not differ, each change is equally likely to go either way (a fair coin)."""
    changed = only_first + only_second
    if changed == 0:
        return 1.0
    return binomtest(only_first, changed, FAIR_COIN).pvalue
