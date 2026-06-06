#!/usr/bin/env python3
"""
NSE Live Price Tracker

This utility fetches real-time stock price quotes (LTP, open, high, low, change, volume)
from the National Stock Exchange of India (NSE) and displays them in a clean terminal dashboard
or exports them to a CSV file.
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime
from typing import Optional, Dict
from curl_cffi import requests

BASE_URL = "https://www.nseindia.com"

# NSE live market data endpoints (known to work reliably)
LIVE_ENDPOINTS = [
    "https://www.nseindia.com/api/live-analysis-variations?index=gainers",
    "https://www.nseindia.com/api/live-analysis-variations?index=losers",
]

# Fallback endpoint for individual symbol quotes
def fetch_symbol_quote(session: requests.Session, symbol: str) -> Optional[Dict]:
    """Fetch quote for a specific symbol using the NSE GetQuoteApi.
    Returns a dict with same fields as live data or None if unavailable.
    """
    clean_symbol = symbol.upper().replace("&", "%26")
    url = f"https://www.nseindia.com/api/NextApi/apiClient/GetQuoteApi?functionName=getSymbolData&marketType=N&series=EQ&symbol={clean_symbol}"
    try:
        response = session.get(url, impersonate="chrome", timeout=10)
        if response.status_code in [401, 403]:
            session = get_nse_session()
            response = session.get(url, impersonate="chrome", timeout=10)
        if response.status_code != 200:
            return None
        res_json = response.json()
        eq_list = res_json.get("equityResponse", [])
        if not eq_list or not isinstance(eq_list, list):
            return None
        data = eq_list[0]
        meta = data.get("metaData", {})
        trade = data.get("tradeInfo", {})
        
        return {
            "symbol": meta.get("symbol", symbol.upper()),
            "series": meta.get("series", "EQ"),
            "lastPrice": trade.get("lastPrice", meta.get("lastPrice", 0.0)),
            "open": meta.get("open", 0.0),
            "high": meta.get("dayHigh", 0.0),
            "low": meta.get("dayLow", 0.0),
            "prevClose": meta.get("previousClose", 0.0),
            "change": meta.get("change", 0.0),
            "pChange": meta.get("pChange", 0.0),
            "volume": trade.get("totalTradedVolume", 0),
            "turnover": trade.get("totalTradedValue", 0.0) / 100000.0,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except Exception as e:
        print(f"Error fetching individual quote for {symbol}: {e}", file=sys.stderr)
        return None



# Segment keys present in each endpoint response
SEGMENT_KEYS = ["NIFTY", "BANKNIFTY", "NIFTYNEXT50", "SecGtr20", "SecLwr20"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://www.nseindia.com/"
}


def get_nse_session() -> requests.Session:
    """
    Initializes a session and loads the NSE homepage to establish cookies.
    """
    session = requests.Session()
    session.headers.update(HEADERS)
    try:
        response = session.get(BASE_URL, impersonate="chrome", timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"Error initializing session with NSE website: {e}", file=sys.stderr)
        raise
    return session


def fetch_all_live_quotes(session: requests.Session) -> dict:
    """
    Fetches all available live quotes from NSE gainers and losers endpoints
    and returns them as a flat dictionary keyed by symbol.
    """
    all_quotes = {}

    for url in LIVE_ENDPOINTS:
        try:
            response = session.get(url, impersonate="chrome", timeout=10)
            if response.status_code in [401, 403]:
                session = get_nse_session()
                response = session.get(url, impersonate="chrome", timeout=10)

            if response.status_code != 200:
                continue

            data = response.json()

            for segment_key in SEGMENT_KEYS:
                segment_data = data.get(segment_key, [])
                if not isinstance(segment_data, list):
                    continue
                for item in segment_data:
                    if not isinstance(item, dict):
                        continue
                    symbol = item.get("symbol", "").upper()
                    if symbol:
                        all_quotes[symbol] = {
                            "symbol": symbol,
                            "series": item.get("series", "EQ"),
                            "lastPrice": item.get("ltp", 0.0),
                            "open": item.get("open_price", 0.0),
                            "high": item.get("high_price", 0.0),
                            "low": item.get("low_price", 0.0),
                            "prevClose": item.get("prev_price", 0.0),
                            "change": item.get("net_price", 0.0),
                            "pChange": item.get("perChange", 0.0),
                            "volume": item.get("trade_quantity", 0),
                            "turnover": item.get("turnover", 0.0),
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        }

            time.sleep(1)

        except Exception as e:
            print(f"Error fetching from {url}: {e}", file=sys.stderr)
            continue

    return all_quotes


def filter_quotes(session: requests.Session, all_quotes: dict, symbols: list) -> list:
    """
    Filters the full quote dictionary to only return quotes for requested symbols.
    If a symbol is missing, it attempts to fetch it individually.
    """
    results = []
    for symbol in symbols:
        if symbol in all_quotes:
            results.append(all_quotes[symbol])
        else:
            quote = fetch_symbol_quote(session, symbol)
            if quote:
                results.append(quote)
            else:
                print(f"Warning: No live data found for '{symbol}'.", file=sys.stderr)
    return results


def display_dashboard(quotes: list) -> None:
    """
    Renders a clean text-based terminal dashboard of live stock prices.
    """
    os.system("cls" if os.name == "nt" else "clear")

    print("=" * 95)
    print(f"  NSE Live Stock Monitor | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 95)
    print(f"{'Symbol':<12} | {'LTP (Rs.)':<11} | {'Change':<9} | {'% Change':<9} | {'Open':<10} | {'High':<10} | {'Low':<10} | {'Volume':<12}")
    print("-" * 95)

    for quote in quotes:
        if not quote:
            continue
        change_prefix = "+" if quote["change"] > 0 else ""
        change_str = f"{change_prefix}{quote['change']:.2f}"
        pchange_str = f"{change_prefix}{quote['pChange']:.2f}%"
        vol_str = f"{int(quote['volume']):,}"

        print(f"{quote['symbol']:<12} | "
              f"{quote['lastPrice']:<11.2f} | "
              f"{change_str:<9} | "
              f"{pchange_str:<9} | "
              f"{quote['open']:<10.2f} | "
              f"{quote['high']:<10.2f} | "
              f"{quote['low']:<10.2f} | "
              f"{vol_str:<12}")

    print("=" * 95)
    if not quotes:
        print("  No data found. Symbols may not be in today's active NSE movers.")
    print("  Press Ctrl+C to stop monitoring.")


def export_quotes_csv(quotes: list, output_path: str, append: bool = False) -> None:
    """
    Exports parsed quotes to a CSV file. Appends if the file already exists and append=True.
    """
    valid_quotes = [q for q in quotes if q]
    if not valid_quotes:
        return

    fieldnames = [
        "timestamp", "symbol", "series", "lastPrice", "change",
        "pChange", "open", "high", "low", "prevClose", "volume", "turnover"
    ]

    mode = "a" if append and os.path.exists(output_path) else "w"
    write_header = not (append and os.path.exists(output_path))

    try:
        with open(output_path, mode, newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction="ignore")
            if write_header:
                writer.writeheader()
            for quote in valid_quotes:
                writer.writerow(quote)
    except OSError as e:
        print(f"Error saving data to {output_path}: {e}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Monitor and track live NSE stock prices.")
    parser.add_argument(
        "-s", "--symbols",
        default="RELIANCE,TCS,INFY,HDFCBANK,ICICIBANK",
        help="Comma-separated list of NSE stock symbols (default: RELIANCE,TCS,INFY,HDFCBANK,ICICIBANK)"
    )
    parser.add_argument(
        "-m", "--monitor",
        action="store_true",
        help="Run in live monitoring loop (terminal dashboard mode)"
    )
    parser.add_argument(
        "-i", "--interval",
        type=int,
        default=30,
        help="Refresh interval in seconds for monitor mode (default: 30, minimum: 10)"
    )
    parser.add_argument(
        "-o", "--output",
        help="CSV file path to save or continuously log stock price data"
    )
    parser.add_argument(
        "-a", "--all",
        action="store_true",
        help="Fetch and display/export all available active movers (ignores --symbols)"
    )

    args = parser.parse_args()
    symbol_list = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]

    print(f"Initializing connection to NSE...")

    try:
        session = get_nse_session()
    except Exception:
        sys.exit(1)

    

    # Execute based on arguments
    if args.monitor:
        print("Starting Live Monitoring Mode. Press Ctrl+C to stop.")
        interval = max(10, args.interval)
        try:
            while True:
                all_quotes = fetch_all_live_quotes(session)
                quotes = list(all_quotes.values()) if args.all else filter_quotes(session, all_quotes, symbol_list)
                if quotes:
                    display_dashboard(quotes)
                    if args.output:
                        export_quotes_csv(quotes, args.output, append=True)
                else:
                    print("No data available for the requested symbols.")
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nMonitoring stopped by user.")
    else:
        print("Fetching live market data...")
        all_quotes = fetch_all_live_quotes(session)
        quotes = list(all_quotes.values()) if args.all else filter_quotes(session, all_quotes, symbol_list)
        if quotes:
            display_dashboard(quotes)
            if args.output:
                export_quotes_csv(quotes, args.output)
                print(f"\nData saved to: {args.output}")
        else:
            print("No data available for the requested symbols.")

if __name__ == "__main__":
    main()
