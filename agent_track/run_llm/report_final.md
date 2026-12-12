# User-Approved Report · Group 10

Approved version based on the audited draft. All figures below are retrieved from the blackboard.
See the machine-readable data in `results.json` and the audit trail in `trace.jsonl`.

## Data Sources and Out-of-Sample Design

FiinProX industries include Banks L1, Technology L1, Consumer Goods L1, Real Estate L2, Steel L4.
2,966 synchronized return observations from 2015-01-06 to 2026-11-20. Split chronologically into 2,224 training observations and 742 testing observations. The training set ends on 2023-11-27. The first forecast is 2023-11-28.
A window of 1,000 observations, with refitting every 20 observations. One-period VaR and ES at the 99% and 95% confidence levels.
Source of variance estimation and forecasting: live rolling fits.

## EDA and Training-Set Selection

| Sector | JB p | ARCH-LM p | Excess Kurtosis | Suggested Distribution | ARMA | BIC-Selected Model | BIC | Persistence |
|---|---:|---:|---:|---|---|---|---:|---:|
| Banks L1 | 7.36e-198 | 1.29e-45 | 3.014 | t | ARMA(0,0) | EGARCH-t | 7816.82 | 0.9643 |
| Technology L1 | 0 | 1.59e-36 | 4.067 | t | ARMA(0,0) | GJR-t | 7187.42 | 0.9662 |
| Consumer Goods L1 | 0 | 9.8e-36 | 3.995 | t | ARMA(1,0) | EGARCH-t | 5800.89 | 0.9206 |
| Real Estate L2 | 6.05e-242 | 5.47e-56 | 3.370 | t | ARMA(1,0) | EGARCH-t | 6931.66 | 0.9368 |
| Steel L4 | 3.99e-56 | 6.09e-47 | 1.651 | t | ARMA(0,1) | GJR-t | 8766.05 | 0.9710 |

## Intersectoral Dependence

The VAR(1) analysis has a spectral radius of 0.087. DCC adds a correlation parameter sum of 0.9784 and increases the log-likelihood relative to CCC by 169.74 points. These statistics describe the degree of intersectoral dependence and predictability.

## VaR, ES, and Backtesting of Selected Candidates

| Sector | Model | Level | Mean VaR (%) | Mean ES (%) | Hits | Expected Hits | UC p | IND p | CC p | Quantile Loss | FZ0 | Basel |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Banks L1 | EGARCH-t | 99% | 3.22 | 4.50 | 7 | 7.42 | 0.876 | 0.715 | 0.924 | 0.0548 | 1.7321 | Green |
| Banks L1 | EGARCH-t | 95% | 1.81 | 2.74 | 33 | 37.10 | 0.482 | 0.241 | 0.393 | 0.1477 | 1.0376 | — |
| Technology L1 | GJR-t | 99% | 4.65 | 6.77 | 6 | 7.42 | 0.588 | 0.754 | 0.822 | 0.0565 | 1.7615 | Green |
| Technology L1 | GJR-t | 95% | 2.51 | 3.95 | 41 | 37.10 | 0.518 | 0.028 | 0.073 | 0.1815 | 1.2879 | — |
| Consumer Goods L1 | EGARCH-t | 99% | 2.25 | 3.02 | 6 | 7.42 | 0.588 | 0.754 | 0.822 | 0.0375 | 1.3079 | Green |
| Consumer Goods L1 | EGARCH-t | 95% | 1.32 | 1.93 | 31 | 37.10 | 0.291 | 0.548 | 0.478 | 0.1015 | 0.6435 | — |
| Real Estate L2 | EGARCH-t | 99% | 4.28 | 5.72 | 7 | 7.42 | 0.876 | 0.715 | 0.924 | 0.0585 | 1.7488 | Green |
| Real Estate L2 | EGARCH-t | 95% | 2.52 | 3.66 | 35 | 37.10 | 0.721 | 0.567 | 0.797 | 0.1898 | 1.2422 | — |
| Steel L4 | GJR-t | 99% | 4.35 | 5.81 | 7 | 7.42 | 0.876 | 0.715 | 0.924 | 0.0618 | 1.8429 | Green |
| Steel L4 | GJR-t | 95% | 2.58 | 3.73 | 21 | 37.10 | 0.003 | 0.621 | 0.012 | 0.1767 | 1.2458 | — |

This table displays candidates selected from the training set. Read all methods and both confidence levels in the `backtests` section of `results.json`. Basel is calculated only for 99% VaR over the final 250 observations. The tests and loss functions evaluate out-of-sample forecasts.

## Critique and Revisions

Revision round 1 reused the EDA recommendations, selected candidates, and reran VaR/ES and backtesting.
- Banks L1: GARCH-n → EGARCH-t.
- Technology L1: GARCH-n → GJR-t.
- Consumer Goods L1: GARCH-n → EGARCH-t.
- Real Estate L2: GARCH-n → EGARCH-t.
- Steel L4: GARCH-n → GJR-t.

| Check | Status | Details |
|---|---|---|
| `sample` | Pass | Verify all five sectors, the number of observations, the synchronized timeline, and the estimation window. |
| `coverage_grid` | Pass | The same out-of-sample sample is used for every sector, model, and confidence level. Check ES, VaR, and exceedance flags. |
| `no_lookahead` | Pass | Forecasts use information available up to the immediately preceding session. The refit schedule, window, and observed losses match the original data. |
| `selected_fit` | Pass | The selected model has valid estimates and a decaying variance shock. |
| `tail_distribution` | Pass | The selected model's error distribution matches the heavy-tail signal from the training data. |
| `selected_forecasts` | Pass | The selected model matches the flags in the forecast and backtest tables. |
| `basel_zone` | Pass | Check the Basel red zone for the selected model at 99%. |
| `backtest_minimum` | Warning | Check whether at least one method passes the Kupiec UC test for each sector and confidence level. Keep the experimental warning to avoid re-selecting the model based on the test set. Related sectors include Steel L4 · 95%. |

Retain all backtesting warnings in the report. Collect additional data and test a new design on an independent sample if reassessment of the rejected results is necessary.
