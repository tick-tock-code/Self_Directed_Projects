# Research Hypotheses and Future Experiments

Living plan for the next quant RNN research steps. The current active target remains one-day forward return.

## Current Hypotheses

### Weak But Real Ranking Signal

The best LSTM run showed positive validation and test daily IC near `0.03`. That suggests the model may contain weak cross-sectional ranking signal. The signal is not yet clean enough to treat as robust.

### Seed Instability

Single neural-network runs can look good or bad because of initialization, minibatch order, and dropout randomness. Repeat seeds are needed before trusting one configuration.

### Brittle Trading Rule Conversion

Validation rank long-short Sharpe was negative while test rank Sharpe was positive. Z-score was more consistent. This suggests rank long-short is more path-dependent and sensitive to tail names in a top-50 universe.

### Redundant Or Noisy Inputs

The current feature set contains many overlapping OHLC return transforms. Feature ablation should test whether simpler inputs produce more stable ranking signal.

### Sequence Length Mismatch

The current 60-day sequence may not match the timescale of the signal. Shorter windows may avoid stale information; longer windows may capture regime or trend context.

### Architecture Mismatch

LSTM is currently the best candidate, but TCN or simpler models may handle noisy daily returns better. More complex architectures should wait until seed stability and feature ablation are clearer.

### Static Split And Regime Dependence

One train/validation/test split can be regime-specific. Walk-forward retraining is needed before making stronger claims.

## Experiment 1: Seed Stability

Goal: test whether the current best LSTM result survives random initialization.

Config:

```text
model=lstm
learning_rate=1e-5
hidden_size=64
num_layers=2
weight_decay=0.0
sequence_length=60
batch_size=128
dropout=0.2
selection_metric=val_daily_ic
```

Primary metrics:

```text
mean/std validation daily IC
mean/std validation z-score Sharpe
mean/std monotonic_spread
test once only after seed set is selected
```

Decision rule: a configuration is credible only if IC and monotonic spread are positive across most seeds.

## Experiment 2: Feature Ablation

Goal: test whether simpler or more targeted feature groups generalize better than the full OHLC feature set.

Feature sets:

```text
all:
r_cc,r_on,r_oo,r_oc,r_ho,r_hc,r_lo,r_lc,r_hl,vol_norm

close_only:
r_cc

session_split:
r_on,r_oc

range_volume:
r_hl,vol_norm

intraday_geometry:
r_on,r_oc,r_ho,r_hc,r_lo,r_lc,r_hl,vol_norm
```

Decision rule: prefer feature sets with positive validation daily IC, positive monotonic spread, and consistent z-score Sharpe. Do not select by test.

## Experiment 3: Sequence Length

Goal: identify whether the signal lives at shorter or longer horizons than 60 trading days.

Grid:

```text
sequence_length=20,60,120,252
model=lstm
hidden_size=64
num_layers=2
learning_rate=1e-5
weight_decay=0.0 or best from feature ablation
```

Decision rule: prefer the shortest sequence length that gives stable IC and monotonicity. Treat 252-day sequences cautiously because they reduce samples and increase training burden.

## Experiment 4: Walk-Forward

Goal: test whether the selected static-split configuration repeats across market regimes.

Suggested command shape:

```powershell
C:\ProgramData\anaconda3\envs\torch_env2\python.exe -m quant_rnn walk-forward --models lstm --initial-train-years 3 --val-years 1 --test-years 1 --step-years 1 --sequence-length 60 --learning-rate 1e-5 --hidden-size 64 --num-layers 2 --dropout 0.2 --weight-decay 0.0 --selection-metric val_daily_ic
```

Decision rule: require positive average fold IC and avoid one-fold-only performance.

## Experiment 5: Architecture Comparison

Goal: test whether the current LSTM shape is actually the right model family.

Near-term comparison:

```text
lstm
rnn
tcn
```

Hold fixed:

```text
feature set from Experiment 2
sequence length from Experiment 3
learning rate and regularization from prior experiments
```

Deferred comparisons:

```text
GRU
Transformer encoder
linear/ridge/elastic net
tree models on lag features
```

Decision rule: prefer architectures with stable IC and monotonicity over higher one-off Sharpe.
