"""Run risk scoring on a list of addresses."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx

API_URL = "http://localhost:8000"
ADDRESSES_FILE = Path(__file__).resolve().parent.parent / "data" / "test_addresses.txt"


def load_addresses() -> list[str]:
    """Load addresses from file or use defaults."""
    if ADDRESSES_FILE.exists():
        lines = ADDRESSES_FILE.read_text(encoding="utf-8").strip().splitlines()
        return [a.strip() for a in lines if a.strip() and not a.startswith("#")]
    return []


def main() -> None:
    addresses = load_addresses()
    if not addresses:
        print(f"No addresses in {ADDRESSES_FILE}")
        print("Add addresses, one per line (0x...)")
        return

    print(f"Scoring {len(addresses)} addresses...\n")

    results = []
    for addr in addresses:
        try:
            resp = httpx.post(f"{API_URL}/score", json={"address": addr}, timeout=30)
            if resp.status_code == 200:
                d = resp.json()
                results.append((addr, d["score"], d["reasons"], d["features"]))
            else:
                results.append((addr, None, [f"HTTP {resp.status_code}"], {}))
        except Exception as e:
            results.append((addr, None, [str(e)], {}))

    for addr, score, reasons, features in results:
        short = f"{addr[:10]}...{addr[-6:]}" if len(addr) > 20 else addr
        if score is not None:
            print(f"{short}  score={score:3}  reasons={len(reasons)}  tx={features.get('tx_count', '?')}  bal={features.get('balance_eth', 0):.2f} ETH")
        else:
            print(f"{short}  ERROR: {reasons[0] if reasons else '?'}")

    if results:
        scores = [r[1] for r in results if r[1] is not None]
        if scores:
            print(f"\n--- Stats: avg score {sum(scores)/len(scores):.1f}, min {min(scores)}, max {max(scores)} ---")


if __name__ == "__main__":
    main()
