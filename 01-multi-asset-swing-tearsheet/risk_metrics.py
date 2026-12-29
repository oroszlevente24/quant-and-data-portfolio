"""
Trade-Level Risk, Drawdown & Tail-Concentration Diagnostics for MT5 Exports
Author: Levente Orosz

Evaluates strategy robustness independently of proprietary signal logic:
- Net Return, Profit Factor, Win Rate, Payoff Ratio, Expected Payoff
- Equity Curve, Maximum Relative Drawdown, Recovery Factor
- Maximum Consecutive Losing Streak (count and dollar impact)
- Tail-Risk Stress Test (net profit excluding single largest winning trade)
"""

import argparse
from pathlib import Path
import numpy as np
import pandas as pd


def load_mt5_trades(filepath: Path) -> pd.DataFrame:
    """
    Load closed trades either from a pre-cleaned CSV (with 'profit', 'commission', 'swap')
    or directly from a raw MetaTrader 5 Strategy Tester Excel export ('Deals' table).
    """
    if filepath.suffix.lower() == ".csv":
        df = pd.read_csv(filepath)
        df["net_pnl"] = df["profit"] + df.get("commission", 0.0) + df.get("swap", 0.0)
        return df

    # Raw MT5 Strategy Tester Excel export parsing
    df_rep = pd.read_excel(filepath, sheet_name=0)
    header_matches = df_rep.index[
        df_rep.apply(lambda row: "Direction" in row.values and "Commission" in row.values, axis=1)
    ]
    if len(header_matches) == 0:
        raise ValueError("Could not locate MT5 'Deals' header row containing Direction & Commission.")

    header_idx = header_matches[0]
    df_deals = df_rep.iloc[header_idx + 1 : -1].copy()
    df_deals.columns = df_rep.iloc[header_idx].values
    df_deals = df_deals[df_deals["Direction"].isin(["in", "out"])].copy()

    in_d = df_deals[df_deals["Direction"] == "in"].reset_index(drop=True)
    out_d = df_deals[df_deals["Direction"] == "out"].reset_index(drop=True)

    if len(in_d) != len(out_d):
        raise ValueError(f"Unbalanced MT5 fills: {len(in_d)} 'in' vs {len(out_d)} 'out' deals.")

    trades = pd.DataFrame({
        "profit": out_d["Profit"].astype(float),
        "commission": in_d["Commission"].astype(float) + out_d["Commission"].astype(float),
        "swap": out_d["Swap"].astype(float),
    })
    trades["net_pnl"] = trades["profit"] + trades["commission"] + trades["swap"]
    return trades


def max_losing_streak(pnl_series: pd.Series) -> tuple[int, float]:
    """Return longest consecutive losing trade count and its cumulative USD loss."""
    max_len = 0
    max_len_loss = 0.0
    curr_len = 0
    curr_loss = 0.0

    for pnl in pnl_series:
        if pnl < 0:
            curr_len += 1
            curr_loss += pnl
            if curr_len > max_len:
                max_len = curr_len
                max_len_loss = curr_loss
        else:
            curr_len = 0
            curr_loss = 0.0

    return max_len, round(max_len_loss, 2)


def compute_risk_metrics(trades_df: pd.DataFrame, initial_deposit: float = 10000.0) -> dict:
    """Calculate performance, drawdown, losing-streak, and tail-risk metrics."""
    pnl = trades_df["net_pnl"].dropna().reset_index(drop=True)
    total_trades = len(pnl)
    if total_trades == 0:
        raise ValueError("Trade dataset is empty.")

    wins = pnl[pnl > 0]
    losses = pnl[pnl < 0]

    net_profit = pnl.sum()
    gross_profit = wins.sum()
    gross_loss = abs(losses.sum())
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

    avg_win = wins.mean() if len(wins) else 0.0
    avg_loss = losses.mean() if len(losses) else 0.0
    payoff_ratio = avg_win / abs(avg_loss) if avg_loss < 0 else np.inf

    # Closed-trade equity curve & relative drawdown
    equity = initial_deposit + pnl.cumsum()
    running_peak = np.maximum(initial_deposit, equity.cummax())
    drawdown_usd = running_peak - equity
    drawdown_pct = (drawdown_usd / running_peak) * 100.0

    max_dd_usd = drawdown_usd.max()
    max_dd_pct = drawdown_pct.max()
    recovery_factor = net_profit / max_dd_usd if max_dd_usd > 0 else np.inf

    # Streak & tail-concentration diagnostics
    streak_count, streak_loss_usd = max_losing_streak(pnl)
    largest_win = pnl.max()
    largest_loss = pnl.min()
    top_win_share_pct = (largest_win / net_profit * 100.0) if net_profit > 0 else np.nan
    net_profit_ex_top1 = net_profit - largest_win

    return {
        "total_trades": total_trades,
        "net_profit_usd": round(net_profit, 2),
        "net_return_pct": round((net_profit / initial_deposit) * 100.0, 2),
        "profit_factor": round(profit_factor, 2),
        "win_rate_pct": round((len(wins) / total_trades) * 100.0, 2),
        "expected_payoff_usd": round(pnl.mean(), 2),
        "avg_win_usd": round(avg_win, 2),
        "avg_loss_usd": round(avg_loss, 2),
        "payoff_ratio": round(payoff_ratio, 2),
        "max_closed_dd_usd": round(max_dd_usd, 2),
        "max_closed_dd_pct": round(max_dd_pct, 2),
        "recovery_factor": round(recovery_factor, 2),
        "max_consecutive_losses": streak_count,
        "max_streak_loss_usd": streak_loss_usd,
        "largest_win_usd": round(largest_win, 2),
        "largest_loss_usd": round(largest_loss, 2),
        "top_win_share_of_net_pct": round(top_win_share_pct, 2),
        "net_profit_ex_largest_win_usd": round(net_profit_ex_top1, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute MT5 trade-level risk diagnostics.")
    parser.add_argument("filepath", type=Path, help="Path to MT5 Excel export (.xlsx) or trades CSV (.csv)")
    parser.add_argument("--deposit", type=float, default=10000.0, help="Initial deposit in USD (default: 10000)")
    args = parser.parse_args()

    trades = load_mt5_trades(args.filepath)
    metrics = compute_risk_metrics(trades, initial_deposit=args.deposit)

    print(f"\n=== Risk & Tail Diagnostics ({args.filepath.name}) ===")
    for key, value in metrics.items():
        print(f"{key:32s}: {value}")


if __name__ == "__main__":
    main()

