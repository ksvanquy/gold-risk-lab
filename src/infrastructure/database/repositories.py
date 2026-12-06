from sqlalchemy import select
from sqlalchemy.orm import Session


from src.infrastructure.database.models import (
    Account,
    AccountSnapshot,
    SymbolSpecification,
    MarketBar,
    RiskCalculation,
)

_MARKET_BAR_BATCH_SIZE = 500


class AccountRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_or_create(self, login, server, currency, leverage):

        statement = select(Account).where(
            Account.login == login,
            Account.server == server,
        )

        account = self.session.scalar(statement)

        if account is None:
            from datetime import datetime, timezone

            account = Account(
                login=login,
                server=server,
                currency=currency,
                leverage=leverage,
                created_at=datetime.now(timezone.utc),
            )

            self.session.add(account)
            self.session.flush()

        else:
            account.currency = currency
            account.leverage = leverage

        return account

    def save_snapshot(self, account_id, snapshot):

        record = AccountSnapshot(
            account_id=account_id,
            balance=snapshot.balance,
            equity=snapshot.equity,
            margin=snapshot.margin,
            margin_free=snapshot.margin_free,
            margin_level=snapshot.margin_level,
            captured_at=snapshot.captured_at,
        )

        self.session.add(record)
        self.session.flush()

        return record


class SymbolRepository:

    def __init__(self, session: Session):
        self.session = session

    def save(self, spec):

        record = SymbolSpecification(
            symbol=spec.symbol,
            contract_size=spec.contract_size,
            digits=spec.digits,
            point=spec.point,
            trade_tick_size=spec.trade_tick_size,
            trade_tick_value=spec.trade_tick_value,
            trade_tick_value_profit=spec.trade_tick_value_profit,
            trade_tick_value_loss=spec.trade_tick_value_loss,
            volume_min=spec.volume_min,
            volume_max=spec.volume_max,
            volume_step=spec.volume_step,
            currency_base=spec.currency_base,
            currency_profit=spec.currency_profit,
            currency_margin=spec.currency_margin,
            captured_at=__import__(
                "datetime"
            ).datetime.now(
                __import__("datetime").timezone.utc
            ),
        )

        self.session.add(record)
        self.session.flush()

        return record


class MarketDataRepository:

    def __init__(self, session: Session):
        self.session = session

    def save_bars(self, symbol, timeframe, dataframe):
        if dataframe.empty:
            return 0

        from sqlalchemy.dialects.sqlite import insert

        statement = insert(MarketBar)
        statement = statement.on_conflict_do_update(
            index_elements=[
                "symbol",
                "timeframe",
                "timestamp",
            ],
            set_={
                "open": statement.excluded.open,
                "high": statement.excluded.high,
                "low": statement.excluded.low,
                "close": statement.excluded.close,
                "tick_volume": statement.excluded.tick_volume,
                "spread": statement.excluded.spread,
                "real_volume": statement.excluded.real_volume,
            },
        )

        for start in range(
            0,
            len(dataframe),
            _MARKET_BAR_BATCH_SIZE,
        ):
            batch = dataframe.iloc[
                start:start + _MARKET_BAR_BATCH_SIZE
            ].to_dict("records")

            records = [
                {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "timestamp": row["time"].to_pydatetime(),
                    "open": row["open"],
                    "high": row["high"],
                    "low": row["low"],
                    "close": row["close"],
                    "tick_volume": int(row["tick_volume"]),
                    "spread": int(row["spread"]),
                    "real_volume": int(row["real_volume"]),
                }
                for row in batch
            ]

            self.session.execute(statement, records)

        return len(dataframe)


class RiskRepository:

    def __init__(self, session: Session):
        self.session = session

    def save(
        self,
        account_snapshot_id,
        symbol_spec_id,
        request,
        result,
    ):

        record = RiskCalculation(
            account_snapshot_id=account_snapshot_id,
            symbol_spec_id=symbol_spec_id,
            direction=request.direction.value,
            entry_price=request.entry_price,
            stop_loss=request.stop_loss,
            take_profit=request.take_profit,
            risk_percent=request.risk_percent,
            risk_amount=result.risk_amount,
            lot_size=result.final_volume,
            estimated_loss=result.estimated_loss,
            estimated_margin=result.estimated_margin,
            reward_risk_ratio=result.reward_risk_ratio,
            setup_label=request.setup_label,
            status=result.status.value,
            rejection_reasons="; ".join(
                result.rejection_reasons
            ) or None,
            created_at=result.created_at,
        )

        self.session.add(record)
        self.session.flush()

        return record