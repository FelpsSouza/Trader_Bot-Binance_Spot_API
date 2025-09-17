from binance.client import Client
from binance.enums import *
from datetime import datetime
import csv

API_KEY = "YOUR API KEY"
API_SECRET = "YOUR API SECRET"
#SYMBOL = ["BTCUSDT", "ETHUSDT", "DOGEUSDT"]
INTERVAL = Client.KLINE_INTERVAL_1MINUTE
#CSV_FILE = f"{SYMBOL}_{INTERVAL}.csv"

TRADE_QUANTITY = 0

RSI_PERIOD = 14
RSI_OVERBOUGHT = 70
RSI_OVERSOLD = 30

# Area de Testes

client = Client(API_KEY, API_SECRET)
data = {}


prices = client.get_all_tickers()

# Get all symbols containing "USDT"

SYMBOL = ["BTCUSDT", "ETHUSDT", "XRPUSDT", "SOLUSDT", "BNBUSDT"]

CSV_FILE = f"{SYMBOL}_{INTERVAL}.csv"

###################

def load_historical_data(symbol):
    print(f"⬇️ Baixando histórico de {symbol}...")
    klines = client.get_historical_klines(symbol, INTERVAL, "1 hour ago UTC")  # últimos 60 candles
    
    closes = []
    with open(f"KlineFiles/{symbol}_klines.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "open", "high", "low", "close", "volume"])
        for kline in klines:
            timestamp = datetime.fromtimestamp(kline[0]/1000)
            close = float(kline[4])
            closes.append(close)
            writer.writerow([timestamp, kline[1], kline[2], kline[3], kline[4], kline[5]])
    
    data[symbol] = {"closes": closes, "in_position": False}
    print(f"✅ Histórico de {symbol} carregado ({len(closes)} candles).")

for s in SYMBOL:
    load_historical_data(s)
