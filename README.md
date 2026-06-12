# NSE Live Price Tracker

A Python command-line utility to monitor real-time stock price quotes (LTP, open, high, low, change, volume) from the National Stock Exchange of India (NSE). It provides both single-query exports and a live-updating terminal dashboard.

## Features

- Fetches live quotes directly from the official NSE API.
- Implements `curl-cffi` to mimic standard browser headers.
- **Single Fetch Mode**: Retrieves quotes once and logs them to a CSV file.
- **Live Monitor Mode**: Runs a terminal dashboard that refreshes at a custom interval and logs prices continuously.

## Requirements

- Python 3.6 or higher
- `curl-cffi` library

## Installation

Clone the repository and install the dependencies:

```bash
git clone https://github.com/thekrishnasoni/nse_live_tracker.git
cd nse_live_tracker
pip install -r requirements.txt
```

## Usage

### Single Query & Export

Fetch live quotes for a set of symbols and print them to the terminal:
```bash
python live_tracker.py --symbols RELIANCE,TCS,INFY
```

Fetch and export the data to a CSV file:
```bash
python live_tracker.py --symbols RELIANCE,TCS,INFY --output live_quotes.csv
```

### Live Terminal Monitoring Dashboard

Run a live monitor dashboard that refreshes every 15 seconds:
```bash
python live_tracker.py --symbols RELIANCE,TCS,INFY,HDFCBANK --monitor --interval 15
```

Run a live monitor dashboard and append/log the data over time into a CSV file:
```bash
python live_tracker.py --symbols INFY,TCS --monitor --interval 10 --output price_log.csv
```

## Options

- `-s`, `--symbols`: Comma-separated list of stock symbols (default: `RELIANCE,TCS,INFY,HDFCBANK,ICICIBANK`).
- `-m`, `--monitor`: Enable live monitor loop dashboard.
- `-i`, `--interval`: Refresh interval in seconds for monitor mode (default: `30`).
- `-o`, `--output`: CSV path to write or log quotes data.

## Disclaimer

This project is for educational and research purposes only. The developers are not responsible for any trading decisions or actions taken based on the data retrieved by this tool. Always verify financial data from official platforms.

## License

This project is licensed under the MIT License.

