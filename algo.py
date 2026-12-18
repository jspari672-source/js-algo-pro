import yfinance as yf
import pandas as pd
import requests
from datetime import datetime, timezone, timedelta

BOT_TOKEN = "8676684186:AAFcyF0HtTs1OJ5B6IJSZKC6s4XjmvJKJP8"
CHAT_ID = "8614440597"

IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST)

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"})

def analyze_asset(symbol, name, is_option=False, qty_budget=4000):
    df = yf.download(symbol, period="5d", interval="5m", progress=False)
    if df.empty or len(df) < 25:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    close = df['Close']
    ema9 = close.ewm(span=9, adjust=False).mean()
    ema21 = close.ewm(span=21, adjust=False).mean()

    curr_price = float(close.iloc[-1])
    e9_now, e21_now = float(ema9.iloc[-1]), float(ema21.iloc[-1])
    e9_prev, e21_prev = float(ema9.iloc[-2]), float(ema21.iloc[-2])

    signal = None
    if is_option:
        # NIFTY/BANKNIFTY ke liye: exact crossover ya pichli candle ka fresh trend
        e9_prev2, e21_prev2 = float(ema9.iloc[-3]), float(ema21.iloc[-3])
        if (e9_prev <= e21_prev or e9_prev2 <= e21_prev2) and e9_now > e21_now:
            signal = "BUY CALL (CE)"
        elif (e9_prev >= e21_prev or e9_prev2 >= e21_prev2) and e9_now < e21_now:
            signal = "BUY PUT (PE)"
    else:
        # Crypto & Stocks ke liye pehle jaisa hi strict rule
        if e9_prev <= e21_prev and e9_now > e21_now:
            signal = "BUY (LONG)"
        elif e9_prev >= e21_prev and e9_now < e21_now:
            signal = "SELL (SHORT)"

       if signal:
        if is_option:
                
            step = 50 if "NIFTY" in name and "BANK" not in name else 100
            atm = round(curr_price / step) * step
            opt_type = "CE" if "CALL" in signal else "PE"

            if opt_type == "CE":
                itm = atm - step
                otm = atm + step
                sl = round(curr_price * 0.996, 2)
                tgt = round(curr_price * 1.008, 2)
            else:
                itm = atm + step
                otm = atm - step
                sl = round(curr_price * 1.004, 2)
                tgt = round(curr_price * 0.992, 2)

            header = (
                f"📌 <b>Option:</b> {name} ({opt_type})\n"
                f"📊 <b>Spot:</b> {curr_price:.2f}\n"
                f"🟢 <b>ITM:</b> {itm}{opt_type}\n"
                f"🟡 <b>ATM:</b> {atm}{opt_type}\n"
                f"🔵 <b>OTM:</b> {otm}{opt_type}"
            )
            qty_line = "📦 <b>Lot:</b> 1 Lot (ITM / ATM / OTM)"
                    
        else:
            is_buy = "BUY" in signal
            sl = round(curr_price * (0.992 if is_buy else 1.008), 2)
            tgt = round(curr_price * (1.016 if is_buy else 0.984), 2)
            qty = max(1, int(qty_budget / curr_price))
            header = f"📌 <b>Asset:</b> {name}\n💰 <b>Entry:</b> {curr_price:.2f}"
            qty_line = f"📦 <b>Qty:</b> {qty}"

        return (
            f"🔔 <b>JS ALGO PRO SIGNAL</b>\n\n"
            f"⚡ <b>Signal:</b> {signal}\n"
            f"{header}\n"
            f"🛑 <b>Stop-Loss:</b> {sl}\n"
            f"🎯 <b>Target:</b> {tgt}\n"
            f"{qty_line}\n"
            f"───────────────\n"
            f"📈 <b>9 EMA:</b> {e9_now:.2f} | <b>21 EMA:</b> {e21_now:.2f}\n"
            f"🕒 {now_ist.strftime('%I:%M %p IST')}"
        )
    return None

signals_sent = 0

for sym, label in [("BTC-USD", "BITCOIN (BTC)"), ("ETH-USD", "ETHEREUM (ETH)"),
                     ("SOL-USD", "SOLANA (SOL)"),
                     ("XRP-USD", "XRP"),
                     ("BNB-USD", "BNB"),
                     ("DOGE-USD", "DOGECOIN (DOGE)"),
                     ("ADA-USD", "CARDANO (ADA)"),
                     ("AVAX-USD", "AVALANCHE (AVAX)"),
                     ("LINK-USD", "CHAINLINK (LINK)"),
                     ("LTC-USD", "LITECOIN (LTC)"),
                     ("DOT-USD", "POLKADOT (DOT)"),
                     ("BCH-USD", "BITCOIN CASH (BCH)"),
                     ("ATOM-USD", "COSMOS (ATOM)"),
                     ("UNI-USD", "UNISWAP (UNI)"),
                     ("XLM-USD", "STELLAR (XLM)"),
                     ("ETC-USD", "ETHEREUM CLASSIC (ETC)"),
                     ("SUI20947-USD", "SUI"),
                     ("ARB11841-USD", "ARBITRUM (ARB)"),
                     ("OP-USD", "OPTIMISM (OP)"),
                     ("NEAR-USD", "NEAR PROTOCOL (NEAR)"),
                     ("APT21794-USD", "APTOS (APT)"),
                     ("INJ-USD", "INJECTIVE (INJ)"),
                     ("FIL-USD", "FILECOIN (FIL)"),
                     ("AAVE-USD", "AAVE"),
                     ("TRX-USD", "TRON (TRX)"),
                     ("POL28321-USD", "POLYGON (POL)"),
                     ("ALGO-USD", "ALGORAND (ALGO)"),
                     ("VET-USD", "VECHAIN (VET)"),
                     ("HBAR-USD", "HEDERA (HBAR)"),
                     ("ICP-USD", "INTERNET COMPUTER (ICP)"),
                     ("GRT6719-USD", "THE GRAPH (GRT)")]:
                         
    alert = analyze_asset(sym, label, is_option=False, qty_budget=4000)
    if alert:
        send_telegram(alert)
        signals_sent += 1

if now_ist.weekday() < 5 and (9, 20) <= (now_ist.hour, now_ist.minute) <= (15, 15):
    for sym, label, is_opt in [
        ("^NSEI", "NIFTY", True),
        ("^NSEBANK", "BANKNIFTY", True),
        ("JSWSTEEL.NS", "JSW STEEL", False),
        ("RELIANCE.NS", "RELIANCE", False),
        ("AXISBANK.NS", "AXIS BANK", False),
        ("ADANIENT.NS", "ADANI ENT", False),
        ("ADANIPORTS.NS", "ADANI PORTS", False),
        ("APOLLOHOSP.NS", "APOLLO HOSP", False),
        ("ASIANPAINT.NS", "ASIAN PAINTS", False),
        ("BAJAJ-AUTO.NS", "BAJAJ AUTO", False),
        ("BAJAJFINSV.NS", "BAJAJ FINSERV", False),
        ("BAJFINANCE.NS", "BAJAJ FINANCE", False),
        ("BEL.NS", "BEL", False),
        ("BHARTIARTL.NS", "AIRTEL", False),
        ("BPCL.NS", "BPCL", False),
        ("BRITANNIA.NS", "BRITANNIA", False),
        ("CIPLA.NS", "CIPLA", False),
        ("COALINDIA.NS", "COAL INDIA", False),
        ("DRREDDY.NS", "DR REDDY", False),
        ("EICHERMOT.NS", "EICHER MOTORS", False),
        ("GRASIM.NS", "GRASIM", False),
        ("HCLTECH.NS", "HCL TECH", False),
        ("HDFCBANK.NS", "HDFC BANK", False),
        ("HDFCLIFE.NS", "HDFC LIFE", False),
        ("HEROMOTOCO.NS", "HERO MOTOCORP", False),
        ("HINDALCO.NS", "HINDALCO", False),
        ("HINDUNILVR.NS", "HUL", False),
        ("ICICIBANK.NS", "ICICI BANK", False),
        ("INDUSINDBK.NS", "INDUSIND BANK", False),
        ("INFY.NS", "INFOSYS", False),
        ("ITC.NS", "ITC", False),
        ("KOTAKBANK.NS", "KOTAK BANK", False),
        ("LT.NS", "L&T", False),
        ("M&M.NS", "M&M", False),
        ("MARUTI.NS", "MARUTI SUZUKI", False),
        ("NESTLEIND.NS", "NESTLE INDIA", False),
        ("NTPC.NS", "NTPC", False),
        ("ONGC.NS", "ONGC", False),
        ("POWERGRID.NS", "POWER GRID", False),
        ("SBILIFE.NS", "SBI LIFE", False),
        ("SBIN.NS", "SBI", False),
        ("SHRIRAMFIN.NS", "SHRIRAM FIN", False),
        ("SUNPHARMA.NS", "SUN PHARMA", False),
        ("TATACONSUM.NS", "TATA CONSUMER", False),
        ("TATAMOTORS.NS", "TATA MOTORS", False),
        ("TATASTEEL.NS", "TATA STEEL", False),
        ("TCS.NS", "TCS", False),
        ("TECHM.NS", "TECH MAHINDRA", False),
        ("TITAN.NS", "TITAN", False),
        ("TRENT.NS", "TRENT", False),
        ("ULTRACEMCO.NS", "ULTRATECH", False),
        ("WIPRO.NS", "WIPRO", False)
    ]:
        
        alert = analyze_asset(sym, label, is_option=is_opt, qty_budget=4000)
        if alert:
            send_telegram(alert)
            signals_sent += 1

# Har ghante mein sirf 1 baar heartbeat message bhejega
if signals_sent == 0 and now_ist.minute < 10:
    send_telegram(f"🟢 <b>JS Algo Pro Active</b> ({now_ist.strftime('%I:%M %p')}) — 24x7 scan chalu hai.")
        
