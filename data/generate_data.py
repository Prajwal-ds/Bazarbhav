"""Synthetic 120-day Maharashtra mandi price and weather data generator.

Generates realistic daily modal prices (INR/quintal), arrival volumes (tonnes),
rainfall (mm), and temperature (°C) across 20 major Maharashtra cities/mandis
and 5 key commodities, complete with injected price spikes and weather anomalies.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parent / "mandi_prices.csv"
MIN_EXPECTED_MANDIS = 15

MANDIS: Dict[str, Dict[str, float | str]] = {
    "Jalgaon": {"mr": "जळगाव", "temp_base": 33.2, "temp_amp": 4.2, "rain_prob": 0.14},
    "Raver": {"mr": "रावेर", "temp_base": 34.0, "temp_amp": 4.5, "rain_prob": 0.15},
    "Bhusawal": {"mr": "भुसावळ", "temp_base": 33.6, "temp_amp": 4.3, "rain_prob": 0.14},
    "Lasalgaon": {"mr": "लासलगाव", "temp_base": 29.5, "temp_amp": 3.8, "rain_prob": 0.15},
    "Nashik": {"mr": "नाशिक", "temp_base": 28.4, "temp_amp": 3.4, "rain_prob": 0.18},
    "Pune": {"mr": "पुणे", "temp_base": 28.0, "temp_amp": 3.2, "rain_prob": 0.20},
    "Sangli": {"mr": "सांगली", "temp_base": 31.0, "temp_amp": 3.5, "rain_prob": 0.17},
    "Kolhapur": {"mr": "कोल्हापूर", "temp_base": 29.2, "temp_amp": 3.1, "rain_prob": 0.24},
    "Satara": {"mr": "सातारा", "temp_base": 28.6, "temp_amp": 3.2, "rain_prob": 0.21},
    "Solapur": {"mr": "सोलापूर", "temp_base": 33.8, "temp_amp": 4.0, "rain_prob": 0.13},
    "Ahilyanagar": {"mr": "अहिल्यानगर", "temp_base": 31.5, "temp_amp": 3.8, "rain_prob": 0.14},
    "Chhatrapati Sambhajinagar": {
        "mr": "छत्रपती संभाजीनगर",
        "temp_base": 31.8,
        "temp_amp": 3.9,
        "rain_prob": 0.15,
    },
    "Nagpur": {"mr": "नागपूर", "temp_base": 33.5, "temp_amp": 4.6, "rain_prob": 0.18},
    "Amravati": {"mr": "अमरावती", "temp_base": 33.0, "temp_amp": 4.3, "rain_prob": 0.16},
    "Akola": {"mr": "अकोला", "temp_base": 34.2, "temp_amp": 4.5, "rain_prob": 0.14},
    "Yavatmal": {"mr": "यवतमाळ", "temp_base": 33.4, "temp_amp": 4.2, "rain_prob": 0.16},
    "Latur": {"mr": "लातूर", "temp_base": 32.0, "temp_amp": 3.8, "rain_prob": 0.15},
    "Dhule": {"mr": "धुळे", "temp_base": 32.9, "temp_amp": 4.2, "rain_prob": 0.13},
    "Nandurbar": {"mr": "नंदुरबार", "temp_base": 32.4, "temp_amp": 4.0, "rain_prob": 0.16},
    "Ratnagiri": {"mr": "रत्नागिरी", "temp_base": 29.8, "temp_amp": 2.4, "rain_prob": 0.28},
}

COMMODITIES: Dict[str, Dict[str, float | str]] = {
    "Banana": {
        "mr": "केळी",
        "base_price": 1750.0,
        "volatility": 0.032,
        "base_arrival": 185.0,
        "spread_pct": 0.12,
    },
    "Turmeric": {
        "mr": "हळद",
        "base_price": 14600.0,
        "volatility": 0.025,
        "base_arrival": 95.0,
        "spread_pct": 0.09,
    },
    "Onion": {
        "mr": "कांदा",
        "base_price": 2450.0,
        "volatility": 0.042,
        "base_arrival": 420.0,
        "spread_pct": 0.16,
    },
    "Cotton": {
        "mr": "कापूस",
        "base_price": 7350.0,
        "volatility": 0.021,
        "base_arrival": 140.0,
        "spread_pct": 0.07,
    },
    "Soybean": {
        "mr": "सोयाबीन",
        "base_price": 4550.0,
        "volatility": 0.024,
        "base_arrival": 210.0,
        "spread_pct": 0.08,
    },
}

# Regional price & volume multipliers reflecting Maharashtra agri-trade hubs.
REGIONAL_FACTORS: Dict[Tuple[str, str], Tuple[float, float]] = {
    ("Jalgaon", "Banana"): (1.03, 1.50),
    ("Raver", "Banana"): (1.06, 1.70),
    ("Bhusawal", "Banana"): (1.04, 1.45),
    ("Lasalgaon", "Onion"): (1.05, 1.95),
    ("Nashik", "Onion"): (1.04, 1.65),
    ("Pune", "Onion"): (1.09, 1.30),
    ("Sangli", "Turmeric"): (1.07, 1.75),
    ("Kolhapur", "Turmeric"): (1.05, 1.35),
    ("Satara", "Turmeric"): (1.03, 1.20),
    ("Akola", "Cotton"): (1.05, 1.65),
    ("Yavatmal", "Cotton"): (1.04, 1.75),
    ("Amravati", "Cotton"): (1.03, 1.55),
    ("Jalgaon", "Cotton"): (1.02, 1.40),
    ("Dhule", "Cotton"): (1.01, 1.35),
    ("Latur", "Soybean"): (1.05, 1.75),
    ("Nagpur", "Soybean"): (1.04, 1.55),
    ("Amravati", "Soybean"): (1.02, 1.45),
    ("Solapur", "Onion"): (1.02, 1.35),
    ("Ahilyanagar", "Onion"): (1.01, 1.30),
    ("Chhatrapati Sambhajinagar", "Cotton"): (1.02, 1.35),
    ("Nandurbar", "Banana"): (0.99, 1.20),
    ("Ratnagiri", "Banana"): (1.11, 0.85),
    ("Ratnagiri", "Turmeric"): (1.06, 0.80),
}

# Recent end-of-window scenarios so key markets showcase all 3 action signals.
RECENT_SCENARIO_OVERRIDES: Dict[Tuple[str, str], str] = {
    ("Jalgaon", "Banana"): "sell",
    ("Sangli", "Turmeric"): "sell",
    ("Pune", "Onion"): "sell",
    ("Lasalgaon", "Onion"): "watch_rain",
    ("Raver", "Banana"): "watch_heat",
    ("Jalgaon", "Cotton"): "hold",
    ("Pune", "Soybean"): "hold",
    ("Nagpur", "Soybean"): "sell",
    ("Akola", "Cotton"): "sell",
    ("Yavatmal", "Cotton"): "watch_heat",
    ("Latur", "Soybean"): "sell",
    ("Nashik", "Onion"): "watch_rain",
    ("Kolhapur", "Turmeric"): "sell",
    ("Ratnagiri", "Banana"): "watch_rain",
    ("Bhusawal", "Banana"): "sell",
    ("Solapur", "Onion"): "hold",
    ("Ahilyanagar", "Soybean"): "hold",
    ("Chhatrapati Sambhajinagar", "Cotton"): "hold",
    ("Amravati", "Cotton"): "sell",
    ("Dhule", "Cotton"): "hold",
    ("Nandurbar", "Soybean"): "hold",
    ("Satara", "Turmeric"): "sell",
}


def needs_regeneration(csv_path: Path, min_mandis: int = MIN_EXPECTED_MANDIS) -> bool:
    """Return True if CSV does not exist, is unreadable, or has fewer than ``min_mandis``."""
    if not csv_path.exists():
        return True
    try:
        mandis_col = pd.read_csv(csv_path, usecols=["mandi"])
        return int(mandis_col["mandi"].nunique()) < min_mandis
    except Exception:
        return True


def generate_data(
    output_path: Optional[Path] = None,
    days: int = 120,
    seed: int = 42,
    force: bool = False,
) -> Path:
    """Generate 120 days of synthetic Maharashtra mandi + weather data.

    Auto-regenerates if the existing CSV is missing or contains fewer than
    ``MIN_EXPECTED_MANDIS`` (15) cities.
    """
    target_path = Path(output_path) if output_path is not None else DEFAULT_OUTPUT_PATH
    if not force and not needs_regeneration(target_path):
        return target_path

    rng = np.random.default_rng(seed)
    end_date = date.today()
    dates = [end_date - timedelta(days=days - 1 - i) for i in range(days)]
    t = np.arange(days, dtype=float)

    mandi_weather: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    for mandi_idx, (mandi, cfg) in enumerate(MANDIS.items()):
        phase = mandi_idx * 0.45
        seasonal_temp = (
            float(cfg["temp_base"])
            + float(cfg["temp_amp"]) * np.sin(2.0 * np.pi * t / 90.0 + phase)
            + rng.normal(0.0, 1.2, size=days)
        )
        rain_occ = rng.random(days) < float(cfg["rain_prob"])
        rainfall = np.where(rain_occ, rng.gamma(shape=1.9, scale=6.2, size=days), 0.0)

        # Inject 2-3 historical unseasonal heavy rainfall bursts per mandi.
        rain_burst_days = rng.choice(np.arange(18, days - 12), size=3, replace=False)
        for idx in rain_burst_days:
            rainfall[idx] = float(rng.uniform(28.0, 56.0))
            if idx + 1 < days:
                rainfall[idx + 1] = float(rng.uniform(14.0, 32.0))
            seasonal_temp[idx] -= float(rng.uniform(2.0, 4.0))

        # Inject 2 historical heatwave windows per mandi.
        heat_days = rng.choice(np.arange(15, days - 15), size=2, replace=False)
        for idx in heat_days:
            seasonal_temp[idx] += float(rng.uniform(5.0, 7.5))
            if idx + 1 < days:
                seasonal_temp[idx + 1] += float(rng.uniform(3.5, 5.5))

        mandi_weather[mandi] = (
            np.round(np.clip(seasonal_temp, 18.0, 45.5), 1),
            np.round(np.clip(rainfall, 0.0, 85.0), 1),
        )

    # Shape late-window weather for distinct showcase alerts.
    for rain_city in ("Lasalgaon", "Nashik", "Ratnagiri"):
        ct, cr = mandi_weather[rain_city]
        cr[-2:] = [24.5, 34.2]
        ct[-2:] = [28.0, 27.2]

    for heat_city in ("Raver", "Yavatmal"):
        ct, cr = mandi_weather[heat_city]
        ct[-3:] = [39.4, 41.2, 42.1]
        cr[-3:] = [0.0, 0.0, 0.0]

    for mild_city in ("Jalgaon", "Sangli", "Pune", "Nagpur", "Akola", "Latur", "Kolhapur", "Satara", "Bhusawal", "Amravati"):
        ct, cr = mandi_weather[mild_city]
        ct[-5:] = np.clip(ct[-5:], 25.0, 34.5)
        cr[-5:] = np.clip(cr[-5:], 0.0, 3.0)

    rows: List[Dict[str, object]] = []
    day_of_week = np.array([d.weekday() for d in dates])
    dow_effect = np.where(day_of_week == 0, 0.012, np.where(day_of_week == 6, -0.010, 0.0))

    for mandi, m_cfg in MANDIS.items():
        temps, rains = mandi_weather[mandi]
        for commodity, c_cfg in COMMODITIES.items():
            price_mult, arrival_mult = REGIONAL_FACTORS.get(
                (mandi, commodity),
                (float(rng.uniform(0.96, 1.05)), float(rng.uniform(0.85, 1.20))),
            )
            base_price = float(c_cfg["base_price"]) * price_mult
            vol = float(c_cfg["volatility"])
            base_arrival = float(c_cfg["base_arrival"]) * arrival_mult
            spread_pct = float(c_cfg["spread_pct"])

            seasonal_wave = 0.06 * np.sin(2.0 * np.pi * t / 75.0 + rng.uniform(0.0, 2.0 * np.pi))
            log_dev = np.zeros(days)
            for i in range(1, days):
                log_dev[i] = 0.88 * log_dev[i - 1] + rng.normal(0.0, vol * 0.55)
            prices = base_price * np.exp(log_dev + seasonal_wave + dow_effect)

            arrivals = (
                base_arrival
                * (1.0 - 0.12 * np.sin(2.0 * np.pi * t / 60.0))
                * np.exp(rng.normal(0.0, 0.14, size=days))
            )

            injected = np.zeros(days, dtype=bool)
            hist_indices = rng.choice(np.arange(20, days - 12), size=4, replace=False)
            for k, idx in enumerate(hist_indices):
                if k % 2 == 0:
                    spike_dir = 1.0 if rng.random() > 0.38 else -1.0
                    prices[idx] *= 1.0 + spike_dir * rng.uniform(0.17, 0.27)
                    if idx + 1 < days:
                        prices[idx + 1] *= 1.0 + spike_dir * rng.uniform(0.08, 0.14)
                    arrivals[idx] *= rng.uniform(0.65, 0.85) if spike_dir > 0 else rng.uniform(1.35, 1.75)
                else:
                    arrivals[idx] *= rng.uniform(1.65, 2.15)
                    prices[idx] *= rng.uniform(0.84, 0.92)
                injected[idx] = True

            override = RECENT_SCENARIO_OVERRIDES.get((mandi, commodity))
            if override == "sell":
                ramp = np.linspace(1.00, 1.11, 10)
                prices[-10:] = prices[-11] * ramp * rng.uniform(0.992, 1.008, size=10)
                arrivals[-3:] *= rng.uniform(0.85, 0.96, size=3)
            elif override == "hold":
                prices[-10:] = prices[-11] * rng.uniform(0.988, 1.012, size=10)
            elif override == "watch_rain":
                prices[-5:] *= np.linspace(0.99, 0.94, 5)
                arrivals[-2:] *= np.array([1.28, 1.45])
                injected[-1] = True
            elif override == "watch_heat":
                prices[-5:] *= np.linspace(1.00, 0.96, 5)
                arrivals[-2:] *= np.array([1.22, 1.38])
                injected[-1] = True

            modal_prices = np.maximum(np.round(prices / 5.0) * 5.0, 100.0)
            spread_low = rng.uniform(spread_pct * 0.45, spread_pct * 0.85, size=days)
            spread_high = rng.uniform(spread_pct * 0.40, spread_pct * 0.80, size=days)
            min_prices = np.maximum(np.round(modal_prices * (1.0 - spread_low) / 5.0) * 5.0, 50.0)
            max_prices = np.maximum(
                np.round(modal_prices * (1.0 + spread_high) / 5.0) * 5.0,
                modal_prices + 10.0,
            )
            arrivals = np.round(np.clip(arrivals, 8.0, 2500.0), 1)

            for i, d in enumerate(dates):
                rows.append(
                    {
                        "date": d.isoformat(),
                        "mandi": mandi,
                        "mandi_mr": str(m_cfg["mr"]),
                        "commodity": commodity,
                        "commodity_mr": str(c_cfg["mr"]),
                        "min_price": float(min_prices[i]),
                        "max_price": float(max_prices[i]),
                        "modal_price": float(modal_prices[i]),
                        "arrival_tonnes": float(arrivals[i]),
                        "rainfall_mm": float(rains[i]),
                        "temp_c": float(temps[i]),
                        "is_injected_anomaly": bool(injected[i]),
                    }
                )

    df = pd.DataFrame(rows)
    df.sort_values(["mandi", "commodity", "date"], inplace=True)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target_path, index=False)
    return target_path


if __name__ == "__main__":
    path = generate_data(force=True)
    generated_df = pd.read_csv(path)
    print(f"Generated {len(generated_df):,} rows -> {path}")
    print(
        f"Mandis: {generated_df['mandi'].nunique()} | "
        f"Commodities: {generated_df['commodity'].nunique()} | "
        f"Date range: {generated_df['date'].min()} to {generated_df['date'].max()}"
    )
    print(f"Injected anomaly rows: {int(generated_df['is_injected_anomaly'].sum())}")
