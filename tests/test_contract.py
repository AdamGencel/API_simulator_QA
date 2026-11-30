from typing import Any

from bvnk_api.api import TradingApi
from bvnk_api.assertions import assert_spec_matches_snapshot


def test_live_openapi_spec_matches_the_snapshot(
    unauthenticated_api: TradingApi, openapi_snapshot: dict[str, Any]
) -> None:
    live_spec = unauthenticated_api.openapi_spec()

    assert_spec_matches_snapshot(live_spec, openapi_snapshot)
