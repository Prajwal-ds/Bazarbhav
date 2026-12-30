"""Pandas & NumPy analytics engine for BazarBhav (बाजारभाव).

Computes:
- Out-of-sample 7-day rolling average baseline forecast + confidence band
- 14-day rolling trend and price momentum slope (%)
- Forecast accuracy metrics (MAE in ₹/qtl and MAPE in %)
- Z-score price and arrival anomaly detection (|z| >= 2.0)
- Deterministic traffic-light action signal (SELL / HOLD / WATCH / SPOILAGE RISK)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "mandi_prices.csv"

SIGNAL_SELL = "SELL"
SIGNAL_HOLD = "HOLD"
SIGNAL_WATCH = "WATCH / SPOILAGE RISK"

# Crop-specific weather spoilage thresholds.
WEATHER_THRESHOLDS: Dict[str, Dict[str, float]] = {
    "Banana": {"rain_mm": 22.0, "temp_c": 38.5},
    "Turmeric": {"rain_mm": 30.0, "temp_c": 41.0},
    "Onion": {"rain_mm": 20.0, "temp_c": 37.5},
    "Cotton": {"rain_mm": 22.0, "temp_c": 41.5},
    "Soybean": {"rain_mm": 25.0, "temp_c": 40.0},
}

MANDI_NAMES_MR: Dict[str, str] = {
    "Jalgaon": "जळगाव",
    "Raver": "रावेर",
    "Bhusawal": "भुसावळ",
    "Lasalgaon": "लासलगाव",
    "Nashik": "नाशिक",
    "Pune": "पुणे",
    "Sangli": "सांगली",
    "Kolhapur": "कोल्हापूर",
    "Satara": "सातारा",
    "Solapur": "सोलापूर",
    "Ahilyanagar": "अहिल्यानगर",
    "Chhatrapati Sambhajinagar": "छत्रपती संभाजीनगर",
    "Nagpur": "नागपूर",
    "Amravati": "अमरावती",
    "Akola": "अकोला",
    "Yavatmal": "यवतमाळ",
    "Latur": "लातूर",
    "Dhule": "धुळे",
    "Nandurbar": "नंदुरबार",
    "Ratnagiri": "रत्नागिरी",
}

COMMODITY_NAMES_MR: Dict[str, str] = {
    "Banana": "केळी",
    "Turmeric": "हळद",
    "Onion": "कांदा",
    "Cotton": "कापूस",
    "Soybean": "सोयाबीन",
}

SIGNAL_METADATA: Dict[str, Dict[str, str]] = {
    SIGNAL_SELL: {
        "label_en": "SELL",
        "label_mr": "विक्री करा",
        "sub_en": "Favorable price momentum",
        "sub_mr": "चांगला भाव व सुरक्षित हवामान",
        "color": "#15803D",
        "bg": "#DCFCE7",
        "border": "#22C55E",
        "emoji": "🟢",
    },
    SIGNAL_HOLD: {
        "label_en": "HOLD",
        "label_mr": "थांबा",
        "sub_en": "Stable market — monitor trend",
        "sub_mr": "बाजार स्थिर — दरांवर लक्ष ठेवा",
        "color": "#B45309",
        "bg": "#FEF3C7",
        "border": "#F59E0B",
        "emoji": "🟡",
    },
    SIGNAL_WATCH: {
        "label_en": "WATCH / SPOILAGE RISK",
        "label_mr": "हवामान धोका",
        "sub_en": "Heat, rain or sharp dip risk",
        "sub_mr": "उष्णता, पाऊस किंवा दरात मोठी घसरण",
        "color": "#DC2626",
        "bg": "#FEE2E2",
        "border": "#EF4444",
        "emoji": "🔴",
    },
}


@dataclass(frozen=True)
class AnalyticsSummary:
    """Compact summary metrics for a single mandi + commodity series."""

    mandi: str
    mandi_mr: str
    commodity: str
    commodity_mr: str
    latest_date: str
    latest_modal_price: float
    latest_min_price: float
    latest_max_price: float
    latest_arrival_tonnes: float
    latest_rainfall_mm: float
    latest_temp_c: float
    recent_3d_rainfall_mm: float
    recent_3d_max_temp_c: float
    prev_7d_price: float
    change_7d_abs: float
    change_7d_pct: float
    forecast_next_price: float
    price_vs_baseline_pct: float
    trend_14d_slope_pct: float
    mae_inr: float
    mape_pct: float
    price_anomaly_count: int
    arrival_anomaly_count: int
    total_anomaly_count: int
    recent_30d_price_anomalies: int
    recent_30d_total_anomalies: int
    latest_price_zscore: float
    latest_arrival_zscore: float
    latest_is_anomaly: bool
    z_threshold: float
    rain_threshold_mm: float
    temp_threshold_c: float
    action_signal: str
    weather_risk: bool
    weather_kind: str
    signal_reason_en: str
    signal_reason_mr: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def get_signal_metadata(signal: str) -> Dict[str, str]:
    """Return UI styling and bilingual labels for a given traffic-light signal."""
    return SIGNAL_METADATA.get(signal, SIGNAL_METADATA[SIGNAL_HOLD])


def load_mandi_data(csv_path: Optional[Path] = None) -> pd.DataFrame:
    """Load the mandi price and weather CSV into a typed DataFrame."""
    path = Path(csv_path) if csv_path is not None else DEFAULT_DATA_PATH
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    numeric_cols = [
        "min_price",
        "max_price",
        "modal_price",
        "arrival_tonnes",
        "rainfall_mm",
        "temp_c",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df.sort_values(["mandi", "commodity", "date"], inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


def list_mandis(df: pd.DataFrame) -> List[str]:
    """Return sorted list of unique mandis in the dataset."""
    return sorted(df["mandi"].dropna().unique().tolist())


def list_commodities(df: pd.DataFrame) -> List[str]:
    """Return sorted list of unique commodities in the dataset."""
    return sorted(df["commodity"].dropna().unique().tolist())


def filter_series(df: pd.DataFrame, mandi: str, commodity: str) -> pd.DataFrame:
    """Filter dataset down to a single mandi and commodity ordered by date."""
    subset = df[(df["mandi"] == mandi) & (df["commodity"] == commodity)].copy()
    subset.sort_values("date", inplace=True)
    subset.reset_index(drop=True, inplace=True)
    if subset.empty:
        raise ValueError(f"No data found for mandi='{mandi}', commodity='{commodity}'.")
    return subset


def _classify_anomaly(price_z: float, arrival_z: float, threshold: float) -> str:
    p_flag = abs(price_z) >= threshold
    a_flag = abs(arrival_z) >= threshold
    if p_flag and a_flag:
        return "Price + Arrival"
    if p_flag:
        return "Price Spike" if price_z > 0 else "Price Drop"
    if a_flag:
        return "Arrival Surge" if arrival_z > 0 else "Arrival Drop"
    return ""


def build_chart_takeaway(summary: AnalyticsSummary) -> str:
    """Return a concise 1-sentence plain-English takeaway for Chart 1."""
    direction = "above" if summary.price_vs_baseline_pct >= 0 else "below"
    abs_gap = abs(summary.price_vs_baseline_pct)
    anom_count = summary.recent_30d_price_anomalies
    anom_word = "anomaly" if anom_count == 1 else "anomalies"
    return (
        f"{summary.mandi} {summary.commodity} is currently trading {abs_gap:.1f}% {direction} "
        f"its 7-day rolling baseline (₹{summary.forecast_next_price:,.0f}/qtl) with "
        f"{anom_count} price {anom_word} flagged in the last 30 days."
    )


def compute_analytics(
    series_df: pd.DataFrame,
    z_threshold: float = 2.0,
) -> Tuple[pd.DataFrame, AnalyticsSummary]:
    """Compute forecasts, confidence bands, accuracy metrics, anomalies, and signal.

    Uses ``|z| >= 2.0`` by default for price and arrival anomaly detection.
    """
    df = series_df.sort_values("date").copy().reset_index(drop=True)
    if len(df) < 10:
        raise ValueError("Series must contain at least 10 daily observations.")

    mandi = str(df["mandi"].iloc[-1])
    commodity = str(df["commodity"].iloc[-1])
    mandi_mr = str(df["mandi_mr"].iloc[-1]) if "mandi_mr" in df.columns else MANDI_NAMES_MR.get(mandi, mandi)
    commodity_mr = (
        str(df["commodity_mr"].iloc[-1])
        if "commodity_mr" in df.columns
        else COMMODITY_NAMES_MR.get(commodity, commodity)
    )

    # Shifted 7-day rolling mean ensures leakage-free next-day baseline forecast.
    shifted_price = df["modal_price"].shift(1)
    df["forecast_7d"] = shifted_price.rolling(window=7, min_periods=3).mean()
    df["forecast_std_7d"] = shifted_price.rolling(window=7, min_periods=3).std(ddof=0).fillna(0.0)
    # Shaded confidence band (~86% visual range) around the 7-day baseline.
    df["forecast_upper"] = df["forecast_7d"] + 1.5 * df["forecast_std_7d"]
    df["forecast_lower"] = np.maximum(df["forecast_7d"] - 1.5 * df["forecast_std_7d"], 0.0)
    df["trend_14d"] = df["modal_price"].rolling(window=14, min_periods=5).mean()

    # Accuracy metrics against actuals where forecast exists.
    eval_mask = df["forecast_7d"].notna() & (df["modal_price"] > 0)
    abs_err = (df.loc[eval_mask, "modal_price"] - df.loc[eval_mask, "forecast_7d"]).abs()
    pct_err = abs_err / df.loc[eval_mask, "modal_price"] * 100.0
    mae_inr = float(abs_err.mean()) if not abs_err.empty else 0.0
    mape_pct = float(pct_err.mean()) if not pct_err.empty else 0.0
    df["abs_error"] = (df["modal_price"] - df["forecast_7d"]).abs()

    # Rolling 21-day shifted Z-scores catch sudden spikes without self-dilution.
    price_mean = df["modal_price"].shift(1).rolling(window=21, min_periods=7).mean()
    price_std = df["modal_price"].shift(1).rolling(window=21, min_periods=7).std(ddof=0)
    df["price_zscore"] = np.where(
        price_std > 1e-6,
        (df["modal_price"] - price_mean) / price_std,
        0.0,
    )
    df["price_zscore"] = df["price_zscore"].fillna(0.0)

    arrival_mean = df["arrival_tonnes"].shift(1).rolling(window=21, min_periods=7).mean()
    arrival_std = df["arrival_tonnes"].shift(1).rolling(window=21, min_periods=7).std(ddof=0)
    df["arrival_zscore"] = np.where(
        arrival_std > 1e-6,
        (df["arrival_tonnes"] - arrival_mean) / arrival_std,
        0.0,
    )
    df["arrival_zscore"] = df["arrival_zscore"].fillna(0.0)

    df["price_anomaly"] = df["price_zscore"].abs() >= z_threshold
    df["arrival_anomaly"] = df["arrival_zscore"].abs() >= z_threshold
    df["is_anomaly"] = df["price_anomaly"] | df["arrival_anomaly"]
    df["anomaly_type"] = [
        _classify_anomaly(float(pz), float(az), z_threshold)
        for pz, az in zip(df["price_zscore"], df["arrival_zscore"])
    ]

    # Latest snapshot and 7-day price momentum.
    latest = df.iloc[-1]
    latest_modal = float(latest["modal_price"])
    prev_idx = max(0, len(df) - 8)
    prev_7d_price = float(df["modal_price"].iloc[prev_idx])
    change_7d_abs = latest_modal - prev_7d_price
    change_7d_pct = (change_7d_abs / prev_7d_price * 100.0) if prev_7d_price > 0 else 0.0

    # Tomorrow's 7-day rolling forecast = average of the last 7 actual modal prices.
    forecast_next_price = float(df["modal_price"].tail(7).mean())
    price_vs_baseline_pct = (
        (latest_modal - forecast_next_price) / forecast_next_price * 100.0
        if forecast_next_price > 0
        else 0.0
    )

    # 14-day linear trend slope expressed as % change across the 14-day window.
    tail_14 = df["modal_price"].tail(14).to_numpy(dtype=float)
    x = np.arange(len(tail_14), dtype=float)
    slope_per_day = float(np.polyfit(x, tail_14, 1)[0]) if len(tail_14) >= 2 else 0.0
    base_14 = float(np.mean(tail_14)) if np.mean(tail_14) > 0 else 1.0
    trend_14d_slope_pct = (slope_per_day * (len(tail_14) - 1) / base_14) * 100.0

    # Recent 30-day anomaly counts for chart takeaway clarity.
    last_30 = df.tail(30)
    recent_30d_price_anomalies = int(last_30["price_anomaly"].sum())
    recent_30d_total_anomalies = int(last_30["is_anomaly"].sum())

    # Weather spoilage checks.
    thresholds = WEATHER_THRESHOLDS.get(commodity, {"rain_mm": 25.0, "temp_c": 39.0})
    rain_threshold = float(thresholds["rain_mm"])
    temp_threshold = float(thresholds["temp_c"])

    latest_rain = float(latest["rainfall_mm"])
    latest_temp = float(latest["temp_c"])
    recent_3d_rain = float(df["rainfall_mm"].tail(3).sum())
    recent_3d_max_temp = float(df["temp_c"].tail(3).max())

    heavy_rain_risk = latest_rain >= rain_threshold or recent_3d_rain >= rain_threshold * 1.8
    heat_risk = latest_temp >= temp_threshold
    weather_risk = heavy_rain_risk or heat_risk
    weather_kind = "rain" if heavy_rain_risk else ("heat" if heat_risk else "sun")

    latest_pz = float(latest["price_zscore"])
    latest_az = float(latest["arrival_zscore"])
    latest_is_anomaly = bool(latest["is_anomaly"])
    sharp_drop_risk = change_7d_pct <= -8.0 and latest_pz <= -z_threshold

    if heavy_rain_risk:
        action_signal = SIGNAL_WATCH
        signal_reason_en = (
            f"Heavy rain alert ({latest_rain:.1f} mm today, {recent_3d_rain:.1f} mm / 3d) — "
            f"spoilage risk for {commodity}."
        )
        signal_reason_mr = (
            f"जोरदार पावसाचा इशारा ({latest_rain:.1f} मिमी आज) — "
            f"{commodity_mr} ओलावा व नासधूस धोका."
        )
    elif heat_risk:
        action_signal = SIGNAL_WATCH
        signal_reason_en = (
            f"Heat alert ({latest_temp:.1f}°C vs {temp_threshold:.1f}°C limit) — "
            f"post-harvest spoilage risk."
        )
        signal_reason_mr = (
            f"अति उष्णतेचा इशारा ({latest_temp:.1f}°C) — "
            f"{commodity_mr} मालाची गुणवत्ता घटण्याचा धोका."
        )
    elif sharp_drop_risk:
        action_signal = SIGNAL_WATCH
        signal_reason_en = (
            f"Sharp price drop ({change_7d_pct:+.1f}% / 7d, Z={latest_pz:+.2f}); "
            "review arrivals before selling."
        )
        signal_reason_mr = (
            f"दरांमध्ये तीव्र घसरण ({change_7d_pct:+.1f}% / ७ दिवस) — "
            "विक्रीपूर्वी आवक तपासा."
        )
    elif (
        change_7d_pct >= 3.0
        or (latest_modal >= forecast_next_price * 1.02 and trend_14d_slope_pct >= 1.5)
        or latest_pz >= z_threshold
    ):
        action_signal = SIGNAL_SELL
        signal_reason_en = (
            f"Strong upward momentum ({change_7d_pct:+.1f}% / 7d) with safe weather."
        )
        signal_reason_mr = (
            f"भावात चांगली तेजी ({change_7d_pct:+.1f}% / ७ दिवस) व हवामान सुरक्षित."
        )
    else:
        action_signal = SIGNAL_HOLD
        signal_reason_en = (
            f"Prices are steady ({change_7d_pct:+.1f}% / 7d) with no weather risk."
        )
        signal_reason_mr = (
            f"भाव स्थिर आहेत ({change_7d_pct:+.1f}% / ७ दिवस) व हवामान अनुकूल."
        )

    summary = AnalyticsSummary(
        mandi=mandi,
        mandi_mr=mandi_mr,
        commodity=commodity,
        commodity_mr=commodity_mr,
        latest_date=pd.to_datetime(latest["date"]).strftime("%Y-%m-%d"),
        latest_modal_price=round(latest_modal, 2),
        latest_min_price=round(float(latest["min_price"]), 2),
        latest_max_price=round(float(latest["max_price"]), 2),
        latest_arrival_tonnes=round(float(latest["arrival_tonnes"]), 1),
        latest_rainfall_mm=round(latest_rain, 1),
        latest_temp_c=round(latest_temp, 1),
        recent_3d_rainfall_mm=round(recent_3d_rain, 1),
        recent_3d_max_temp_c=round(recent_3d_max_temp, 1),
        prev_7d_price=round(prev_7d_price, 2),
        change_7d_abs=round(change_7d_abs, 2),
        change_7d_pct=round(change_7d_pct, 2),
        forecast_next_price=round(forecast_next_price, 2),
        price_vs_baseline_pct=round(price_vs_baseline_pct, 2),
        trend_14d_slope_pct=round(trend_14d_slope_pct, 2),
        mae_inr=round(mae_inr, 2),
        mape_pct=round(mape_pct, 2),
        price_anomaly_count=int(df["price_anomaly"].sum()),
        arrival_anomaly_count=int(df["arrival_anomaly"].sum()),
        total_anomaly_count=int(df["is_anomaly"].sum()),
        recent_30d_price_anomalies=recent_30d_price_anomalies,
        recent_30d_total_anomalies=recent_30d_total_anomalies,
        latest_price_zscore=round(latest_pz, 2),
        latest_arrival_zscore=round(latest_az, 2),
        latest_is_anomaly=latest_is_anomaly,
        z_threshold=z_threshold,
        rain_threshold_mm=rain_threshold,
        temp_threshold_c=temp_threshold,
        action_signal=action_signal,
        weather_risk=weather_risk,
        weather_kind=weather_kind,
        signal_reason_en=signal_reason_en,
        signal_reason_mr=signal_reason_mr,
    )
    return df, summary
