# Architecture

This branch is a compact research backtester rather than a packaged application. The design is script-first: root-level modules are imported directly by `Running_program.py`, and experiment outputs are written as CSV/JSON/pickle artifacts.

## High-Level Flow

```text
Yahoo Finance + Wikipedia
        |
        v
Data_Ingestion.ingest_equity_data()
        |
        v
raw OHLCV MultiIndex DataFrame
        |
        v
Data_processing.compute_returns()
        |
        v
feature MultiIndex DataFrame
        |
        v
Data_processing.cross_sectional_signal()
        |
        v
date x ticker rank/signal DataFrame
        |
        v
Data_processing.backtest_long_short()
        |
        v
returns, weights, turnover, costs, stats
        |
        v
Data_processing.save_backtest_results()
```

## Module Responsibilities

### `Running_program.py`

Current main entry point for root-level execution.

Key objects:

- `StrategyConfig`: small dataclass grouping signal, trading, and metadata parameters.
- `expand_grid(param_grid)`: expands grid parameters using `globals.listify()`.
- `ExperimentRunner`: orchestrates data loading, feature generation, signal generation, grid runs, and summary output.

Important methods:

- `load_or_ingest()`: loads `1_raw_data.csv` or downloads via Yahoo Finance.
- `process_data()`: calls `compute_returns()` and saves processed CSV.
- `make_signals()`: calls `cross_sectional_signal()` and saves signal CSV.
- `_save_grid_inputs()`: snapshots grid inputs under `inputs/`.
- `run_grid()`: loops parameter combinations, runs backtests, writes `grid_summary.csv`, and plots the best Sharpe run.

Default grid lives under `if __name__ == "__main__":`.

### `Data_Ingestion.py`

External data boundary.

Functions:

- `read_html_with_ua(url)`: reads HTML tables with a browser-like user agent.
- `get_top_market_cap_tickers(n)`: pulls symbols from Wikipedia's S&P 500 constituents table.
- `get_stock_prices(start_date, list_of_tickers, end_date_back=0)`: downloads OHLCV data with `yfinance.download()`.
- `get_date_n_days_ago_str(n)`: returns a `YYYY-MM-DD` start date.
- `ingest_equity_data(...)`: selects tickers and downloads price data.

Expected raw data shape is the yfinance multi-ticker format: top-level fields such as `Open`, `High`, `Low`, `Close`, `Volume`; second-level columns are tickers.

### `Data_processing.py`

Core research logic.

Feature engineering:

- `compute_returns(df, vol_window=20, eps=1e-8)` returns a MultiIndex DataFrame containing raw OHLCV fields plus:
  - `r_cc`: close-to-close log return
  - `r_on`: overnight log return
  - `r_oo`: open-to-open log return
  - `r_oc`: open-to-close log return
  - `r_ho`, `r_hc`, `r_lo`, `r_lc`, `r_hl`: intraday/range log measures
  - `vol_norm`: log-volume surprise against rolling mean log volume

Signals:

- `cross_sectional_signal(returns, kind="mean_reversion", lookback=5, vol_window=20, ranking_method="percentile")`
- Uses rolling summed `r_cc` divided by rolling volatility.
- `kind="mean_reversion"` negates the signal; `kind="momentum"` keeps the sign.
- `ranking_method="percentile"` returns percentile ranks per date.
- `ranking_method="zscore"` calls `weights_zscore()` directly and returns normalized z-score weights rather than percentile ranks.

Backtest:

- `backtest_long_short(...)` converts ranks to weights using `weights_proportional_centered()`.
- Returns are applied to next day's close-to-close simple return converted from log return.
- Costs are proportional to daily turnover: `turnover * tc_bps / 10000`.
- Rebalance controls:
  - `rebalance_every_n_days`
  - `no_trade_band`
  - `partial_rebalance`
  - `min_trade_size`

Persistence:

- `run_and_record(...)` runs one parameter combination and returns a summary row.
- `save_backtest_results(...)` writes `results.pkl`, `stats.json`, `meta.json`, and source snapshots.

### `globals.py`

Small helpers:

- `save_fullscreen_figure(...)`
- `create_check_folder(...)`
- `find_script_directory()`
- `listify(x)`

## Data Contracts

### Raw OHLCV

Expected columns:

```text
MultiIndex level 0: Open, High, Low, Close, Volume
MultiIndex level 1: ticker symbols
Index: dates
```

Loaded from CSV using:

```python
pd.read_csv(path, header=[0, 1], index_col=0, parse_dates=True)
```

### Processed Features

Expected columns:

```text
MultiIndex level 0: Open, High, Low, Close, Volume, r_cc, r_on, r_oo, r_oc, r_ho, r_hc, r_lo, r_lc, r_hl, vol_norm
MultiIndex level 1: ticker symbols
Index: dates sorted ascending
```

### Signals

Expected shape:

```text
Index: same dates as processed features
Columns: tickers
Values: percentile ranks or normalized z-score-style weights, depending on ranking_method
```

### Backtest Results

`backtest_long_short()` returns a dictionary with:

```text
port_ret
port_ret_net
returns_next_simple
contributions
cum_index
weights
turnover
tc
stats
```

`stats` contains:

```text
ann_return
ann_vol
sharpe
max_drawdown
hit_rate
net_hit_rate
```

## Directory and Path Behavior

The branch currently contains both `Data/` and code that writes to `data`.

On Windows this is effectively the same name inside a single folder, but root-level `Running_program.py` has another important quirk:

```python
PROJECT_ROOT = os.path.join(os.path.dirname(__file__), os.path.pardir)
BASE_DATA_DIR = os.path.join(PROJECT_ROOT, "data")
```

Because `Running_program.py` is already in the repo root, this resolves to the parent folder of the repo, not the repo itself. In this clone, that means root runs write to:

```text
C:\Quant_Practice_Repos\data
```

The older `Python_files/Running_program.py` resolves its parent from `Python_files/`, so it writes to repository-level data:

```text
C:\Quant_Practice_Repos\Self_Directed_Projects_2025_01_27_Quant_Backtester\data
```

Document this before changing it, because existing output paths in `Data/backtest_grid_summary_mean_reversion.csv` reference the older OneDrive clone location.

## Current vs Legacy Code

Treat root-level modules as current:

```text
Running_program.py
Data_processing.py
Data_Ingestion.py
globals.py
```

Treat `Python_files/` as a legacy/simple copy:

- `Python_files/Running_program.py` has a single-run `main()` workflow.
- Root `Running_program.py` has `ExperimentRunner`, grid execution, input snapshots, and best-run plotting.
- Root `Data_processing.py` adds rebalance controls, `run_and_record()`, `ranking_method`, and additional summary handling.

## External Dependencies and Side Effects

Network:

- Wikipedia HTML table read for S&P 500 symbols.
- Yahoo Finance download through `yfinance`.

Filesystem:

- Raw, processed, and signal CSVs.
- Experiment directories and summaries.
- Pickled result dictionaries.
- Matplotlib PNG plots.

No database, API server, package installer metadata, or automated test runner is present.

## Extension Points

Add new signal logic in `Data_processing.cross_sectional_signal()` or as a separate signal function called by `ExperimentRunner.make_signals()`.

Add new weighting logic near:

- `weights_proportional_centered()`
- `weights_threshold()`
- `weights_zscore()`

Add new grid parameters in the `param_grid` block in `Running_program.py`. To route a parameter into signal construction instead of trading controls, include its name in `signal_param_names` when calling `run_grid()`.

Add new run-level metrics in `Data_processing.backtest_long_short()` under `results["stats"]`, then expose them in `run_and_record()` if they should appear in `grid_summary.csv`.
