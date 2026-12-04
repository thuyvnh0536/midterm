# Group 10 research findings

## Measurement

Across 2,966 matched daily returns, **Steel L4** had the highest annualized sample volatility (28.80%) and **Consumer Goods L1** the lowest (15.75%). These estimates describe the entire observed sample.

Under the same training-sample GARCH-t specification, persistence was highest for **Banks L1** (0.9816, half-life 37.4 sessions) and lowest for **Real Estate L2** (0.9543, half-life 14.8 sessions). Persistence measures how slowly a variance shock decays, while sample volatility measures the overall scale of fluctuations.

## Sector interactions

The BIC-selected VAR lag was 0. The reported VAR(1) was stable. The Holm-adjusted Granger tests rejected 0 of 20 directed hypotheses at 5%. These tests concern predictive information in lagged returns.

The DCC fit reported a correlation quasi-log-likelihood improvement over CCC of 169.75 and a correlation decay coefficient sum of 0.9784. The likelihood comparison is descriptive. A DCC correlation describes conditional co-movement and leaves the channels behind that co-movement unidentified.

Among the ten matched pairs, the largest time-series standard deviation of estimated DCC correlation was for **Consumer Goods L1 and Real Estate L2** (0.125). Compare the 05-series regime and daily-correlation tables before discussing any stress episode.

The Bank–Real Estate conditional-correlation averages were 0.472 in Pre-COVID, 0.620 in Early COVID-19, 0.645 in Late-2022 financial stress. A shared exposure to financing conditions is one plausible channel for that movement. Investigating it requires dated credit, liquidity or property-finance indicators.

## Downside risk and statistical significance

On the GARCH-t holdout paths at 99%, **Technology L1** had the highest average VaR (4.67% log loss) and **Technology L1** the highest average ES (6.83% log loss). The 06-series tables give ranks by confidence level and method. Changes in rank reflect both volatility and tail shape.

With Gaussian GARCH, **Steel L4** had the highest average 99% ES (4.40%). Comparing the two fits shows why a sector risk ranking can depend on the innovation distribution.

The longest observed high-VaR spell was 25 trading sessions for **Consumer Goods L1**. The cutoffs are the sectors' own holdout 90th percentiles of GARCH-t 99% VaR. The duration comparison is retrospective and relative to each sector's usual risk level.

For annualized-volatility, the bootstrap rejected 10 of 10 at block length 20 and 9 of 10 at block length 40 after Holm correction at 5%. It uses matched training observations. Confidence intervals and the finite simulation resolution are in `07_cross_sector_bootstrap.csv`.

For GARCH-t persistence, the bootstrap rejected 0 of 10 at block length 20 and 0 of 10 at block length 40 after Holm correction at 5%. It uses matched training observations. Confidence intervals and the finite simulation resolution are in `07_cross_sector_bootstrap.csv`.

The QLIKE Diebold–Mariano tests rejected 0 of 50 comparisons after Holm adjustment. The QLIKE score rankings summarize observed performance. Use the tests to assess the uncertainty around those rankings.

The retrospective GARCH-t fits flagged a lack of mean reversion for Technology L1 in Post-COVID (2022+), Real Estate L2 in Post-COVID (2022+). These fits have no finite half-life under the reported specification.

The risk evaluation contains 80 sector–model–confidence results. At 99%, the lagged-hit DQ test rejected 13 of 40 testable paths at 5% before correction. With sparse tail hits, read the DQ, coverage and ES checks together with loss scores and their domain coverage.

## Interpreting the findings

A sector's volatility level, the persistence of a shock and the length of high-risk spells are distinct results. Use the paired bootstrap for cross-sector differences, the subperiod table for regime sensitivity and the forecast comparisons for performance in the holdout. The five baskets differ in ICB breadth and historical weights are unavailable. A mechanism remains a hypothesis until evidence tied to that mechanism is tested against dated sector results.

[Economic context, practical implications and sources](../economic_context.md)
