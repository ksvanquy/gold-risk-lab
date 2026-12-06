from datetime import datetime, timezone
from decimal import Decimal

import MetaTrader5 as mt5

from src.core.models import AccountSnapshot
from src.core.exceptions import MT5DataError
from src.infrastructure.mt5.client import MT5Client


class AccountReader:

    def __init__(self, client: MT5Client):
        self.client = client

    def get_account_snapshot(self) -> AccountSnapshot:

        self.client.ensure_connected()

        info = mt5.account_info()

        if info is None:
            raise MT5DataError(
                f"Cannot read account: {mt5.last_error()}"
            )

        return AccountSnapshot(
            login=info.login,
            server=info.server,
            currency=info.currency,
            is_demo=(
                info.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
            ),

            balance=Decimal(str(info.balance)),
            equity=Decimal(str(info.equity)),

            margin=Decimal(str(info.margin)),
            margin_free=Decimal(str(info.margin_free)),

            margin_level=(
                Decimal(str(info.margin_level))
                if info.margin_level is not None
                else None
            ),

            leverage=info.leverage,

            captured_at=datetime.now(timezone.utc),
        )