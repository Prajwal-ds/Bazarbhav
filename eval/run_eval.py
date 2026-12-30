"""Standalone 15-scenario evaluation harness for BazarBhav (बाजारभाव).

Evaluates forecast accuracy (overall & per-crop MAE/MAPE), Z-score anomaly
detection counts (|z| >= 2.0), Pydantic schema validation pass rate (%),
and brief generation latency (ms) across all 5 Maharashtra mandis and 5 crops.

Writes ``eval/eval_results.json`` and prints a clean summary table.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.analytics import compute_analytics, filter_series, load_mandi_data
from core.llm_brief import BazarBrief, generate_bazar_brief
from data.generate_data import DEFAULT_OUTPUT_PATH, generate_data

DEFAULT_RESULTS_PATH = Path(__file__).resolve().parent / "eval_results.json"

# Balanced 15 test scenarios: each of the 5 mandis and 5 crops appears 3 times.
EVAL_SCENARIOS: List[Tuple[str, str]] = [
    ("Jalgaon", "Banana"),
    ("Jalgaon", "Cotton"),
    ("Jalgaon", "Soybean"),
    ("Raver", "Banana"),
    ("Raver", "Cotton"),
    ("Raver", "Onion"),
    ("Lasalgaon", "Onion"),
    ("Lasalgaon", "Soybean"),
    ("Lasalgaon", "Turmeric"),
    ("Pune", "Onion"),
    ("Pune", "Soybean"),
    ("Pune", "Turmeric"),
    ("Sangli", "Turmeric"),
    ("Sangli", "Banana"),
    ("Sangli", "Cotton"),
]


def run_evaluation(
    use_llm: bool = True,
    save_path: Optional[Path] = None,
) -> Dict[str, object]:
    """Run all 15 mandi-crop evaluation scenarios and persist JSON."""
    if not DEFAULT_OUTPUT_PATH.exists():
        generate_data(output_path=DEFAULT_OUTPUT_PATH, force=False)

    df = load_mandi_data(DEFAULT_OUTPUT_PATH)
    scenario_rows: List[Dict[str, object]] = []
    sources: Counter[str] = Counter()
    signals: Counter[str] = Counter()
    crop_mapes: Dict[str, List[float]] = defaultdict(list)

    for idx, (mandi, commodity) in enumerate(EVAL_SCENARIOS, start=1):
        series_df = filter_series(df, mandi, commodity)
        _, summary = compute_analytics(series_df, z_threshold=2.0)
        brief_result = generate_bazar_brief(summary, allow_llm=use_llm)

        strict_valid = False
        try:
            BazarBrief.model_validate_json(brief_result.raw_json)
            strict_valid = brief_result.schema_valid
        except Exception:
            strict_valid = False

        sources[brief_result.source] += 1
        signals[summary.action_signal] += 1
        crop_mapes[commodity].append(summary.mape_pct)

        scenario_rows.append(
            {
                "id": idx,
                "mandi": mandi,
                "commodity": commodity,
                "latest_date": summary.latest_date,
                "modal_price_inr": summary.latest_modal_price,
                "change_7d_pct": summary.change_7d_pct,
                "mae_inr": summary.mae_inr,
                "mape_pct": summary.mape_pct,
                "price_anomalies": summary.price_anomaly_count,
                "arrival_anomalies": summary.arrival_anomaly_count,
                "anomaly_count": summary.total_anomaly_count,
                "action_signal": summary.action_signal,
                "schema_valid": strict_valid,
                "brief_latency_ms": brief_result.latency_ms,
                "source": brief_result.source,
            }
        )

    mapes = [float(r["mape_pct"]) for r in scenario_rows]
    maes = [float(r["mae_inr"]) for r in scenario_rows]
    latencies = [float(r["brief_latency_ms"]) for r in scenario_rows]
    pass_count = sum(1 for r in scenario_rows if bool(r["schema_valid"]))
    total_anomalies = sum(int(r["anomaly_count"]) for r in scenario_rows)
    price_anomalies = sum(int(r["price_anomalies"]) for r in scenario_rows)
    arrival_anomalies = sum(int(r["arrival_anomalies"]) for r in scenario_rows)

    per_crop_mape = {
        crop: round(float(np.mean(vals)), 2)
        for crop, vals in sorted(crop_mapes.items())
    }

    mode = next(iter(sources.keys())) if len(sources) == 1 else "mixed"

    results: Dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_scenarios": len(scenario_rows),
        "z_threshold": 2.0,
        "mode": mode,
        "summary": {
            "avg_mae_inr": round(float(np.mean(maes)), 2),
            "avg_mape_pct": round(float(np.mean(mapes)), 2),
            "median_mape_pct": round(float(np.median(mapes)), 2),
            "total_anomalies_detected": int(total_anomalies),
            "price_anomalies_detected": int(price_anomalies),
            "arrival_anomalies_detected": int(arrival_anomalies),
            "schema_validation_pass_rate_pct": round(
                pass_count / len(scenario_rows) * 100.0, 2
            ),
            "median_brief_latency_ms": round(float(np.median(latencies)), 2),
            "p95_brief_latency_ms": round(float(np.percentile(latencies, 95)), 2),
            "signal_distribution": dict(signals),
            "per_crop_mape": per_crop_mape,
        },
        "scenarios": scenario_rows,
    }

    target = Path(save_path) if save_path is not None else DEFAULT_RESULTS_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return results


def _print_report(results: Dict[str, object]) -> None:
    summary = results["summary"]
    rows = results["scenarios"]

    header = (
        f"{'#':>2}  {'Mandi':<10} {'Crop':<10} {'Signal':<22} "
        f"{'MAE(₹)':>8} {'MAPE%':>7} {'Anom':>5} {'Schema':>7} {'Lat(ms)':>8}"
    )
    print("\n" + "=" * len(header))
    print("BazarBhav (बाजारभाव) — 15-Scenario Evaluation Report")
    print("=" * len(header))
    print(header)
    print("-" * len(header))
    for r in rows:
        schema_txt = "PASS" if r["schema_valid"] else "FAIL"
        print(
            f"{int(r['id']):>2}  {str(r['mandi']):<10} {str(r['commodity']):<10} "
            f"{str(r['action_signal']):<22} {float(r['mae_inr']):>8.1f} "
            f"{float(r['mape_pct']):>6.2f}% {int(r['anomaly_count']):>5} "
            f"{schema_txt:>7} {float(r['brief_latency_ms']):>8.2f}"
        )
    print("-" * len(header))
    print(
        f"Mode: {results['mode']} | Scenarios: {results['total_scenarios']} | Z-Threshold: |z| >= {results['z_threshold']}\n"
        f"Avg MAE: ₹{summary['avg_mae_inr']:.2f}/qtl | "
        f"Avg MAPE: {summary['avg_mape_pct']:.2f}% (Median: {summary['median_mape_pct']:.2f}%)\n"
        f"Per-Crop MAPE (%): {summary['per_crop_mape']}\n"
        f"Total Anomalies Detected: {summary['total_anomalies_detected']} "
        f"(Price: {summary['price_anomalies_detected']}, Arrival: {summary['arrival_anomalies_detected']})\n"
        f"Schema Validation Pass Rate: {summary['schema_validation_pass_rate_pct']:.1f}%\n"
        f"Median Brief Latency: {summary['median_brief_latency_ms']:.2f} ms "
        f"(P95: {summary['p95_brief_latency_ms']:.2f} ms)\n"
        f"Signal Distribution: {summary['signal_distribution']}\n"
        f"Saved JSON -> {DEFAULT_RESULTS_PATH}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run BazarBhav 15-scenario evaluation.")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Force deterministic fallback instead of calling Gemini API.",
    )
    args = parser.parse_args()
    results = run_evaluation(use_llm=not args.offline, save_path=DEFAULT_RESULTS_PATH)
    _print_report(results)


if __name__ == "__main__":
    main()
