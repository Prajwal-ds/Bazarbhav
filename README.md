# BazarBhav (बाजारभाव) 🌿

**Bilingual (Marathi + English) Agri-Price & Weather Intelligence Agent for Maharashtra Mandis**

BazarBhav combines daily mandi arrivals, modal prices, and weather spoilage risk into fast, scannable sell/hold/watch advisories with custom inline SVG crop artwork — paired with a high-clarity Analyst & Evaluation dashboard featuring interactive Plotly charts, strict Pydantic LLM structured outputs, latency telemetry, and repeatable 15-scenario evaluation.

## Features

### 1. Field Mode (शेतकरी मोड — Default View)
- **Agri-Fintech Brand Header:** Custom inline SVG **BazarBhav (बाजारभाव)** logo + one-tap **मराठी / English** language toggle.
- **Simple 2-Dropdown Filter:** Only **Mandi** and **Crop** selectors — uncluttered and mobile-friendly.
- **Visual Crop Hero Card:** Large custom inline SVG crop illustration (Banana, Turmeric, Onion, Cotton, Soybean), today's modal price (`₹/Quintal`), 7-day trend pill with SVG arrow, and color-coded **Action Badge** (`SELL` / `HOLD` / `WATCH / SPOILAGE RISK`).
- **Daily Brief + Weather Alert Cards:** Side-by-side bilingual summary and weather/spoilage advisory with custom SVG icons (Sun, Rain, Heat Alert).
- **Audio Read-Aloud (`ऐका / Listen`):** In-memory MP3 synthesis via `gTTS` (`lang='mr'` / `lang='en'`) with graceful offline fallback.
- **One-Click WhatsApp Share:** Copyable preview box + direct `https://wa.me/?text=...` button for local farmer groups.

### 2. Analyst & Eval Dashboard
- **Built-in Reading Guide:** Collapsible plain-English guide explaining charts, MAE/MAPE accuracy, and Pydantic AI reliability checks.
- **4 Styled KPI Cards with Tooltips:** Forecast Error (`MAPE %`), Avg Rupee Error (`MAE ₹/qtl`), Detected Anomalies (`|z| >= 2.0`), and AI Schema Pass Rate & Latency.
- **Interactive Plotly Charts (`plotly_white`):**
  - **Price vs. Forecast & Anomalies:** Actual modal price, dashed 7-day rolling baseline, shaded confidence band, red diamond anomaly markers, and a dynamic 1-sentence plain-English takeaway banner.
  - **Weather & Arrival Context:** Dual-panel arrival bars, temperature & rainfall charts, and crop-specific spoilage threshold lines.
- **AI Brief Telemetry & Structured Output Viewer:** Formatted `BazarBrief` Pydantic JSON alongside Mode, Schema Validation, and Latency status pills.
- **15-Case Model Evaluation Panel:** Reads from `eval/eval_results.json` with a **Re-run 15-Case Eval** button, per-crop horizontal MAPE bar chart, and color-coded summary table.

## Project Structure

```text
mandipulse/
├── app.py                 # Streamlit UI (Agri-Fintech theme, Field + Analyst views)
├── core/
│   ├── graphics.py        # Self-contained inline SVG logo, 5 crops, weather & hero cards
│   ├── analytics.py       # 7-day baseline, confidence band, MAE/MAPE, |z|>=2.0 anomalies
│   ├── llm_brief.py       # gemini-2.5-flash + Pydantic (BazarBrief) + bilingual fallback
│   └── audio.py           # In-memory gTTS audio generator (mr / en)
├── data/
│   ├── generate_data.py   # 120-day synthetic Maharashtra mandi + weather generator
│   └── mandi_prices.csv   # Auto-generated on first launch if missing
├── eval/
│   ├── run_eval.py        # Standalone 15-scenario evaluation script
│   └── eval_results.json  # Pre-populated overall & per-crop evaluation results
├── requirements.txt
├── .env.example
└── README.md
```

## Quick Start

```bash
# 1. Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. (Optional) Configure Gemini API key for live LLM briefs
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=...
# Without a key, BazarBhav seamlessly uses the deterministic bilingual fallback.

# 3. Generate data & run the 15-case evaluation
python data/generate_data.py
python eval/run_eval.py

# 4. Launch the app
streamlit run app.py
```

## Evaluation Metrics (15-Scenario Benchmark)

Evaluated across all 5 Maharashtra mandis (**Jalgaon, Raver, Lasalgaon, Pune, Sangli**) and all 5 crops (**Banana, Turmeric, Onion, Cotton, Soybean**) — 3 scenarios per mandi and per crop.

| Metric | Value |
| --- | --- |
| Test Scenarios | 15 (5 Mandis × 5 Crops) |
| Avg Forecast MAE | ₹192.00 / quintal |
| Avg Forecast MAPE | 3.22% (Median: 3.22%) |
| Per-Crop MAPE (%) | Turmeric `3.01%` · Soybean `3.06%` · Cotton `3.09%` · Banana `3.30%` · Onion `3.65%` |
| Total Anomalies Detected (`|z| ≥ 2.0`) | 317 (229 Price, 137 Arrival) |
| Schema Validation Pass Rate | 100.0% (`BazarBrief` Pydantic) |
| Median Brief Latency (Fallback Mode) | 0.04 ms (P95: 0.06 ms) |
| Signal Distribution | `SELL`: 3 · `HOLD`: 7 · `WATCH / SPOILAGE RISK`: 5 |

*Re-run `python eval/run_eval.py` (or click **Re-run 15-Case Eval** inside the dashboard) after setting `GEMINI_API_KEY` to benchmark live `gemini-2.5-flash` latency alongside the same strict Pydantic validation.*

## Tech Stack
`Python` · `Streamlit` · `Inline SVG` · `Pandas` · `NumPy` · `Plotly` · `Pydantic` · `Google GenAI (gemini-2.5-flash)` · `gTTS` · `python-dotenv`
