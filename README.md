# berthos-proto

A 24-week build-in-public programme: a Python-first analytical platform for tanker freight markets, working from voyage economics up to supply–demand modelling, forecasting, and trading signals.

Built alongside preparation for the Institute of Chartered Shipbrokers *Economics of Sea Transport and International Trade* qualification, and structured around the analytical work expected in middle-office and operations roles at major trading houses (Vitol, Trafigura, Gunvor, Mercuria, Glencore, BP Shipping).

This repo is the prototype engine for [Berthos](https://berthos.co) — the maritime and supply-chain coordination venture the author is building.

## Current status — Sprint 1 complete

**Voyage Economics Engine.** A parameterised TCE calculator for three Baltic benchmark routes:

| Route | Vessel | Typical market WS | Model TCE (baseline) |
|---|---|---|---|
| TD3C — MEG → China | VLCC (270kt) | ~115 | ~$115k/day |
| TD20 — West Africa → UKC | Suezmax (130kt) | ~160 | ~$83k/day |
| TD7 — North Sea → Continent | Aframax (80kt) | ~140 | ~$91k/day |

Outputs calibrated against recent Baltic Exchange TCE publications (April 2026).

### What the model handles

- Round-trip voyage structure (laden + ballast + port + canal)
- Worldscale pricing (flat rate × WS points × cargo intake)
- Cube-law bunker consumption (speed³) — correctly models slow-steaming
- VLSFO / HSFO grade switching for scrubber economics
- Port dues, Suez fees, and extras as distinct line items
- Fully parameterised: every input can be swept for sensitivity analysis

### Run it

```bash
python3 -m src.main
```

## Architecture
berthos-proto/
├── src/
│   ├── engine/        # Sprint 1–2: TCE, vessels, routes, bunkers
│   ├── supply/        # Sprint 3–4: Fleet, congestion, effective supply
│   ├── demand/        # Sprint 5–6: Ton-miles, OPEC flows, seasonality
│   ├── models/        # Sprint 7–8: Regression, scenarios, backtesting
│   └── dashboard/     # Sprint 9–10: Streamlit intelligence dashboard
├── data/
│   ├── raw/           # Source inputs (gitignored)
│   └── processed/     # Cleaned, joined (gitignored)
├── docs/              # Sprint build logs, market reports
├── notebooks/         # Exploratory analysis
└── tests/             # Model validation scripts

## The 24-week programme

| Sprint | Weeks | Deliverable |
|---|---|---|
| 1–2 ✅ | 1–4 | Voyage economics engine (TD3C / TD20 / TD7) + sensitivity layer |
| 3–4 | 5–8 | Fleet database, effective supply calculator, congestion index |
| 5–6 | 9–12 | Ton-mile demand model, supply–demand index, first original report |
| 7–8 | 13–16 | Regression + tree-based rate models, scenario engine, backtesting |
| 9–10 | 17–20 | Data pipeline (AIS + macro), SQLite store, live dashboard |
| 11–12 | 21–24 | Three trading strategies, full portfolio package |

## Build philosophy

- **Python before Excel.** Every model is parameterised, version-controlled, and inspectable line-by-line.
- **Calibrated before elaborated.** Each sprint validates against published market data (Baltic, OPEC, Clarksons) before adding complexity.
- **Mechanism map.** Every cause-effect relationship discovered during builds is logged. Target: 50+ entries by Sprint 6.
- **Reverse engineering.** Published tanker reports (Gibson, SSY, Baltic summaries) are reproduced to compare logic and identify analytical deltas.

## Author

Ladi Okusanya — London. GTM & operations background (Checkatrade / Trademore), pivoting to physical commodity trading and maritime energy. Prior Mercuria internship; Brentvale Limited (maritime operations). BSc International Business Management, University of Bristol; Cambridge Data Science Accelerator.

[github.com/Ladozuki](https://github.com/Ladozuki)
