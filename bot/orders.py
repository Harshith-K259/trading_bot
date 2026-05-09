"""
orders.py — Order placement logic layer.

Sits between the CLI and the raw BinanceFuturesClient.
Formats results and provides a consistent return structure.
"""

from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.logging_config import setup_logger

logger = setup_logger("orders")


def _format_order_result(response: Dict[str, Any]) -> Dict[str, Any]:
    """Extract and return the key fields from a Binance order response."""
    return {
        "orderId": response.get("orderId"),
        "symbol": response.get("symbol"),
        "side": response.get("side"),
        "type": response.get("type"),
        "origQty": response.get("origQty"),
        "executedQty": response.get("executedQty"),
        "avgPrice": response.get("avgPrice"),
        "price": response.get("price"),
        "stopPrice": response.get("stopPrice"),
        "status": response.get("status"),
        "timeInForce": response.get("timeInForce"),
        "clientOrderId": response.get("clientOrderId"),
    }


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Place an order via the client and return a structured result dict.

    Returns:
        {
          "success": bool,
          "order": dict | None,
          "error": str | None,
        }
    """
    try:
        raw = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
        result = _format_order_result(raw)
        logger.debug(f"Formatted order result: {result}")
        return {"success": True, "order": result, "error": None}

    except BinanceClientError as exc:
        logger.error(f"Order failed: {exc}")
        return {"success": False, "order": None, "error": str(exc)}

    except Exception as exc:
        logger.exception(f"Unexpected error placing order: {exc}")
        return {"success": False, "order": None, "error": f"Unexpected error: {exc}"}
