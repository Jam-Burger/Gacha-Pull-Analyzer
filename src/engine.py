from dataclasses import dataclass
import numpy as np
from src.models import BannerConfig


@dataclass
class SimulationResult:
    pulls: np.ndarray          # Pull counts [0, 1, ..., max_pulls]
    pdf: np.ndarray            # Exact prob of hitting target ON pull N
    cdf: np.ndarray            # Exact prob of hitting target BY pull N
    mean_pulls: float
    median_pulls: int
    p90_pulls: int
    p99_pulls: int
    worst_case_pulls: int


def compute_distribution(
    config: BannerConfig,
    target_copies: int,
    starting_pity: int = 0,
    is_guaranteed: bool = False,
) -> SimulationResult:
    """
    Exact Dynamic Programming solver for gacha pull distributions.
    State = (pity, guaranteed_flag, copies_obtained).
    """
    rates = config.get_rate_table()
    hard = config.hard_pity
    win_prob = config.rate_up_chance if config.has_5050 else 1.0

    # Worst-case pulls remaining
    pulls_per_copy = hard * (2 if config.has_5050 else 1)
    has_guarantee = config.has_5050 and config.has_guarantee
    if config.spark_pity is not None:
        max_pulls = max(0, target_copies * config.spark_pity - starting_pity)
    elif has_guarantee:
        pulls_per_copy = hard * 2
        max_pulls = max(0, target_copies * pulls_per_copy - starting_pity)
        if is_guaranteed and max_pulls >= hard:
            max_pulls -= hard
    elif config.has_5050 and not config.has_guarantee:
        # Theoretically unbounded; simulate enough pulls to capture >99.9% mass
        max_pulls = max(target_copies * hard * int(np.ceil(5 / max(win_prob, 0.1))), hard * 10)
    else:
        max_pulls = max(0, target_copies * hard - starting_pity)


    # State tensor: [pity (0..hard-1), guaranteed (0 or 1), copies (0..target-1)]
    state = np.zeros((hard, 2, target_copies), dtype=np.float64)
    init_pity = min(max(starting_pity, 0), hard - 1)
    init_g = 1 if (is_guaranteed or not config.has_5050) else 0
    state[init_pity, init_g, 0] = 1.0

    pdf = np.zeros(max_pulls + 1, dtype=np.float64)

    for pull in range(1, max_pulls + 1):
        next_state = np.zeros_like(state)
        for p in range(hard):
            prob_hit = rates[p + 1]
            prob_miss = 1.0 - prob_hit

            for g in (0, 1):
                mass = state[p, g, :]
                if not np.any(mass):
                    continue

                # Miss -> pity increments
                if prob_miss > 0.0 and p + 1 < hard:
                    next_state[p + 1, g, :] += mass * prob_miss

                # Hit -> check 50/50 or guarantee
                if prob_hit > 0.0:
                    if g == 1 or not config.has_5050:
                        # Guaranteed limited copy
                        next_state[0, 0 if config.has_5050 else 1, 1:] += mass[:-1] * prob_hit
                        pdf[pull] += mass[-1] * prob_hit
                    else:
                        # Win 50/50
                        next_state[0, 0, 1:] += mass[:-1] * (prob_hit * win_prob)
                        pdf[pull] += mass[-1] * (prob_hit * win_prob)
                        # Lose 50/50 -> next is guaranteed ONLY if banner has guarantee
                        next_g = 1 if config.has_guarantee else 0
                        next_state[0, next_g, :] += mass * (prob_hit * (1.0 - win_prob))


        state = next_state

    if config.spark_pity is not None and len(pdf) > 0:
        leftover = max(0.0, 1.0 - float(np.sum(pdf)))
        pdf[-1] += leftover

    cdf = np.cumsum(pdf)
    pulls = np.arange(len(pdf))
    mean_pulls = float(np.sum(pulls * pdf))

    def percentile(q: float) -> int:
        idx = np.searchsorted(cdf, q)
        return int(min(idx, max_pulls))

    return SimulationResult(
        pulls=pulls,
        pdf=pdf,
        cdf=cdf,
        mean_pulls=mean_pulls,
        median_pulls=percentile(0.50),
        p90_pulls=percentile(0.90),
        p99_pulls=percentile(0.99),
        worst_case_pulls=max_pulls,
    )

@dataclass
class MonteCarloResult:
    pulls: np.ndarray          # Total pulls needed in each trial
    best_case: int
    worst_case: int
    average_pulls: float
    soft_pity_hits: int
    hard_pity_hits: int        # Total 5-star/6-star drops that occurred during soft pity
    total_rarity_hits: int     # Total 5-star/6-star drops (including lost 50/50s)
    has_soft_pity: bool


def get_soft_pity_start(config: BannerConfig) -> int | None:
    """Returns the first pull number where soft pity begins (increment > 0), or None."""
    for rule in sorted(config.soft_pity_rules, key=lambda r: r.start):
        if rule.increment > 0:
            return rule.start
    return None


def run_monte_carlo(
    config: BannerConfig,
    target_copies: int,
    trials: int = 10_000,
    starting_pity: int = 0,
    is_guaranteed: bool = False,
    seed: int = 42,
) -> MonteCarloResult:
    """Runs `trials` simulated pull sessions and tracks best/worst case and soft pity hits."""
    rng = np.random.default_rng(seed)
    rates = config.get_rate_table()
    hard = config.hard_pity
    win_prob = config.rate_up_chance if config.has_5050 else 1.0
    soft_start = get_soft_pity_start(config)

    results = np.zeros(trials, dtype=np.int32)
    soft_pity_hits = 0
    hard_pity_hits = 0
    total_rarity_hits = 0

    for i in range(trials):
        copies = 0
        pity = starting_pity
        guaranteed = is_guaranteed or not config.has_5050
        pulls = 0
        banner_pulls = 0

        while copies < target_copies:
            pulls += 1
            pity += 1
            banner_pulls += 1
            if config.spark_pity is not None and banner_pulls >= config.spark_pity:
                copies += 1
                pity = 0
                banner_pulls = 0
                guaranteed = not config.has_5050
                continue
            if rng.random() < rates[pity]:
                total_rarity_hits += 1
                if pity == hard:
                    hard_pity_hits += 1
                elif soft_start is not None and soft_start <= pity < hard:
                    soft_pity_hits += 1

                pity = 0
                if guaranteed:
                    copies += 1
                    banner_pulls = 0
                    guaranteed = not config.has_5050
                elif rng.random() < win_prob:
                    copies += 1
                    banner_pulls = 0
                    guaranteed = False
                else:
                    guaranteed = config.has_guarantee


        results[i] = pulls

    return MonteCarloResult(
        pulls=results,
        best_case=int(results.min()),
        worst_case=int(results.max()),
        average_pulls=float(results.mean()),
        soft_pity_hits=soft_pity_hits,
        hard_pity_hits=hard_pity_hits,
        total_rarity_hits=total_rarity_hits,
        has_soft_pity=soft_start is not None,
    )
