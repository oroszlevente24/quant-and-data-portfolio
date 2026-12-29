"""
M1 EUR/USD Market Microstructure & FTMO Trade Log ETL Pipeline
Author: Levente Orosz (BME BSc Research Project, 2026)

Description:
1. Cleans raw MetaTrader 5 M1 OHLC + spread data (99,880 bars) and labels CET liquidity sessions.
2. Parses raw MT5 Strategy Tester Excel exports (11,054 raw deals -> 5,527 paired round-turn trades).
3. Computes USD and pip-normalized net returns, micro-lot commission rounding drag, and
   dummy variables for HC1-robust OLS regression in gretl.
4. Exports a gretl-ready CSV and a multi-sheet analytical Excel workbook.
"""

from pathlib import Path
import numpy as np
import pandas as pd


def process_m1_bars(csv_path: Path) -> pd.DataFrame:
    """Load MT5 tab-separated M1 bars and engineer volatility, spread, and session features."""
    df_m1 = pd.read_csv(csv_path, sep="\t")
    df_m1.columns = [
        "Date", "Time", "Open", "High", "Low", "Close",
        "TickVol", "Vol", "Spread_Points",
    ]

    df_m1["Datetime"] = pd.to_datetime(
        df_m1["Date"] + " " + df_m1["Time"], format="%Y.%m.%d %H:%M:%S"
    )
    df_m1["Hour"] = df_m1["Datetime"].dt.hour
    df_m1["Vt_pip"] = (df_m1["High"] - df_m1["Low"]) * 10000.0
    df_m1["Body_pip"] = (df_m1["Close"] - df_m1["Open"]).abs() * 10000.0
    df_m1["Spread_pip"] = df_m1["Spread_Points"] / 10.0

    conditions = [
        df_m1["Hour"] == 0,
        df_m1["Hour"].between(1, 8),
        df_m1["Hour"].between(9, 14),
        df_m1["Hour"].between(15, 18),
        df_m1["Hour"] >= 19,
    ]
    choices = [
        "1_Rollover_00",
        "2_Asian_01_08",
        "3_London_AM_09_14",
        "4_London_NY_Overlap_15_18",
        "5_NY_Evening_19_23",
    ]
    df_m1["Session"] = np.select(conditions, choices, default="Other")
    return df_m1


def parse_mt5_deals(report_xlsx_path: Path, sheet_name: str = "Sheet1") -> pd.DataFrame:
    """
    Dynamically locate the 'Deals' table inside an MT5 Strategy Tester Excel export,
    pair sequential 'in'/'out' fills into round-turn trades, and build OLS features.
    """
    df_rep = pd.read_excel(report_xlsx_path, sheet_name=sheet_name)

    # Locate the Deals header row dynamically instead of relying on a hardcoded row index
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

    # Data-integrity guard: single-position EA expects 1-to-1 entry/exit pairing
    if len(in_d) != len(out_d):
        raise ValueError(f"Unbalanced fills detected: {len(in_d)} 'in' vs {len(out_d)} 'out' deals.")

    trades = pd.DataFrame({
        "Trade_ID": np.arange(1, len(in_d) + 1),
        "Open_Time": pd.to_datetime(in_d["Time"], format="%Y.%m.%d %H:%M:%S"),
        "Close_Time": pd.to_datetime(out_d["Time"], format="%Y.%m.%d %H:%M:%S"),
        "Type": in_d["Type"].astype(str).str.lower(),
        "Volume": in_d["Volume"].astype(float),
        "Open_Price": in_d["Price"].astype(float),
        "Close_Price": out_d["Price"].astype(float),
        "Comm_In_USD": in_d["Commission"].astype(float),
        "Comm_Out_USD": out_d["Commission"].astype(float),
        "Swap_USD": out_d["Swap"].astype(float),
        "Gross_Profit_USD": out_d["Profit"].astype(float),
        "Balance_USD": out_d["Balance"].astype(float),
    })

    # Cost, duration, and pip-normalized profitability metrics
    trades["Total_Comm_USD"] = trades["Comm_In_USD"] + trades["Comm_Out_USD"]
    trades["Net_Profit_USD"] = (
        trades["Gross_Profit_USD"] + trades["Total_Comm_USD"] + trades["Swap_USD"]
    )
    trades["Duration_Min"] = (
        (trades["Close_Time"] - trades["Open_Time"]).dt.total_seconds() / 60.0
    )
    trades["Gross_Pips"] = np.where(
        trades["Type"] == "buy",
        (trades["Close_Price"] - trades["Open_Price"]) * 10000.0,
        (trades["Open_Price"] - trades["Close_Price"]) * 10000.0,
    )
    pip_value_usd = trades["Volume"] * 10.0
    trades["Comm_Pips"] = trades["Total_Comm_USD"] / pip_value_usd
    trades["Net_Pips"] = trades["Gross_Pips"] + trades["Comm_Pips"] + (trades["Swap_USD"] / pip_value_usd)

    # Econometric dummy variables for HC1-robust OLS in gretl
    trades["Open_Hour"] = trades["Open_Time"].dt.hour
    trades["D_Overlap"] = trades["Open_Hour"].between(15, 18).astype(int)
    trades["D_Rollover"] = trades["Open_Hour"].isin([0, 23]).astype(int)
    trades["D_MicroLot"] = np.isclose(trades["Volume"], 0.01).astype(int)
    trades["D_Long"] = (trades["Type"] == "buy").astype(int)

    return trades


def export_outputs(df_m1: pd.DataFrame, trades: pd.DataFrame, out_dir: Path) -> None:
    """Export gretl CSV and structured multi-sheet Excel summary workbook."""
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_out = out_dir / "Gretl_OLS_Regression_5527_Trades.csv"
    xlsx_out = out_dir / "EURUSD_M1_Econometric_Study_2026.xlsx"

    trades.to_csv(csv_out, index=False)

    with pd.ExcelWriter(xlsx_out, engine="openpyxl") as writer:
        (
            df_m1.groupby("Session")[["Vt_pip", "Spread_pip", "TickVol"]]
            .agg(["count", "mean", "std", "max"])
            .to_excel(writer, sheet_name="1_Session_Seasonality")
        )
        (
            trades.groupby("Volume")[["Total_Comm_USD", "Comm_Pips", "Gross_Pips", "Net_Pips"]]
            .agg(["count", "mean"])
            .to_excel(writer, sheet_name="2_Lot_Rounding_Analysis")
        )
        trades.to_excel(writer, sheet_name="3_OLS_Dataset_5527_Trades", index=False)
        df_m1.head(50000).to_excel(writer, sheet_name="4_M1_Sample_Bars", index=False)

    print(f"Exported gretl dataset: {csv_out}")
    print(f"Exported Excel workbook: {xlsx_out}")


if __name__ == "__main__":
    DATA_DIR = Path("data")
    OUTPUT_DIR = Path("output")

    m1_df = process_m1_bars(DATA_DIR / "eurusd_m1_raw.csv")
    trades_df = parse_mt5_deals(DATA_DIR / "mt5_report_tester.xlsx")
    export_outputs(m1_df, trades_df, OUTPUT_DIR)
