import requests
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta

BOT_TOKEN = "8676684186:AAFcyF0HtTs1OJ5B6IJSZKC6s4XjmvJKJP8"

CHAT_ID = "8614440597"
BUDGET = 800
LEVERAGE = 5

STOCKS = ["JSWSTEEL.NS", "TATASTEEL.NS", "RELIANCE.NS", "SBIN.NS", "HDFCBANK.NS", "ICICIBANK.NS", "TATAMOTORS.NS", "INFY.NS", "TCS.NS", "BHARTIARTL.NS", "ITC.NS", "PNB.NS", "SUZLON.NS", "ETERNAL.NS", "WIPRO.NS"]
CRYPTO = {"BTC-USD": "BITCOIN", "ETH-USD": "ETHEREUM"}

def send_tg(msg):
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)
    except Exception as e:
        print("TG Error:", e)

def get_df(sym, period="5d", interval="15m"):
    df = yf.download(sym, period=period, interval=interval, progress=False, auto_adjust=True)
    if df is None or df.empty or len(df) < 55:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df['E9'] = df['Close'].ewm(span=9, adjust=False).mean()
    df['E21'] = df['Close'].ewm(span=21, adjust=False).mean()
    df['E50'] = df['Close'].ewm(span=50, adjust=False).mean()
    diff = df['Close'].diff()
    rs = diff.where(diff > 0, 0).rolling(14).mean() / (-diff.where(diff < 0, 0)).rolling(14).mean().replace(0, np.nan)
    df['RSI'] = 100 - (100 / (1 + rs))
    tr = pd.concat([df['High'] - df['Low'], (df['High'] - df['Close'].shift()).abs(), (df['Low'] - df['Close'].shift()).abs()], axis=1).max(axis=1)
    df['ATR'] = tr.rolling(14).mean()
    return df

def run_crypto():
    for sym, name in CRYPTO.items():
        df = get_df(sym, "5d", "15m")
        if df is None: continue
        c, p = df.iloc[-2], df.iloc[-3]
        pr, rsi, atr = float(c['Close']), float(c['RSI']), float(c['ATR'])
        if c['E9'] > c['E21'] and pr > c['E50'] and 52 <= rsi <= 68 and p['E9'] <= p['E21']:
            send_tg(f"🚀 <b>CRYPTO BUY</b>\n🪙 {name} | Entry: ${pr:,.2f}\n🛑 SL: ${pr - 1.5*atr:,.2f} | 🎯 Tgt: ${pr + 2.5*atr:,.2f}\n📊 RSI: {rsi:.1f}")
        elif c['E9'] < c['E21'] and pr < c['E50'] and 32 <= rsi <= 48 and p['E9'] >= p['E21']:
            send_tg(f"🔻 <b>CRYPTO SELL</b>\n🪙 {name} | Entry: ${pr:,.2f}\n🛑 SL: ${pr + 1.5*atr:,.2f} | 🎯 Tgt: ${pr - 2.5*atr:,.2f}\n📊 RSI: {rsi:.1f}")

def run_india():
    for sym, (name, step) in {"^NSEI": ("NIFTY", 50), "^NSEBANK": ("BANKNIFTY", 100)}.items():
        df = get_df(sym, "5d", "5m")
        if df is None: continue
        c, p = df.iloc[-2], df.iloc[-3]
        pr, rsi, atr = float(c['Close']), float(c['RSI']), float(c['ATR'])
        atm = int(round(pr / step) * step)
        if c['E9'] > c['E21'] and pr > c['E50'] and 55 <= rsi <= 70 and p['E9'] <= p['E21']:
            send_tg(f"📈 <b>{name} {atm} CE BUY</b>\nSpot: {pr:.1f} | SL: {pr - 1.2*atr:.1f} | Tgt: {pr + 2*atr:.1f}")
        elif c['E9'] < c['E21'] and pr < c['E50'] and 30 <= rsi <= 45 and p['E9'] >= p['E21']:
            send_tg(f"📉 <b>{name} {atm} PE BUY</b>\nSpot: {pr:.1f} | SL: {pr + 1.2*atr:.1f} | Tgt: {pr - 2*atr:.1f}")

    for sym in STOCKS:
        df = get_df(sym, "5d", "15m")
        if df is None: continue
        c, p = df.iloc[-2], df.iloc[-3]
        pr, rsi, atr = float(c['Close']), float(c['RSI']), float(c['ATR'])
        qty = max(1, int((BUDGET * LEVERAGE) // pr))
        if qty * pr > BUDGET * LEVERAGE: continue
        name = sym.replace(".NS", "")
        if c['E9'] > c['E21'] and pr > c['E50'] and 54 <= rsi <= 68 and p['E9'] <= p['E21']:
            send_tg(f"⚡ <b>INTRADAY BUY: {name}</b>\nQty: {qty} | Entry: ₹{pr:.2f}\n🛑 SL: ₹{pr - 1.5*atr:.2f} | 🎯 Tgt: ₹{pr + 2.2*atr:.2f}")
        elif c['E9'] < c['E21'] and pr < c['E50'] and 32 <= rsi <= 46 and p['E9'] >= p['E21']:
            send_tg(f"🔻 <b>INTRADAY SELL: {name}</b>\nQty: {qty} | Entry: ₹{pr:.2f}\n🛑 SL: ₹{pr + 1.5*atr:.2f} | 🎯 Tgt: ₹{pr - 2.2*atr:.2f}")

if __name__ == "__main__":
    ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    print("Running Master Algo at", ist.strftime("%H:%M:%S IST"))
    run_crypto()
    mins = ist.hour * 60 + ist.minute
    if ist.weekday() < 5 and (9 * 60 + 20) <= mins <= (15 * 60 + 15):
        run_india()
    print("Scan Complete!")
