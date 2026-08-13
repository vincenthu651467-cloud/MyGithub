import csv
import json
import os
from datetime import datetime, timezone
from urllib import request


TSMC_SYMBOL = "2330.TW"
ETF_0050_SYMBOL = "0050.TW"
YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"
OUTPUT_DIR = r"D:\TSMC"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "tsmc_latest.csv")


def fetch_json(url: str):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    }
    req = request.Request(url, headers=headers, method="GET")
    with request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_quote(symbol: str):
    """抓取指定股票或 ETF 的最新股價與成交相關資訊。"""
    params = {
        "interval": "1d",
        "range": "1d",
        "includeAdjustedClose": "true",
    }
    query_string = "&".join(f"{key}={value}" for key, value in params.items())
    url = f"{YAHOO_CHART_URL}/{symbol}?{query_string}"

    data = fetch_json(url)
    result = data.get("chart", {}).get("result", [])
    if not result:
        raise ValueError(f"查無 {symbol} 的股票資料，請確認代號是否正確。")

    meta = result[0].get("meta", {})
    timestamp = meta.get("regularMarketTime")
    if timestamp is not None:
        dt = datetime.fromtimestamp(timestamp, tz=timezone.utc).astimezone()
        time_text = dt.strftime("%Y-%m-%d %H:%M:%S %Z")
    else:
        time_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    quote = {
        "symbol": symbol,
        "time": time_text,
        "current_price": meta.get("regularMarketPrice"),
        "previous_close": meta.get("previousClose"),
        "day_open": meta.get("regularMarketOpen"),
        "day_high": meta.get("regularMarketDayHigh"),
        "day_low": meta.get("regularMarketDayLow"),
        "volume": meta.get("regularMarketVolume"),
        "average_volume_3m": meta.get("averageVolume"),
        "currency": meta.get("currency"),
        "market_name": meta.get("marketName"),
        "exchange_name": meta.get("exchangeName"),
    }

    return quote


def save_to_csv(quote: dict):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    file_exists = os.path.exists(OUTPUT_FILE)

    fieldnames = [
        "symbol",
        "time",
        "current_price",
        "previous_close",
        "day_open",
        "day_high",
        "day_low",
        "volume",
        "average_volume_3m",
        "currency",
        "market_name",
        "exchange_name",
    ]

    with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow({key: quote.get(key, "") for key in fieldnames})

    print(f"CSV 已儲存到: {OUTPUT_FILE}")


def main():
    try:
        symbols = [TSMC_SYMBOL, ETF_0050_SYMBOL]
        for symbol in symbols:
            quote = fetch_quote(symbol)

            print(f"=== {symbol} 最新股價 / 成交資料 ===")
            for key, value in quote.items():
                if value is None:
                    continue
                label = {
                    "symbol": "股票代號",
                    "time": "資料時間",
                    "current_price": "最新股價",
                    "previous_close": "前收價",
                    "day_open": "當日開盤價",
                    "day_high": "當日最高價",
                    "day_low": "當日最低價",
                    "volume": "成交量",
                    "average_volume_3m": "3個月平均成交量",
                    "currency": "貨幣",
                    "market_name": "市場名稱",
                    "exchange_name": "交易所",
                }.get(key, key)
                print(f"{label}: {value}")

            current = quote.get("current_price")
            previous = quote.get("previous_close")
            if current is not None and previous not in (None, 0):
                change = current - previous
                change_pct = (change / previous) * 100
                print(f"漲跌金額: {change:.2f}")
                print(f"漲跌幅: {change_pct:.2f}%")

            save_to_csv(quote)
            print()

    except Exception as e:
        print(f"抓取失敗: {e}")
        print("請確認網路連線正常，或稍後再試。")


if __name__ == "__main__":
    main()
