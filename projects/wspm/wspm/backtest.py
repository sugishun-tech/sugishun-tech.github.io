"""Conservative fixed-horizon scoring of preregistered forecasts.

No complete-case shortcut: a group with missing/censored outcomes is reported
without a Brier score. More advanced censoring-aware inference is external.
"""

from collections import defaultdict

from .model import brier_score
from .records import (
    RecordError, horizon_end, parse_time, validate_assessment, validate_outcome,
    validate_outcome_consistency,
)


def score_forecasts(assessments, outcomes, as_of):
    cutoff = parse_time(as_of)
    index = {}
    for assessment in assessments:
        validate_assessment(assessment)
        key = assessment["assessment_id"]
        if key in index:
            raise RecordError("Duplicate assessment_id")
        index[key] = assessment
    observations = {}
    for outcome in outcomes:
        if outcome["assessment_id"] not in index:
            raise RecordError("Outcome references an unknown assessment")
        validate_outcome(outcome, index[outcome["assessment_id"]])
        key = (outcome["assessment_id"], outcome["horizon_years"])
        if key in observations:
            raise RecordError("Duplicate outcome for one assessment/horizon")
        observations[key] = outcome
    validate_outcome_consistency(observations.values(), index)

    groups = defaultdict(list)
    for assessment in assessments:
        if assessment["record_status"] != "final" or parse_time(assessment["assessed_at"]) > cutoff:
            continue
        for prediction in assessment["forecast"]["horizons"]:
            key = (
                assessment["cohort_id"], assessment["template_version"],
                assessment["analyst"]["model"], assessment["forecast"]["kind"],
                assessment["forecast"]["metric"], prediction["years"],
            )
            groups[key].append((assessment, prediction))

    results = []
    for key, entries in sorted(groups.items()):
        cohort, version, model, kind, metric, years = key
        counts = {
            "registered": len(entries), "numeric_forecasts": 0, "not_due": 0,
            "matured": 0, "resolved": 0, "survived": 0, "failed": 0,
            "censored": 0, "missing_or_pending": 0, "baseline_unverified": 0,
        }
        pairs = []
        for assessment, prediction in entries:
            p = prediction["probability"]
            if p is None:
                continue
            counts["numeric_forecasts"] += 1
            if horizon_end(assessment["assessed_at"], years) > cutoff:
                counts["not_due"] += 1
                continue
            counts["matured"] += 1
            if assessment["target"]["current_status"] != "verified":
                counts["baseline_unverified"] += 1
                continue
            outcome = observations.get((assessment["assessment_id"], years))
            if outcome is None or parse_time(outcome["observed_at"]) > cutoff:
                counts["missing_or_pending"] += 1
            elif outcome["status"] in ("survived", "failed"):
                counts["resolved"] += 1
                counts[outcome["status"]] += 1
                pairs.append((p, int(outcome["status"] == "survived")))
            elif outcome["status"] == "censored":
                counts["censored"] += 1
            else:
                counts["missing_or_pending"] += 1
        complete = counts["matured"] > 0 and counts["resolved"] == counts["matured"]
        result = {
            "cohort_id": cohort, "template_version": version, "model": model,
            "forecast_kind": kind, "metric": metric, "horizon_years": years,
            **counts, "brier_score": None,
            "mean_prediction": None, "observed_survival_fraction": None,
            "calibration_note": "A small aggregate is not proof of calibration.",
        }
        if complete:
            p, y = zip(*pairs)
            result["brier_score"] = brier_score(p, y)
            result["mean_prediction"] = sum(p) / len(p)
            result["observed_survival_fraction"] = sum(y) / len(y)
            result["status"] = "complete_matured_cohort"
        elif not counts["numeric_forecasts"]:
            result["status"] = "no_numeric_forecasts"
        elif not counts["matured"]:
            result["status"] = "horizon_not_reached"
        elif counts["baseline_unverified"]:
            result["status"] = "baseline_not_verified_no_score"
        else:
            result["status"] = "incomplete_follow_up_no_score"
        results.append(result)
    return results
