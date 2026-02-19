"""Feature extraction for wallet risk scoring via web3 and Etherscan API."""

import time
from typing import Any

import httpx
from web3 import Web3

FEATURE_ORDER = ["tx_count", "balance_eth", "wallet_age_days", "avg_gas", "is_contract", "token_tx_count"]


class FeatureExtractor:
    """Extract wallet features from Ethereum RPC and Etherscan API."""

    ETHERSCAN_BASE = "https://api.etherscan.io/api"
    REQUEST_TIMEOUT = 15.0

    def __init__(self, rpc_url: str, etherscan_api_key: str | None = None):
        self.rpc_url = rpc_url or "https://eth.llamarpc.com"
        self.etherscan_api_key = etherscan_api_key or ""
        self._web3: Web3 | None = None

    @property
    def web3(self) -> Web3:
        if self._web3 is None:
            self._web3 = Web3(Web3.HTTPProvider(self.rpc_url, request_kwargs={"timeout": self.REQUEST_TIMEOUT}))
        return self._web3

    def extract(self, address: str) -> dict[str, float | int | bool]:
        """Extract all features for a wallet address."""
        addr = Web3.to_checksum_address(address) if address else ""
        if not addr or not Web3.is_address(addr):
            raise ValueError(f"Invalid Ethereum address: {address}")

        features: dict[str, Any] = {}

        tx_count = self._get_tx_count(addr)
        features["tx_count"] = tx_count

        features["balance_eth"] = self._get_balance_eth(addr)

        wallet_age_days, avg_gas, token_tx_count = self._get_etherscan_features(addr, tx_count)
        features["wallet_age_days"] = wallet_age_days
        features["avg_gas"] = avg_gas
        features["token_tx_count"] = token_tx_count

        features["is_contract"] = self._get_is_contract(addr)

        for key in FEATURE_ORDER:
            if key not in features:
                features[key] = 0 if key != "is_contract" else False

        return {k: features[k] for k in FEATURE_ORDER}

    def _get_tx_count(self, address: str) -> int:
        try:
            count = self.web3.eth.get_transaction_count(address)
            return int(count)
        except Exception:
            return 0

    def _get_balance_eth(self, address: str) -> float:
        try:
            wei = self.web3.eth.get_balance(address)
            return float(wei) / 1e18
        except Exception:
            return 0.0

    def _get_is_contract(self, address: str) -> bool:
        try:
            code = self.web3.eth.get_code(address)
            return code is not None and len(code) > 0 and code != b"" and code != b"0x"
        except Exception:
            return False

    def _get_etherscan_features(self, address: str, tx_count: int) -> tuple[float, float, int]:
        """Get wallet_age_days, avg_gas, token_tx_count from Etherscan."""
        wallet_age_days = 0.0
        avg_gas = 0.0
        token_tx_count = 0

        if not self.etherscan_api_key:
            if tx_count == 0:
                wallet_age_days = 0.0
            else:
                wallet_age_days = max(1.0, tx_count * 2.0)
            return wallet_age_days, avg_gas, token_tx_count

        try:
            txlist_url = (
                f"{self.ETHERSCAN_BASE}?module=account&action=txlist"
                f"&address={address}&startblock=0&endblock=99999999"
                f"&page=1&offset=100&sort=asc&apikey={self.etherscan_api_key}"
            )
            with httpx.Client(timeout=self.REQUEST_TIMEOUT) as client:
                resp = client.get(txlist_url)
                data = resp.json()

            if data.get("status") == "1" and isinstance(data.get("result"), list):
                txs = data["result"]
                if txs:
                    first_tx = txs[0]
                    ts = first_tx.get("timeStamp")
                    if ts:
                        first_ts = int(ts)
                        wallet_age_days = max(0, (int(time.time()) - first_ts) / 86400)

                    gas_vals = []
                    for t in txs:
                        g = t.get("gasUsed") or t.get("gas") or 0
                        if g:
                            gas_vals.append(int(g))
                    if gas_vals:
                        avg_gas = sum(gas_vals) / len(gas_vals)
            else:
                if tx_count == 0:
                    wallet_age_days = 0.0
                else:
                    wallet_age_days = max(1.0, tx_count * 2.0)

            tokentx_url = (
                f"{self.ETHERSCAN_BASE}?module=account&action=tokentx"
                f"&address={address}&startblock=0&endblock=99999999"
                f"&page=1&offset=100&apikey={self.etherscan_api_key}"
            )
            with httpx.Client(timeout=self.REQUEST_TIMEOUT) as client:
                tok_resp = client.get(tokentx_url)
                tok_data = tok_resp.json()

            if tok_data.get("status") == "1" and isinstance(tok_data.get("result"), list):
                token_tx_count = len(tok_data["result"])

        except Exception:
            if tx_count == 0:
                wallet_age_days = 0.0
            else:
                wallet_age_days = max(1.0, tx_count * 2.0)

        return wallet_age_days, avg_gas, token_tx_count
