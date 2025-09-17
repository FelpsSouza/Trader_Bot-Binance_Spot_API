import pandas as pd
from binance.client import Client
from binance.enums import *
from binance import ThreadedWebsocketManager
import config as cfg
from datetime import datetime
from pytz import timezone
import numpy as np
import csv, json, pprint, talib, websocket

# =================== GLOBAL VARIABLES =================== #

SOCKET = "wss://stream.binance.com:9443/stream?streams="+ "/".join([f"{s.lower()}@kline_1m" for s in cfg.SYMBOL])

# Connect Client 
client = Client(cfg.API_KEY, cfg.API_SECRET)
in_position = False

data = {} # Store each symbol data

# =================== GET HISTORICAL KLINES  =================== #
def get_historical_klines(symbol, interval, lookback="1 day ago UTC"):
    print("📥 Getting historical klines...")
    klines = client.get_historical_klines(cfg.SYMBOL, cfg.INTERVAL)    # Download historical Candles

    closes = []
    #Record on CSV
    with open(f"KlineFiles/{symbol}_klines.csv", "w", newline="") as csvfile:
        writer = csv.writer(csvfile, delimiter=",")
        writer.writerow(["timestamp", "open", "high", "low", "close", "volume"])
        for kline in klines:
            timestamp = datetime.fromtimestamp(kline[0]/1000)
            close = float(kline[4])
            closes.append(kline[4])
            writer.writerow([timestamp, kline[1], kline[2], kline[3], kline[4], kline[5]])
        
    data[symbol] = {"closes": closes, "in_position": False}
    print(f"✅ Histórico de {symbol} carregado ({len(closes)} candles).")

# =================== ORDER FUNCTION =================== #

def order(side, quantity, symbol, order_type=ORDER_TYPE_MARKET):
    try:
        print(f"📤 Sending Order {side} - {quantity} {symbol}")
        order = client.create_order(
            symbol=symbol, side=side, type=order_type, quantity=quantity
        )
        pprint.pprint(order)
    except Exception as e:
        print(f"❌ Error to sending order: {e}")
        return False
    return True

# =================== SOCKET EVENTS =================== #

def on_open(ws):
    print("Open")
    for sym in cfg.SYMBOL:
        get_historical_klines(sym, cfg.INTERVAL)

def on_close(ws):
    print("Closed")

def on_message(ws, message):
    global closes, in_position

    json_message = json.loads(message)
    candle = json_message["data"]["k"]

    is_candle_closed = candle["x"]
    close = float(candle["c"])
    symbol = candle["s"]
    timestamp = datetime.fromtimestamp(candle["t"]/1000).strftime('%Y-%m-%d %H:%M:%S')




    if is_candle_closed:

        print(f"Close: {close} - Symbol: {symbol} - Time: {timestamp} - isCandleClosed: {is_candle_closed}")
        closes.append(round(close,4))

        if len(closes) > cfg.RSI_PERIOD:
            np_closes = np.array(closes)
            rsi = talib.RSI(np_closes, cfg.RSI_PERIOD)
            last_rsi = rsi[-1]

            in_position = data[symbol]["in_position"]

            # ========= BUY/SELL LOGIC ========= #

            if last_rsi > cfg.RSI_OVERBOUGHT:
                if in_position:
                    print("OVERBOUGHT! Selling position...")
                    if order(SIDE_SELL, cfg.TRADE_QUANTITY, cfg.SYMBOL):
                        data[symbol]["in_position"] = False
                    status = "Sellded"
                else:
                    print("OVERBOUGHT, but without position\nNothing to do...")
            elif last_rsi > cfg.RSI_OVERSOLD:
                if in_position:
                    print("Already in position.\nNothing to do...")
                else:
                    print("OVERSOLD! Buying position...")
                    if order(SIDE_BUY, cfg.TRADE_QUANTITY, cfg.SYMBOL):
                        data[symbol]["in_position"] = True

            elif last_rsi < cfg.RSI_OVERSOLD:
                if in_position:
                    print("Already in position.\nNothing to do...")
                else:
                    print("OVERSOLD! Buying position...")
                    if order(SIDE_BUY, cfg.TRADE_QUANTITY, cfg.SYMBOL):
                        data[symbol["in_position"]] = True
                    status = "Bought"
            else:
                status = "Waiting"

# ==== MAIN ==== #

ws = websocket.WebSocketApp(
    SOCKET, on_open=on_open, on_close=on_close, on_message=on_message
)
ws.run_forever()
