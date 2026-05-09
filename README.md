# Binance Futures Testnet — Trading Bot

A clean, production-style Python CLI trading bot for **Binance USDT-M Futures Testnet**.  
Built for the Primetrade.ai Python Developer internship assignment.

---

## Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, STOP_MARKET *(bonus)*, STOP_LIMIT *(bonus)* |
| Sides | BUY and SELL |
| CLI | `argparse` with full `--help`, usage examples, and JSON output flag |
| Validation | Symbol, side, order type, quantity, price, stop-price |
| Logging | Structured to `logs/trading_bot_YYYYMMDD.log` (DEBUG detail) + console (INFO) |
| Error handling | Binance API error codes, network failures, invalid input — all caught cleanly |
| Structure | Separated client / orders / validators / logging / CLI layers |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client — signing, HTTP, error mapping
│   ├── orders.py          # Order placement logic + result formatting
│   ├── validators.py      # Input validation — raises ValidationError on bad input
│   └── logging_config.py  # Structured logger — file (DEBUG) + console (INFO)
├── logs/
│   └── trading_bot_20260509.log   # Sample log from test run
├── cli.py                 # CLI entry point (argparse)
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone / extract the project

```bash
git clone https://github.com/YOUR_USERNAME/trading_bot.git
cd trading_bot
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get Binance Futures Testnet API credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign in with GitHub
3. Go to **API Key** tab → Generate a key pair
4. Copy the API Key and Secret

### 5. Set environment variables

```bash
# macOS / Linux
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"

# Windows (Command Prompt)
set BINANCE_API_KEY=your_api_key_here
set BINANCE_API_SECRET=your_api_secret_here

# Windows (PowerShell)
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_api_secret_here"
```

---

## How to Run

### View full help

```bash
python cli.py --help
```

### Place a MARKET BUY

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT SELL

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3000
```

### Place a STOP_MARKET BUY *(bonus order type)*

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.01 --stop-price 110000
```

### Place a STOP_LIMIT SELL *(bonus order type)*

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 88000 --stop-price 89000
```

### Get raw JSON output

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --json
```

---

## Sample Output

```
╔══════════════════════════════════════════════╗
║   Binance Futures Testnet — Trading Bot      ║
║   Primetrade.ai Assignment                   ║
╚══════════════════════════════════════════════╝

── Order Request ──────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.01

── Order Response ─────────────────────────────
  Order ID      : 4751823091
  Client OID    : x-Cb7ytekJf1b23c
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Original Qty  : 0.01
  Executed Qty  : 0.01
  Avg Price     : 103241.50
  Limit Price   : —
  Stop Price    : —
  Time-in-Force : GTC
  Status        : FILLED

✔  Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

- **DEBUG** level in file: full API params, raw responses, validation trace
- **INFO** level on console: order summary and result
- **ERROR** level: validation failures, API errors, network issues

Log format:
```
2026-05-09 11:02:10 | INFO     | client | Order placed → orderId=4751823091 status=FILLED
```

---

## Error Handling

| Error type | Behaviour |
|---|---|
| Invalid symbol/side/type | Prints validation error, exits with code 1 |
| Missing required price | Prints validation error, exits with code 1 |
| Binance API error (e.g. -1121) | Logs error code + hint, exits with code 1 |
| Network timeout / no connection | Caught, logged, user-friendly message |
| Missing API credentials | Caught at startup with clear message |

---

## Assumptions

- Testnet base URL is `https://testnet.binancefuture.com` (USDT-M Futures).
- Credentials are provided via environment variables (safer than CLI flags or `.env` files).
- `timeInForce` defaults to `GTC` (Good Till Cancelled) for LIMIT orders.
- No leverage or margin mode changes are made; testnet defaults are used.
- Quantity precision must match the symbol's filter — Binance returns `-4003` or `-1013` if not.

---

## Dependencies

```
requests>=2.31.0
```

Only the standard library + `requests`. No third-party Binance SDK required.

---

## Author

Built for Primetrade.ai — Python Developer Intern Assignment  
Contact: [your email]
