import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# ============== STRATEGY FUNCTIONS ==============
def get_key_levels(df):
    """Mark previous session, 1H, and 4H highs/lows"""
    levels = []
    # Previous day high/low
    daily = df.resample("1D").agg({"High": "max", "Low": "min"})
    for t, row in daily.iterrows():
        levels.append(("Prev High", t, row["High"]))
        levels.append(("Prev Low", t, row["Low"]))
    return levels

def find_trades(df, levels):
    """Very simple version of the strategy"""
    trades = []
    for label, t, level in levels:
        # Did price sweep the level?
        swept = (df["High"] > level) & (df["Low"] < level)
        sweep_points = df[swept]
        for idx in sweep_points.index:
            # Fake confirmation: enter trade at sweep close
            entry = df.loc[idx, "Close"]
            direction = "BUY" if entry > level else "SELL"
            sl = df.loc[idx, "Low"] if direction == "BUY" else df.loc[idx, "High"]
            tp = level  # simple target back to key level
            trades.append({
                "time": idx,
                "direction": direction,
                "entry": entry,
                "sl": sl,
                "tp": tp
            })
    return pd.DataFrame(trades)

# ============== STREAMLIT UI ==============
st.title("📊 Key Levels Trading AI")
st.write("A simplified AI that marks key levels, finds sweeps, and shows potential trades.")

symbol = st.text_input("Enter symbol (Yahoo Finance format):", "BTC-USD")
tf = st.selectbox("Select timeframe:", ["5m", "15m", "1h", "4h", "1d"])
days = st.slider("How many past days of data?", 10, 200, 60)

if st.button("Run Strategy"):
    st.write(f"Fetching {symbol} data...")
    df = yf.download(symbol, period=f"{days}d", interval=tf)
    if df.empty:
        st.error("No data found. Try another symbol or timeframe.")
    else:
        df.index = pd.to_datetime(df.index)

        # Step 1: Find levels
        levels = get_key_levels(df)

        # Step 2: Find trades
        trades = find_trades(df, levels)

        # Plot chart
        fig, ax = plt.subplots(figsize=(12,6))
        ax.plot(df.index, df["Close"], label="Price")
        for lbl, t, lvl in levels:
            ax.axhline(lvl, linestyle="--", alpha=0.3, label=lbl)
        for _, row in trades.iterrows():
            color = "green" if row["direction"] == "BUY" else "red"
            ax.scatter(row["time"], row["entry"], color=color, marker="^" if color=="green" else "v")
        ax.set_title(f"{symbol} Price with Key Levels & Trades")
        ax.legend()
        st.pyplot(fig)

        # Show trades
        st.subheader("📋 Trades Found")
        st.dataframe(trades)
