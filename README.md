# Quant Backtester

Research backtester for daily cross-sectional momentum and mean-reversion signals on large-cap US equities.

The current branch is `2025_01_27_Quant_Backtester`. The main workflow downloads daily OHLCV data, builds return features, ranks equities cross-sectionally, runs a long-short backtest with transaction costs, and writes experiment artifacts for later inspection.

## Quick Start

From the repository root:

```powershell
python Running_program.py
```

The default root-level runner is configured in [Running_program.py](Running_program.py):

- `INGEST_NEW_DATA = True`
- `DAYS_AGO = 15 * 365`
- `TOP_N = 102`
- `TC_BPS = 5`
- default grid: momentum strategy over `lookback`, `vol_window`, `partial_rebalance`, and `min_trade_size`

Set `INGEST_NEW_DATA = False` if you already have `1_raw_data.csv` in the expected data directory and want to avoid another Yahoo Finance download.

## Dependencies

There is no pinned `requirements.txt` in this branch. The code imports:

```text
numpy
pandas
matplotlib
yfinance
requests
```

Python 3.12 appears to have been used previously, based on the checked-in `__pycache__` filenames, but no version is enforced.

## Repository Map

```text
.
|-- Running_program.py          # Current grid experiment runner and main entry point
|-- Data_processing.py          # Feature engineering, signals, backtest, result persistence
|-- Data_Ingestion.py           # S&P 500 ticker lookup and Yahoo Finance data download
|-- globals.py                  # Small filesystem/list helper functions
|-- Data/                       # Checked-in historical summary artifact(s), not full raw data
|-- Python_files/               # Older/simple copy of the original pipeline
|-- readme_project_summary.txt  # Short original project summary/results note
|-- ARCHITECTURE.md             # System design and data-flow notes
`-- AGENTS.md                   # Token-efficient navigation guide for future AI/code sessions
```

## Main Workflow

1. `Running_program.ExperimentRunner.load_or_ingest()` loads existing raw data or calls `Data_Ingestion.ingest_equity_data()`.
2. `Data_processing.compute_returns()` converts OHLCV prices into a MultiIndex feature frame with return and volume features.
3. `Data_processing.cross_sectional_signal()` builds per-date cross-sectional ranks from lookback returns, optionally inverted for mean reversion.
4. `Data_processing.backtest_long_short()` converts ranks to normalized long-short weights, applies rebalance controls, transaction costs, and daily next-close returns.
5. `Data_processing.run_and_record()` and `save_backtest_results()` persist run artifacts.
6. `ExperimentRunner.run_grid()` writes a grid summary and plots the best run by Sharpe.

## Outputs

Backtest runs write:

- `grid_summary.csv`
- `inputs/param_grid.json`
- copies of raw/processed/default signal CSVs when available
- per-run `results.pkl`
- per-run `stats.json`
- per-run `meta.json`
- per-run `port_ret.csv`
- per-run `cum_index.csv`
- source snapshots of key backtest functions
- `best_run_cumulative_return.png`

Important path note: root-level `Running_program.py` currently defines `PROJECT_ROOT` as the parent of the repository folder, so the root runner writes to `..\data` relative to this repo. The older `Python_files/Running_program.py` writes to the repository-level `data` directory instead.

## Current Research Summary

From `readme_project_summary.txt`:

- universe: top S&P 500 constituents by listed order from Wikipedia, with Yahoo Finance daily OHLCV prices
- signal: cross-sectional ranking by past `k`-day returns
- portfolio: normalized long-short weights from ranks
- costs: 5 bps per turnover
- prior reported best result: momentum, 252-day lookback, 10-day volatility window, `partial_rebalance = 0.18`, Sharpe around `0.75`, annualized return around `4.79%`

## Known Gaps

- No `requirements.txt`, environment file, or automated tests are present.
- `Python_files/` and root-level modules are similar but not identical; treat root-level modules as current unless you intentionally need the older script.
- `Data_Ingestion.ingest_equity_data()` has a local variable typo: it assigns `feature_list` when `features_list is None`, and currently returns all downloaded fields regardless.
- The root runner's `PROJECT_ROOT` points one level above the repository.
- Checked-in data is limited to summary artifacts; full raw data is expected to be regenerated or supplied locally.
