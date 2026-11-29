import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .backtest import score_forecasts
from .model import main as model_demo
from .records import AXES, RecordError, rating_summary, validate_repository


def new_assessment(service_id, name, url):
    now = datetime.now(ZoneInfo("Asia/Tokyo")).isoformat(timespec="seconds")
    return {
        "schema_version": "1.0.0", "record_status": "draft",
        "assessment_id": f"{service_id}-{now[:10]}", "service_id": service_id,
        "assessed_at": now, "template_version": "1.0.0",
        "cohort_id": f"candidate-services-{now[:10]}",
        "analyst": {"kind": "human_or_ai", "model": "unrecorded", "review": "not_reviewed"},
        "target": {
            "name": name, "url": url, "scope": "unspecified",
            "audience": "要定義", "essential_functions": ["要定義"],
            "price_condition": "要定義", "current_status": "unverified",
            "current_status_reason": "まだ機能検査を行っていない",
            "rating_horizon_years": 3,
            "event_definition": "要定義: 主要機能の連続喪失が許容期間に達した時点",
            "allowed_outage_days": 30,
            "successor_rule": "要定義: 元のサービスとの継承関係を必要とする",
        },
        "sources": [], "observations": [],
        "ratings": [{
            "axis": axis, "value": None, "status": "unknown",
            "evidence_basis": "unknown", "source_ids": [],
            "reason": "未調査", "unknowns": ["根拠となる情報を収集する"],
        } for axis in AXES],
        "forecast": {
            "metric": "functional_survival", "kind": "unavailable",
            "validation_status": "none", "reason": "予測根拠が未収集",
            "conditioning": "評価時点で主要機能を満たすことを条件とする",
            "horizons": [{"years": y, "probability": None} for y in (1, 3, 5, 10)],
            "assumptions": [], "model_artifact": None,
        },
        "decision": {
            "usage": "investigate", "usage_reason": "未調査",
            "conditions": [], "investment": "not_assessed",
            "investment_reason": "投資対象・権利・価格・条件が未定義",
            "critical_risks": [], "next_checks": [],
        },
        "review": {"recommended_date": None, "triggers": [], "scheduled": False},
        "report_path": None,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="WSPM: evidence, forecasts and outcomes")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "summary", "backtest"):
        item = sub.add_parser(command)
        item.add_argument("--root", type=Path, default=Path.cwd())
        if command == "backtest":
            item.add_argument("--as-of", required=True, help="ISO timestamp with UTC offset")
    sub.add_parser("demo")
    new = sub.add_parser("init")
    new.add_argument("--service-id", required=True)
    new.add_argument("--name", required=True)
    new.add_argument("--url", required=True)
    new.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            model_demo()
            return 0
        if args.command == "init":
            record = new_assessment(args.service_id, args.name, args.url)
            from .records import validate_assessment
            validate_assessment(record)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as out:
                json.dump(record, out, ensure_ascii=False, indent=2, allow_nan=False)
                out.write("\n")
            print(f"Draft created: {args.output}")
            return 0
        assessments, outcomes = validate_repository(args.root)
        if args.command == "validate":
            print(f"OK: {len(assessments)} assessments, {len(outcomes)} outcome records")
        elif args.command == "summary":
            print("service\tstatus\tknown/applicable\tunknown_axes\tprobability_kind\tusage")
            for assessment in assessments:
                summary = rating_summary(assessment)
                print("\t".join([
                    assessment["service_id"], assessment["target"]["current_status"],
                    f"{summary['known']}/{summary['applicable']}",
                    ",".join(summary["unknown_axes"]) or "none",
                    assessment["forecast"]["kind"], assessment["decision"]["usage"],
                ]))
        else:
            result = score_forecasts(assessments, outcomes, args.as_of)
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (RecordError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
