"""Exit 1 if the simulator cannot create an account, the first call of all but one test."""

import sys

import httpx

from bvnk_api.api import ApiError, TradingApi
from bvnk_api.config import load_settings


def main() -> int:
    # Not /health: it sometimes answers 500 while any caller creates an account.
    try:
        with TradingApi(load_settings()) as api:
            api.create_account()
    except (ApiError, httpx.TransportError) as error:
        print(f"Simulator unavailable: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
