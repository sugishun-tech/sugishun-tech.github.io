"""WSPM: explicit scenario probabilities and a small fixed-horizon example.

Scores are deliberately not converted to probabilities. All example inputs
in main() are invented, not measurements of actual services.
"""

import math
import random


def _probability(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not 0 <= value <= 1
        or not math.isfinite(value)
    ):
        raise ValueError(f"{name} must be a finite number in [0, 1]")
    return float(value)


def survival_curve(conditional_exit_probabilities):
    """Return [S(0), S(1), ...] for explicitly supplied yearly exit risks.

    q[k] is conditional on no qualifying exit before year k starts.
    No independence across years is assumed. No extrapolation is performed.
    The curve concerns the FIRST qualifying exit, including any grace period
    specified by the caller's endpoint definition.
    """
    curve = [1.0]
    for index, value in enumerate(conditional_exit_probabilities, start=1):
        q = _probability(value, f"q[{index}]")
        curve.append(curve[-1] * (1.0 - q))
    return curve


def _scenario_curves(paths):
    # Each path contains conditional yearly exit risks, not survival values.
    curves = [survival_curve(path) for path in paths]
    if not curves or any(len(c) != len(curves[0]) for c in curves):
        raise ValueError("Provide at least one path; path lengths must match")
    return curves


def scenario_envelope(paths):
    """Pointwise (minimum, maximum) across specified conditional-risk paths.

    Includes time zero. This is a scenario range, NOT a credible interval
    or a statistical confidence interval.
    """
    return [(min(values), max(values)) for values in zip(*_scenario_curves(paths))]


def combine_scenarios(paths, weights):
    """Average survival curves using explicit probabilities of scenarios.

    Scenarios must be mutually exclusive and exhaustive. Weights describe
    uncertainty about the scenario at the original prediction time. Equal
    weights are not a default. Only rounding error in their sum is normalized.
    """
    curves = _scenario_curves(paths)
    weights = [_probability(w, "weight") for w in weights]
    if len(weights) != len(curves):
        raise ValueError("Provide one weight per scenario")
    total = math.fsum(weights)
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("Scenario weights must sum to 1")
    weights = [w / total for w in weights]
    return [
        min(1.0, math.fsum(w * s for w, s in zip(weights, values)))
        for values in zip(*curves)
    ]


def _positive_finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be finite and positive")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be finite and positive") from exc
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return value


def _quantile(sorted_values, probability):
    position = (len(sorted_values) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    fraction = position - lower
    return sorted_values[lower] * (1 - fraction) + sorted_values[upper] * fraction


def fixed_horizon_beta(survived, failed, alpha, beta, draws=30000, seed=20261129):
    """Beta-binomial working model for ONE fixed horizon and target population.

    All outcomes must be resolved: no first qualifying exit through H, or a
    confirmed first exit by H. Build the cohort before observing outcomes;
    do not select recent failures while omitting unresolved recent survivors.
    Outcomes are assumed conditionally iid Bernoulli(p), given a common p.
    Shared-provider shocks and repeated records can violate this assumption.

    alpha and beta are explicit prior parameters. The returned mean predicts
    one further exchangeable service. The Monte Carlo 95% credible interval
    describes the common probability p, not a single future binary outcome.
    It is conditional on the prior and model, and does not prove calibration.
    """
    for name, value in (("survived", survived), ("failed", failed)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    if isinstance(draws, bool) or not isinstance(draws, int) or draws < 2:
        raise ValueError("draws must be an integer of at least 2")
    alpha = _positive_finite(alpha, "alpha")
    beta = _positive_finite(beta, "beta")
    try:
        posterior_alpha = alpha + survived
        posterior_beta = beta + failed
    except OverflowError as exc:
        raise ValueError("Posterior parameters exceed numeric range") from exc
    if not math.isfinite(posterior_alpha + posterior_beta):
        raise ValueError("Posterior parameters exceed numeric range")
    rng = random.Random(seed)
    samples = sorted(
        rng.betavariate(posterior_alpha, posterior_beta) for _ in range(draws)
    )
    return {
        "data_status": "prior_only" if survived + failed == 0 else "counts_provided",
        "sample_size": survived + failed,
        "predictive_survival_probability": posterior_alpha
        / (posterior_alpha + posterior_beta),
        "p_credible_interval_95_mc": (
            _quantile(samples, 0.025),
            _quantile(samples, 0.975),
        ),
    }


def brier_score(probabilities, outcomes):
    """Mean squared error for resolved, same-horizon survival outcomes.

    outcome=1 means no qualifying exit through the horizon; 0 means exit.
    This function does not handle censoring or repair biased cohort selection.
    A low score alone does not establish calibration or generalizability.
    """
    probabilities = [_probability(p, "probability") for p in probabilities]
    outcomes = [_probability(y, "outcome") for y in outcomes]
    if not probabilities or len(probabilities) != len(outcomes):
        raise ValueError("Provide equally sized, nonempty predictions and outcomes")
    if any(y not in (0.0, 1.0) for y in outcomes):
        raise ValueError("Outcomes must be 0 or 1")
    return math.fsum((p - y) ** 2 for p, y in zip(probabilities, outcomes)) / len(outcomes)


def main():
    print("架空のシナリオ：以下の入力は実測値・校正済み予測ではない。")
    paths = [[q] * 10 for q in (0.02, 0.05, 0.10)]
    years = (1, 3, 5, 10)
    for q, path in zip((0.02, 0.05, 0.10), paths):
        curve = survival_curve(path)
        values = ", ".join(f"{year}年: {curve[year]:.1%}" for year in years)
        print(f"各年の条件付き終了確率 {q:.0%} -> {values}")
    envelope = scenario_envelope(paths)
    print("指定したシナリオの範囲（信用区間ではない）：")
    for year in years:
        lower, upper = envelope[year]
        print(f"  {year}年: {lower:.1%}–{upper:.1%}")

    print("\n架空の1年完全追跡100件：継続80件、終了20件、事前分布Beta(1, 1)。")
    estimate = fixed_horizon_beta(80, 20, alpha=1, beta=1)
    lower, upper = estimate["p_credible_interval_95_mc"]
    print(f"次の同類1件の継続予測: {estimate['predictive_survival_probability']:.1%}")
    print(f"共通確率pの95%信用区間（MC近似）: {lower:.1%}–{upper:.1%}")
    print("この結果は、上の仮想データ・事前分布・二項モデルを条件としている。")


if __name__ == "__main__":
    main()
