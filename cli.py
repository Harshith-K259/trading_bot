"""
cli.py — Command-line interface for the Binance Futures Testnet Trading Bot.

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3000
  python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.01 --stop-price 90000
"""

import argparse
import json
import sys

from bot.client import client_from_env, BinanceClientError
from bot.orders import place_order
from bot.validators import validate_all, ValidationError
from bot.logging_config import setup_logger

logger = setup_logger("cli")

# ─────────────────────────────────────────────
#  ANSI colour helpers (graceful fallback)
# ─────────────────────────────────────────────
try:
    import shutil
    _has_color = shutil.get_terminal_size().columns > 0
except Exception:
    _has_color = False

GREEN  = "\033[92m" if _has_color else ""
RED    = "\033[91m" if _has_color else ""
YELLOW = "\033[93m" if _has_color else ""
CYAN   = "\033[96m" if _has_color else ""
BOLD   = "\033[1m"  if _has_color else ""
RESET  = "\033[0m"  if _has_color else ""


def print_banner():
    print(f"""
{BOLD}{CYAN}╔══════════════════════════════════════════════╗
║   Binance Futures Testnet — Trading Bot      ║
║   Primetrade.ai Assignment                   ║
╚══════════════════════════════════════════════╝{RESET}
""")


def print_request_summary(params: dict):
    print(f"\n{BOLD}── Order Request ──────────────────────────────{RESET}")
    print(f"  Symbol     : {CYAN}{params['symbol']}{RESET}")
    print(f"  Side       : {GREEN if params['side']=='BUY' else RED}{params['side']}{RESET}")
    print(f"  Type       : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price"):
        print(f"  Price      : {params['price']}")
    if params.get("stop_price"):
        print(f"  Stop Price : {params['stop_price']}")
    print()


def print_order_result(result: dict):
    if result["success"]:
        order = result["order"]
        status = order.get("status", "—")
        print(f"{BOLD}── Order Response ─────────────────────────────{RESET}")
        print(f"  Order ID      : {CYAN}{order.get('orderId')}{RESET}")
        print(f"  Client OID    : {order.get('clientOrderId')}")
        print(f"  Symbol        : {order.get('symbol')}")
        print(f"  Side          : {order.get('side')}")
        print(f"  Type          : {order.get('type')}")
        print(f"  Original Qty  : {order.get('origQty')}")
        print(f"  Executed Qty  : {order.get('executedQty')}")
        print(f"  Avg Price     : {order.get('avgPrice') or '—'}")
        print(f"  Limit Price   : {order.get('price') or '—'}")
        print(f"  Stop Price    : {order.get('stopPrice') or '—'}")
        print(f"  Time-in-Force : {order.get('timeInForce') or '—'}")
        print(f"  Status        : {GREEN}{status}{RESET}")
        print(f"\n{GREEN}{BOLD}✔  Order placed successfully!{RESET}\n")
        logger.info(
            f"SUCCESS | orderId={order.get('orderId')} symbol={order.get('symbol')} "
            f"side={order.get('side')} type={order.get('type')} "
            f"qty={order.get('origQty')} executedQty={order.get('executedQty')} "
            f"avgPrice={order.get('avgPrice')} status={status}"
        )
    else:
        print(f"\n{RED}{BOLD}✘  Order failed!{RESET}")
        print(f"  Error: {RED}{result['error']}{RESET}\n")
        logger.error(f"FAILURE | {result['error']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance USDT-M Futures Testnet.",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
Examples:
  # Market BUY
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  # Limit SELL
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3000

  # Stop-Market BUY (bonus)
  python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.01 --stop-price 90000

  # Stop-Limit SELL (bonus)
  python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 88000 --stop-price 89000
""",
    )
    parser.add_argument("--symbol",     required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side",       required=True, help="BUY or SELL")
    parser.add_argument("--type",       required=True, dest="order_type",
                        help="MARKET | LIMIT | STOP_MARKET | STOP_LIMIT")
    parser.add_argument("--quantity",   required=True, help="Order quantity")
    parser.add_argument("--price",      default=None,  help="Limit price (required for LIMIT/STOP_LIMIT)")
    parser.add_argument("--stop-price", default=None,  dest="stop_price",
                        help="Stop trigger price (required for STOP_MARKET/STOP_LIMIT)")
    parser.add_argument("--json",       action="store_true",
                        help="Output raw JSON response instead of formatted text")
    return parser


def main():
    print_banner()
    parser = build_parser()
    args = parser.parse_args()

    # ── Validate inputs ──────────────────────────────────────────────────
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print(f"\n{RED}{BOLD}Validation Error:{RESET} {exc}\n")
        logger.error(f"Validation error: {exc}")
        parser.print_usage()
        sys.exit(1)

    print_request_summary(params)

    # ── Initialise client ────────────────────────────────────────────────
    try:
        client = client_from_env()
    except BinanceClientError as exc:
        print(f"\n{RED}{BOLD}Client Error:{RESET} {exc}\n")
        logger.error(f"Client init error: {exc}")
        sys.exit(1)

    # ── Place order ──────────────────────────────────────────────────────
    result = place_order(
        client=client,
        symbol=params["symbol"],
        side=params["side"],
        order_type=params["order_type"],
        quantity=params["quantity"],
        price=params.get("price"),
        stop_price=params.get("stop_price"),
    )

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_order_result(result)

    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
