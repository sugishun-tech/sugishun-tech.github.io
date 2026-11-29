"""Schema validation plus cross-field invariants that JSON Schema cannot express."""

import calendar
import json
import math
from datetime import date, datetime
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

AXES = tuple("ABCDEFGHIJKL")


class RecordError(ValueError):
    pass


def parse_time(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise RecordError("Timestamps must include a UTC offset")
    return dt


def horizon_end(assessed_at, years):
    """Calendar-year anniversary; February 29 becomes February 28 if needed."""
    start = parse_time(assessed_at)
    year = start.year + years
    day = min(start.day, calendar.monthrange(year, start.month)[1])
    return start.replace(year=year, day=day)


def load_json(path):
    def reject_constant(value):
        raise RecordError(f"Non-JSON numeric constant: {value}")

    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise RecordError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(
        Path(path).read_text(encoding="utf-8"),
        parse_constant=reject_constant,
        object_pairs_hook=unique_keys,
    )


def _check_schema(record, kind):
    schema = json.loads(files("wspm").joinpath("schemas", f"{kind}.schema.json").read_text())
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(record), key=lambda e: str(list(e.path)))
    if errors:
        raise RecordError("; ".join(
            f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors[:10]
        ))


def _validate_sources(sources, cutoff):
    """Validate evidence dates without inventing times for date-only retrievals.

    Day-level comparisons use the cutoff's local calendar. Timestamp retrievals
    also retain their exact instant check; a date on the cutoff day cannot prove
    whether retrieval preceded the cutoff time within that day.
    """
    source_ids = [source["id"] for source in sources]
    if len(set(source_ids)) != len(source_ids):
        raise RecordError("Source IDs must be unique")
    cutoff_day = cutoff.date()
    for source in sources:
        value = source["retrieved_at"]
        if len(value) == 10:
            retrieved_day = date.fromisoformat(value)
            if retrieved_day > cutoff_day:
                raise RecordError(f"Source {source['id']} was retrieved after the cutoff date")
        else:
            retrieved = parse_time(value)
            if retrieved > cutoff:
                raise RecordError(f"Source {source['id']} was retrieved after the cutoff")
            retrieved_day = retrieved.astimezone(cutoff.tzinfo).date()
        if source["published_at"]:
            published_day = date.fromisoformat(source["published_at"])
            if published_day > cutoff_day:
                raise RecordError(f"Source {source['id']} has a future publication date")
            if published_day > retrieved_day:
                raise RecordError(f"Source {source['id']} was published after its retrieval date")
    return set(source_ids)


def validate_assessment(record):
    _check_schema(record, "assessment")
    cutoff = parse_time(record["assessed_at"])
    known_sources = _validate_sources(record["sources"], cutoff)
    observation_ids = [o["id"] for o in record["observations"]]
    if len(set(observation_ids)) != len(observation_ids):
        raise RecordError("Observation IDs must be unique")
    for observation in record["observations"]:
        if parse_time(observation["observed_at"]) > cutoff:
            raise RecordError("Observation occurs after the assessment cutoff")
        if not set(observation["source_ids"]) <= known_sources:
            raise RecordError("Observation cites an unknown source ID")
    ratings = record["ratings"]
    if sorted(r["axis"] for r in ratings) != list(AXES):
        raise RecordError("Exactly one rating for each axis A through L is required")
    for rating in ratings:
        if not set(rating["source_ids"]) <= known_sources:
            raise RecordError(f"Axis {rating['axis']} cites an unknown source ID")
        if rating["status"] == "assessed":
            if rating["value"] is None or not rating["source_ids"]:
                raise RecordError("Assessed ratings need a value and at least one source")
            if rating["evidence_basis"] in ("unknown", "not_applicable"):
                raise RecordError("Assessed rating has an incompatible evidence basis")
        elif rating["value"] is not None:
            raise RecordError("Unknown/non-applicable ratings must have null values")
        elif rating["evidence_basis"] != rating["status"]:
            raise RecordError("Unknown/non-applicable status and basis must agree")
    forecast = record["forecast"]
    horizons = [p["years"] for p in forecast["horizons"]]
    if horizons != sorted(set(horizons)):
        raise RecordError("Forecast horizons must be unique and increasing")
    points = [p["probability"] for p in forecast["horizons"] if p["probability"] is not None]
    if any(not math.isfinite(p) for p in points):
        raise RecordError("Forecast probabilities must be finite")
    if any(later > earlier for earlier, later in zip(points, points[1:])):
        raise RecordError("Survival probabilities cannot increase with the horizon")
    if forecast["kind"] == "unavailable" and points:
        raise RecordError("Unavailable forecasts must not contain numeric probabilities")
    if record["target"]["current_status"] == "failed" and points:
        raise RecordError("A currently failed target is outside a first-failure survival forecast")
    if forecast["kind"] != "unavailable" and (not points or not forecast["assumptions"]):
        raise RecordError("Numeric forecast methods require predictions and explicit assumptions")
    if forecast["kind"] in ("reference_class", "fitted_model") and not forecast["model_artifact"]:
        raise RecordError("Data/model-based forecasts need a referenced model or dataset artifact")
    if record["record_status"] == "final" and not record["sources"]:
        raise RecordError("Final assessments require evidence sources")
    return record


def validate_outcome(record, assessment=None):
    _check_schema(record, "outcome")
    observed = parse_time(record["observed_at"])
    _validate_sources(record["sources"], observed)
    event = parse_time(record["event_at"]) if record["event_at"] else None
    confirmed = parse_time(record["last_confirmed_at"]) if record["last_confirmed_at"] else None
    if event is not None and confirmed is not None and confirmed >= event:
        raise RecordError("Event-free confirmation must precede the first failure")
    if assessment is None:
        return record
    if record["assessment_id"] != assessment["assessment_id"]:
        raise RecordError("Outcome points to a different assessment")
    start = parse_time(assessment["assessed_at"])
    end = horizon_end(assessment["assessed_at"], record["horizon_years"])
    if observed < start:
        raise RecordError("Outcome predates the assessment")
    allowed_horizons = {p["years"] for p in assessment["forecast"]["horizons"]}
    if record["horizon_years"] not in allowed_horizons:
        raise RecordError("Outcome horizon was not registered in the assessment")
    status = record["status"]
    if event and (event < start or event > observed):
        raise RecordError("Event time is outside the observable follow-up interval")
    if confirmed and (confirmed < start or confirmed > observed):
        raise RecordError("Last confirmation is outside the follow-up interval")
    if status == "failed":
        if event is None or event > end:
            raise RecordError("Failed outcome needs an event at or before its horizon")
    elif event is not None:
        raise RecordError("Only failed outcomes may have event_at")
    if status == "survived" and (observed < end or confirmed is None or confirmed < end):
        raise RecordError("Survival requires follow-up through the complete horizon")
    if status == "censored" and (confirmed is None or confirmed >= end):
        raise RecordError("Censoring requires a last-confirmed time before the horizon")
    if status in ("survived", "failed") and not record["sources"]:
        raise RecordError("Resolved outcomes require evidence")
    return record


def validate_outcome_consistency(outcomes, assessment_index):
    """Check resolved horizons and confirmations against one first failure.

    Records must already have passed validate_outcome(). Pending, censored and
    unverifiable records remain unresolved: no outcome is inferred or rewritten
    from another horizon's result.
    """
    histories = {}
    for outcome in outcomes:
        histories.setdefault(outcome["assessment_id"], []).append(outcome)
    for assessment_id, history in histories.items():
        events = {
            parse_time(outcome["event_at"])
            for outcome in history if outcome["status"] == "failed"
        }
        if len(events) > 1:
            raise RecordError(
                f"Assessment {assessment_id} has conflicting first-failure times"
            )
        if not events:
            continue
        event = next(iter(events))
        assessment = assessment_index[assessment_id]
        for outcome in history:
            if outcome["last_confirmed_at"] is not None:
                confirmed = parse_time(outcome["last_confirmed_at"])
                if confirmed >= event:
                    raise RecordError(
                        f"Assessment {assessment_id} has an event-free confirmation "
                        "at or after its first failure"
                    )
            if outcome["status"] != "survived":
                continue
            end = horizon_end(assessment["assessed_at"], outcome["horizon_years"])
            if event <= end:
                raise RecordError(
                    f"Assessment {assessment_id} cannot survive a horizon "
                    "containing its first failure"
                )


def load_collection(directory, kind):
    records = []
    for path in sorted(Path(directory).glob("*.json")):
        record = load_json(path)
        try:
            (validate_assessment if kind == "assessment" else validate_outcome)(record)
        except (ValueError, TypeError) as exc:
            raise RecordError(f"{path}: {exc}") from exc
        records.append(record)
    return records


def validate_repository(root):
    root = Path(root)
    if not (root / "evaluations").is_dir() or not (root / "outcomes").is_dir():
        raise RecordError("Repository root must contain evaluations/ and outcomes/")
    assessments = load_collection(root / "evaluations", "assessment")
    outcomes = load_collection(root / "outcomes", "outcome")
    index = {a["assessment_id"]: a for a in assessments}
    if len(index) != len(assessments):
        raise RecordError("Duplicate assessment_id")
    for assessment in assessments:
        if assessment["report_path"] and not (root / assessment["report_path"]).is_file():
            raise RecordError(f"Missing report: {assessment['report_path']}")
    seen = set()
    for outcome in outcomes:
        key = (outcome["assessment_id"], outcome["horizon_years"])
        if key in seen:
            raise RecordError("Duplicate outcome for the same assessment and horizon")
        seen.add(key)
        if outcome["assessment_id"] not in index:
            raise RecordError("Outcome references an unknown assessment")
        validate_outcome(outcome, index[outcome["assessment_id"]])
    validate_outcome_consistency(outcomes, index)
    return assessments, outcomes


def rating_summary(record):
    applicable = [r for r in record["ratings"] if r["status"] != "not_applicable"]
    known = [r for r in applicable if r["status"] == "assessed"]
    return {
        "known": len(known),
        "applicable": len(applicable),
        "unknown_axes": [r["axis"] for r in applicable if r["status"] == "unknown"],
        "total": sum(r["value"] for r in known) if len(known) == len(applicable) else None,
    }
