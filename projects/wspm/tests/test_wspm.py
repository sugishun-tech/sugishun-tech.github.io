import copy
import json
import math
import tempfile
import unittest
from pathlib import Path

from wspm.backtest import score_forecasts
from wspm.cli import new_assessment
from wspm.model import (
    brier_score, combine_scenarios, fixed_horizon_beta,
    scenario_envelope, survival_curve,
)
from wspm.records import (
    RecordError, horizon_end, load_json, rating_summary,
    validate_assessment, validate_outcome, validate_repository,
)


def synthetic_assessment(identifier="synthetic-a"):
    """Test-only data; never included in evaluations/ or real outcome records."""
    record = new_assessment(identifier, "Synthetic test service", "https://example.com/")
    record.update({
        "assessment_id": identifier, "cohort_id": "synthetic-test-cohort",
        "assessed_at": "2020-01-01T00:00:00+09:00", "record_status": "final",
    })
    record["target"]["current_status"] = "verified"
    record["sources"] = [{
        "id": "S1", "url": "https://example.com/", "title": "Synthetic fixture",
        "publisher": "Test fixture", "published_at": None,
        "retrieved_at": "2020-01-01T00:00:00+09:00", "type": "direct_observation",
        "claim": "Invented test input, not an actual service observation", "limitations": [],
    }]
    record["forecast"].update({
        "kind": "subjective_scenario", "assumptions": ["Synthetic test probability"],
        "horizons": [{"years": 1, "probability": 0.8}],
    })
    return record


def synthetic_outcome(assessment, status="survived"):
    return {
        "schema_version": "1.0.0", "outcome_id": f"{assessment['assessment_id']}-outcome",
        "assessment_id": assessment["assessment_id"], "horizon_years": 1,
        "observed_at": "2021-01-02T00:00:00+09:00", "status": status,
        "event_at": "2020-06-01T00:00:00+09:00" if status == "failed" else None,
        "last_confirmed_at": (
            "2021-01-01T00:00:00+09:00" if status == "survived"
            else "2020-05-01T00:00:00+09:00"
        ),
        "sources": copy.deepcopy(assessment["sources"]), "reason": "Synthetic outcome",
    }


class ProbabilityTests(unittest.TestCase):
    def test_conditional_chain_and_boundaries(self):
        self.assertEqual(survival_curve([]), [1.0])
        self.assertEqual(survival_curve([0, 1, 0.2]), [1.0, 1.0, 0.0, 0.0])
        self.assertAlmostEqual(survival_curve([0.1, 0.2, 0.3])[-1], 0.504)
        self.assertAlmostEqual(survival_curve([0.05] * 10)[10], 0.95 ** 10)

    def test_mix_whole_scenarios_not_annual_risks(self):
        mixture = combine_scenarios([[0, 0], [1, 1]], [0.5, 0.5])
        self.assertEqual(mixture, [1.0, 0.5, 0.5])
        self.assertNotEqual(mixture[2], survival_curve([0.5, 0.5])[2])
        self.assertEqual(scenario_envelope([[0, 0], [1, 1]]), [(1, 1), (0, 1), (0, 1)])

    def test_invalid_probabilities_and_weights(self):
        for bad in (-0.1, 1.1, math.nan, math.inf, True, "0.5"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                survival_curve([bad])
        for paths, weights in (([[0.1]], [0.5]), ([[0.1], [0.1, 0.2]], [0.5, 0.5])):
            with self.assertRaises(ValueError):
                combine_scenarios(paths, weights)

    def test_beta_model_and_no_data(self):
        estimate = fixed_horizon_beta(80, 20, 1, 1, draws=3000, seed=1)
        self.assertAlmostEqual(estimate["predictive_survival_probability"], 81 / 102)
        lower, upper = estimate["p_credible_interval_95_mc"]
        self.assertTrue(0.68 < lower < 0.75 and 0.84 < upper < 0.9)
        prior = fixed_horizon_beta(0, 0, 1, 1, draws=3000, seed=2)
        self.assertEqual(prior["data_status"], "prior_only")
        self.assertEqual(prior["predictive_survival_probability"], 0.5)

    def test_brier_known_result_and_bad_outcomes(self):
        self.assertAlmostEqual(brier_score([0.8, 0.8], [1, 0]), 0.34)
        for ps, ys in (([], []), ([0.5], [0.4]), ([0.5, 0.6], [1])):
            with self.assertRaises(ValueError):
                brier_score(ps, ys)


class RecordTests(unittest.TestCase):
    def test_valid_record_unknowns_and_null_total(self):
        record = synthetic_assessment()
        validate_assessment(record)
        result = rating_summary(record)
        self.assertEqual(result["known"], 0)
        self.assertEqual(result["unknown_axes"], list("ABCDEFGHIJKL"))
        self.assertIsNone(result["total"])

    def test_missing_duplicate_or_unsupported_axis(self):
        for change in ("missing", "duplicate", "unsupported"):
            record = synthetic_assessment()
            if change == "missing":
                record["ratings"].pop()
            elif change == "duplicate":
                record["ratings"][-1]["axis"] = "A"
            else:
                record["ratings"][-1]["axis"] = "M"
            with self.subTest(change=change), self.assertRaises(RecordError):
                validate_assessment(record)

    def test_unknown_cannot_be_zero(self):
        record = synthetic_assessment()
        record["ratings"][0]["value"] = 0
        with self.assertRaises(RecordError):
            validate_assessment(record)

    def test_rated_axis_needs_real_reference(self):
        record = synthetic_assessment()
        record["ratings"][0].update({
            "status": "assessed", "evidence_basis": "inferred", "value": 1,
            "source_ids": ["DOES_NOT_EXIST"],
        })
        with self.assertRaises(RecordError):
            validate_assessment(record)

    def test_future_evidence_rejected(self):
        record = synthetic_assessment()
        record["sources"][0]["retrieved_at"] = "2020-01-02T00:00:00+09:00"
        with self.assertRaises(RecordError):
            validate_assessment(record)

    def test_date_only_source_retrieval_preserves_local_day_precision(self):
        for kind in ("assessment", "outcome"):
            assessment = synthetic_assessment()
            record = assessment if kind == "assessment" else synthetic_outcome(assessment)
            validator = validate_assessment if kind == "assessment" else validate_outcome
            cutoff = record["assessed_at" if kind == "assessment" else "observed_at"]
            record["sources"][0].update({
                "retrieved_at": cutoff[:10], "published_at": cutoff[:10],
            })
            with self.subTest(kind=kind, case="same_local_day"):
                validator(record)
            record["sources"][0]["retrieved_at"] = (
                "2020-01-02" if kind == "assessment" else "2021-01-03"
            )
            with self.subTest(kind=kind, case="future_day"), self.assertRaises(RecordError):
                validator(record)

    def test_source_timestamps_keep_exact_cutoff_and_calendar_order(self):
        for kind in ("assessment", "outcome"):
            assessment = synthetic_assessment()
            record = assessment if kind == "assessment" else synthetic_outcome(assessment)
            validator = validate_assessment if kind == "assessment" else validate_outcome
            cutoff = record["assessed_at" if kind == "assessment" else "observed_at"]
            record["sources"][0].update({
                "retrieved_at": (
                    "2019-12-31T15:00:00+00:00" if kind == "assessment"
                    else "2021-01-01T15:00:00+00:00"
                ),
                "published_at": cutoff[:10],
            })
            with self.subTest(kind=kind, case="same_instant_other_offset"):
                validator(record)
            record["sources"][0]["retrieved_at"] = cutoff.replace("00:00:00", "00:00:01")
            with self.subTest(kind=kind, case="one_second_late"), self.assertRaises(RecordError):
                validator(record)

    def test_source_publication_order_and_duplicate_ids(self):
        for kind in ("assessment", "outcome"):
            for case in ("future_publication", "after_date_retrieval", "after_timed_retrieval", "duplicate"):
                assessment = synthetic_assessment()
                record = assessment if kind == "assessment" else synthetic_outcome(assessment)
                validator = validate_assessment if kind == "assessment" else validate_outcome
                if case == "duplicate":
                    record["sources"].append(copy.deepcopy(record["sources"][0]))
                elif case == "future_publication":
                    record["sources"][0]["published_at"] = "2024-01-01"
                else:
                    record["sources"][0].update({
                        "published_at": "2020-01-01",
                        "retrieved_at": (
                            "2019-12-31" if case == "after_date_retrieval"
                            else "2019-12-31T23:59:59+09:00"
                        ),
                    })
                with self.subTest(kind=kind, case=case), self.assertRaises(RecordError):
                    validator(record)

    def test_only_source_retrieval_accepts_a_date(self):
        for kind in ("assessment", "outcome"):
            for value in ("2020-01-01", "2020-01-01T00:00:00"):
                assessment = synthetic_assessment()
                record = assessment if kind == "assessment" else synthetic_outcome(assessment)
                validator = validate_assessment if kind == "assessment" else validate_outcome
                field = "assessed_at" if kind == "assessment" else "observed_at"
                record[field] = value
                with self.subTest(kind=kind, value=value), self.assertRaises(RecordError):
                    validator(record)

    def test_failed_record_cannot_confirm_event_free_at_or_after_failure(self):
        assessment = synthetic_assessment()
        for confirmed in ("2020-06-01T00:00:00+09:00", "2020-06-02T00:00:00+09:00"):
            outcome = synthetic_outcome(assessment, "failed")
            outcome["last_confirmed_at"] = confirmed
            for context in (None, assessment):
                with self.subTest(confirmed=confirmed, linked=context is not None):
                    with self.assertRaises(RecordError):
                        validate_outcome(outcome, context)

    def test_nonmonotonic_or_unavailable_probabilities(self):
        record = synthetic_assessment()
        record["forecast"]["horizons"].append({"years": 3, "probability": 0.9})
        with self.assertRaises(RecordError):
            validate_assessment(record)
        record = synthetic_assessment()
        record["forecast"]["kind"] = "unavailable"
        with self.assertRaises(RecordError):
            validate_assessment(record)

    def test_json_constants_and_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            for data in ('{"a":NaN}', '{"a":1,"a":2}'):
                path.write_text(data)
                with self.assertRaises(RecordError):
                    load_json(path)

    def test_wrong_repository_directory(self):
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(RecordError):
            validate_repository(directory)

    def test_calendar_horizon(self):
        end = horizon_end("2024-02-29T12:00:00+09:00", 1)
        self.assertEqual(end.isoformat(), "2025-02-28T12:00:00+09:00")


class BacktestTests(unittest.TestCase):
    def check_history(self, assessment, outcomes, valid):
        """Exercise both public entry points against the same outcome history."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "evaluations").mkdir()
            (root / "outcomes").mkdir()
            (root / "evaluations" / "assessment.json").write_text(json.dumps(assessment))
            for index, outcome in enumerate(outcomes):
                (root / "outcomes" / f"outcome-{index}.json").write_text(json.dumps(outcome))
            if valid:
                validate_repository(root)
            else:
                with self.assertRaises(RecordError):
                    validate_repository(root)
        if valid:
            return score_forecasts([assessment], outcomes, "2023-01-03T00:00:00+09:00")
        with self.assertRaises(RecordError):
            score_forecasts([assessment], outcomes, "2023-01-03T00:00:00+09:00")

    def horizon_pair(self, short_status, long_status):
        assessment = synthetic_assessment()
        assessment["forecast"]["horizons"].append({"years": 3, "probability": 0.6})
        short = synthetic_outcome(assessment, short_status)
        long = synthetic_outcome(assessment, long_status)
        long.update({
            "outcome_id": "synthetic-three-year-outcome", "horizon_years": 3,
            "observed_at": "2023-01-02T00:00:00+09:00",
        })
        if long_status == "survived":
            long["last_confirmed_at"] = "2023-01-01T00:00:00+09:00"
        return assessment, short, long

    def test_complete_cohort_score(self):
        first, second = synthetic_assessment("a"), synthetic_assessment("b")
        outcomes = [synthetic_outcome(first), synthetic_outcome(second, "failed")]
        result = score_forecasts([first, second], outcomes, "2021-01-03T00:00:00+09:00")[0]
        self.assertEqual(result["status"], "complete_matured_cohort")
        self.assertAlmostEqual(result["brier_score"], 0.34)

    def test_early_failure_not_scored_before_horizon(self):
        record = synthetic_assessment()
        outcome = synthetic_outcome(record, "failed")
        outcome["observed_at"] = "2020-06-02T00:00:00+09:00"
        result = score_forecasts([record], [outcome], "2020-09-01T00:00:00+09:00")[0]
        self.assertEqual(result["status"], "horizon_not_reached")
        self.assertIsNone(result["brier_score"])

    def test_incomplete_followup_not_complete_case_scored(self):
        first, second = synthetic_assessment("a"), synthetic_assessment("b")
        for outcomes in ([synthetic_outcome(first)],
                         [synthetic_outcome(first), synthetic_outcome(second, "censored")]):
            result = score_forecasts([first, second], outcomes, "2021-01-03T00:00:00+09:00")[0]
            self.assertEqual(result["status"], "incomplete_follow_up_no_score")
            self.assertIsNone(result["brier_score"])

    def test_future_outcome_cannot_leak_into_earlier_cutoff(self):
        record = synthetic_assessment()
        outcome = synthetic_outcome(record)
        outcome["observed_at"] = "2022-01-01T00:00:00+09:00"
        result = score_forecasts([record], [outcome], "2021-01-03T00:00:00+09:00")[0]
        self.assertEqual(result["missing_or_pending"], 1)
        self.assertIsNone(result["brier_score"])

    def test_duplicate_outcome_is_not_another_observation(self):
        record = synthetic_assessment()
        outcome = synthetic_outcome(record)
        with self.assertRaises(RecordError):
            score_forecasts([record], [outcome, copy.deepcopy(outcome)], "2021-01-03T00:00:00+09:00")

    def test_first_failure_cannot_be_followed_by_long_horizon_survival(self):
        record, short, long = self.horizon_pair("failed", "survived")
        self.check_history(record, [short, long], valid=False)

    def test_one_first_failure_instant_across_horizons(self):
        record, short, long = self.horizon_pair("failed", "failed")
        long["event_at"] = "2020-07-01T00:00:00+09:00"
        self.check_history(record, [short, long], valid=False)
        long["event_at"] = "2020-05-31T15:00:00+00:00"
        result = self.check_history(record, [short, long], valid=True)
        self.assertTrue(all(row["failed"] == 1 for row in result))

    def test_short_survival_then_later_failure_and_horizon_boundary(self):
        record, short, long = self.horizon_pair("survived", "failed")
        long["event_at"] = "2021-01-01T00:00:00+09:00"
        self.check_history(record, [short, long], valid=False)
        long["event_at"] = "2022-01-01T00:00:00+09:00"
        result = self.check_history(record, [short, long], valid=True)
        self.assertEqual([row["survived"] for row in result], [1, 0])

    def test_incomplete_horizons_are_not_inferred_from_known_failure(self):
        for status in ("pending", "censored", "unverifiable"):
            record, short, long = self.horizon_pair("failed", status)
            original = copy.deepcopy(long)
            with self.subTest(status=status):
                result = self.check_history(record, [short, long], valid=True)
                three_year = next(row for row in result if row["horizon_years"] == 3)
                self.assertIsNone(three_year["brier_score"])
                self.assertEqual(three_year["status"], "incomplete_follow_up_no_score")
                self.assertEqual(long, original)

    def test_cross_horizon_confirmation_cannot_outlive_first_failure(self):
        for status in ("pending", "censored", "unverifiable"):
            record, short, long = self.horizon_pair("failed", status)
            long["last_confirmed_at"] = "2020-06-02T00:00:00+09:00"
            with self.subTest(status=status):
                self.check_history(record, [short, long], valid=False)
        record, short, long = self.horizon_pair("survived", "failed")
        long["event_at"] = "2022-01-01T00:00:00+09:00"
        short["observed_at"] = "2022-01-03T00:00:00+09:00"
        for confirmed in ("2022-01-01T00:00:00+09:00", "2022-01-02T00:00:00+09:00"):
            short["last_confirmed_at"] = confirmed
            with self.subTest(status="survived", confirmed=confirmed):
                self.check_history(record, [short, long], valid=False)

    def test_survival_requires_horizon_followup(self):
        record = synthetic_assessment()
        outcome = synthetic_outcome(record)
        outcome["last_confirmed_at"] = "2020-12-01T00:00:00+09:00"
        with self.assertRaises(RecordError):
            validate_outcome(outcome, record)

    def test_unavailable_is_not_a_forecast_of_zero(self):
        record = synthetic_assessment()
        record["forecast"]["kind"] = "unavailable"
        record["forecast"]["horizons"][0]["probability"] = None
        result = score_forecasts([record], [], "2021-01-03T00:00:00+09:00")[0]
        self.assertEqual(result["status"], "no_numeric_forecasts")
        self.assertIsNone(result["brier_score"])

    def test_model_versions_are_not_silently_pooled(self):
        first, second = synthetic_assessment("a"), synthetic_assessment("b")
        second["template_version"] = "1.1.0"
        results = score_forecasts([first, second], [], "2021-01-03T00:00:00+09:00")
        self.assertEqual(len(results), 2)

    def test_unverified_baseline_does_not_become_observed_survival(self):
        record = synthetic_assessment()
        record["target"]["current_status"] = "partially_verified"
        outcome = synthetic_outcome(record)
        result = score_forecasts([record], [outcome], "2021-01-03T00:00:00+09:00")[0]
        self.assertEqual(result["status"], "baseline_not_verified_no_score")
        self.assertIsNone(result["brier_score"])


if __name__ == "__main__":
    unittest.main()
