# M1 EUR/USD Market Microstructure & Prop-Firm Risk Econometrics

**Context:** BME BSc Research Project (2026) — Empirical study on why tight-stop M1 FX scalping lacks a mathematical edge under prop-firm cost and drawdown constraints (5% daily / 10% total drawdown).

## Dataset & Methodology
* **Market Data:** 99,880 one-minute (M1) EUR/USD bars (FTMO CET server time, Jul–Oct 2026) with tick volume and variable spread.
* **Control Strategy Log:** 11,054 raw MT5 Strategy Tester fills paired into **5,527 closed trades** using a neutral baseline Moving Average EA to isolate pure microstructure & cost effects.
* **Tools:** Python (`pandas`, `numpy`, `openpyxl`) for ETL and feature engineering (`clean_m1_ftmo.py`); `gretl` for multivariate **OLS regression with White HC1 heteroskedasticity-robust standard errors**.

## Key Empirical Findings

### 1. Intraday Liquidity & Spread Drag (N = 99,880 M1 Bars)
| Session (CET) | Avg Volatility (pip) | Avg Spread (pip) | Max Spread (pip) | Cost / Move Ratio |
| :--- | :---: | :---: | :---: | :---: |
| Midnight Rollover (00:00–01:00) | 0.56 | 3.28 | 8.40 | **585.7%** |
| Asian Session | 0.68 | 0.06 | 1.20 | 8.8% |
| London Morning | 1.18 | 0.02 | 0.45 | 1.7% |
| **London–NY Overlap (15:00–18:59)** | **1.76** | **0.02** | **1.40** | **1.2%** |
| NY Evening | 0.96 | 0.05 | 2.80 | 5.2% |

### 2. Hidden Micro-Lot Rounding Penalty (FTMO $5/lot Round-Turn)
* Standard 0.10–1.00 lot orders incur an effective commission of **0.50 pip**.
* On **0.01-lot** micro orders, per-side 1-cent upward rounding ($0.025 → $0.03 × 2 = $0.06) raises effective cost to **0.60 pip (+20.0% hidden fee drag)**.

### 3. HC1-Robust OLS Regression Highlights (N = 5,527 Trades, Dep. Var: `Net_Profit_USD`)
* **Baseline Intercept ($\beta_0 = -0.8734$, $p < 0.0001$):** Fixed commissions and spreads consume **>75%** of gross gains on M1, turning a neutral baseline significantly negative.
* **Rollover Window ($\beta_2 = -1.0930$, $p < 0.0001$):** Opening trades during low-liquidity rollover hours causes an additional statistically significant drop in net expectancy.
* **Direction (`D_Long`, $p = 0.7948$) & Duration ($p = 0.6806$):** Statistically insignificant, confirming M1 directional noise.
* *Methodological note:* `clean_m1_ftmo.py` also outputs pip-normalized returns (`Net_Pips`) alongside `Net_Profit_USD` to separate nominal position-size scaling from per-pip cost efficiency.
