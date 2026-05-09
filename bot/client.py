"""
client.py — Low-level Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - Timestamping
  - HTTP GET / POST with full logging
  - Error mapping (Binance API codes → human-readable messages)
"""

import hashlib
import hmac
import os
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

logger = setup_logger("client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"

# Binance API error code hints (partial — the most common ones)
BINANCE_ERROR_HINTS = {
    -1000: "Unknown error — check testnet status.",
    -1003: "Too many requests — slow down.",
    -1013: "Invalid quantity or price filter violated.",
    -1021: "Timestamp out of sync — check your system clock.",
    -1100: "Illegal characters in a parameter.",
    -1102: "Mandatory parameter missing.",
    -1121: "Invalid symbol.",
    -2010: "Order would immediately trigger (check price vs market).",
    -2011: "Unknown order — it may already be cancelled.",
    -4003: "Quantity below minimum — increase qty.",
    -4164: "Order's notional value is too small.",
}


class BinanceClientError(Exception):
    """Wraps Binance API / network errors with context."""
    def __init__(self, message: str, code: Optional[int] = None):
        super().__init__(message)
        self.code = code


class BinanceFuturesClient:
    """
    Thin REST wrapper for Binance USDT-M Futures Testnet.
    Does NOT use python-binance — uses requests directly for full control.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        if not api_key or not api_secret:
            raise BinanceClientError("API key and secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })
        logger.info(f"BinanceFuturesClient initialised → {self.base_url}")

    # ------------------------------------------------------------------ #
    #  Signing helpers                                                     #
    # ------------------------------------------------------------------ #

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    # ------------------------------------------------------------------ #
    #  HTTP helpers                                                        #
    # ------------------------------------------------------------------ #

    def _get(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        params = params or {}
        params["timestamp"] = self._timestamp()
        params["signature"] = self._sign(params)
        url = f"{self.base_url}{endpoint}"
        logger.debug(f"GET {url} | params={params}")
        try:
            resp = self.session.get(url, params=params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            raise BinanceClientError(f"Network error: {exc}")
        except requests.exceptions.Timeout:
            raise BinanceClientError("Request timed out — check your connection.")
        return self._handle_response(resp)

    def _post(self, endpoint: str, params: Dict[str, Any]) -> Dict:
        params["timestamp"] = self._timestamp()
        params["signature"] = self._sign(params)
        url = f"{self.base_url}{endpoint}"
        logger.debug(f"POST {url} | params={params}")
        try:
            resp = self.session.post(url, data=params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            raise BinanceClientError(f"Network error: {exc}")
        except requests.exceptions.Timeout:
            raise BinanceClientError("Request timed out — check your connection.")
        return self._handle_response(resp)

    def _handle_response(self, resp: requests.Response) -> Dict:
        logger.debug(f"HTTP {resp.status_code} ← {resp.text[:500]}")
        try:
            data = resp.json()
        except ValueError:
            raise BinanceClientError(
                f"Non-JSON response (HTTP {resp.status_code}): {resp.text[:200]}"
            )
        if resp.ok and "code" not in data:
            return data
        # Binance returns errors as {"code": -XXXX, "msg": "..."}
        code = data.get("code")
        msg = data.get("msg", "Unknown error")
        hint = BINANCE_ERROR_HINTS.get(code, "")
        full_msg = f"Binance API error {code}: {msg}"
        if hint:
            full_msg += f" → Hint: {hint}"
        logger.error(full_msg)
        raise BinanceClientError(full_msg, code=code)

    # ------------------------------------------------------------------ #
    #  Public API methods                                                  #
    # ------------------------------------------------------------------ #

    def get_exchange_info(self) -> Dict:
        """Fetch exchange info (symbol filters, limits)."""
        return self._get("/fapi/v1/exchangeInfo")

    def get_account(self) -> Dict:
        """Fetch account info including balances."""
        return self._get("/fapi/v2/account")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict:
        """Place a futures order. Returns the raw Binance order response."""
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP_LIMIT":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price

        logger.info(
            f"Placing order → symbol={symbol} side={side} type={order_type} "
            f"qty={quantity} price={price} stopPrice={stop_price}"
        )
        response = self._post("/fapi/v1/order", params)
        logger.info(f"Order placed → orderId={response.get('orderId')} status={response.get('status')}")
        return response


def client_from_env() -> BinanceFuturesClient:
    """
    Convenience factory that reads credentials from environment variables:
      BINANCE_API_KEY
      BINANCE_API_SECRET
    """
    api_key = os.environ.get("BINANCE_API_KEY", "")
    api_secret = os.environ.get("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        raise BinanceClientError(
            "Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables."
        )
    return BinanceFuturesClient(api_key, api_secret)
