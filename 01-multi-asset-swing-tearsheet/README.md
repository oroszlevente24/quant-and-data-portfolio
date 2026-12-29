# Multi-Asset Swing Strategy — Out-of-Sample Validation

> **[View Full 1-Page Executive Tear Sheet (PDF)](./Multi_Asset_Swing_TearSheet.pdf)**

## Research Architecture (Cross-Platform Validation)
Systematic 4-symbol swing framework covering **US100, US500, GER50, and XAUUSD** ($10,000 annual base deposit). To prevent single-engine bias and optimizer curve-fitting, research and validation were strictly separated across platforms and time periods:
* **Phase 1 — In-Sample Research (2022–2024):** Strategy rules and risk sizing developed in an independent Python research workflow on downloaded historical datasets.
* **Phase 2 — Blind Out-of-Sample Audit (2025–2026):** Frozen parameters ported directly to **MetaTrader 5 Strategy Tester** (100% history quality, 99.1M total ticks) across two unseen calendar years with zero re-optimization.

*(Proprietary entry/exit rules and live execution credentials are intentionally omitted. See `risk_metrics.py` for trade-level drawdown and tail-concentration diagnostics.)*

## Blind Out-of-Sample Summary (MT5 Strategy Tester)

| Metric ($10,000 Annual Base) | 2025 Blind OOS | 2026 Blind OOS | 2025–2026 Combined* |
| :--- | :---: | :---: | :---: |
| **Total Net Profit** | **+$4,348.25 (+43.48%)** | **+$3,145.89 (+31.46%)** | **+$7,494.14 (+74.94%)** |
| **Profit Factor** | **1.79** | **1.69** | **1.75** |
| **Max Equity Drawdown** | **5.27%** ($725.66) | **6.68%** ($751.44) | **6.68% peak** |
| **Recovery Factor** | 5.99 | 4.19 | — |
| **Total Trades (L / S)** | 309 (151L / 158S) | 275 (130L / 145S) | **584** (281L / 303S) |
| **Win Rate** | 38.51% | 38.55% | **38.53%** |
| **Avg Win / Avg Loss** | $82.71 / -$28.92 (2.86:1) | $72.46 / -$26.83 (2.70:1) | **$77.88 / -$27.94 (2.79:1)** |
| **Expected Payoff / Trade** | $14.07 | $11.44 | **$12.83** |
| **Largest Win / Loss** | $706.09 / -$52.12 | $671.77 / -$51.85 | $706.09 / -$52.12 |
| **Max Consecutive Losses** | 14 (-$216.96) | 14 (-$255.05) | 14 trades |
| **Simulated Ticks** | 34.52M | 64.58M | **99.10M** |

*\*Combined column aggregates two independent $10,000 annual OOS runs (uncompounded).*

## Key Risk Takeaways
* **Loss Discipline:** Max single-trade loss capped near -$52 (~0.5% of base capital), keeping 14-trade losing streaks under 3% drawdown.
* **Tail-Risk Stress Test:** Even after removing the single largest winner in each year ($706.09 in 2025; $671.77 in 2026), net profitability remains strongly positive (+$3,642 and +$2,474).
* **Metric Caveat:** MT5's built-in Sharpe Ratio (6.41 / 4.67) reflects trade-level dispersion rather than annualized daily portfolio returns; drawdown and Recovery Factor serve as primary risk anchors.
