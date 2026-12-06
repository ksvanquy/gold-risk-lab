from sqlalchemy.orm import Session

from src.infrastructure.mt5.account_reader import AccountReader
from src.infrastructure.database.repositories import AccountRepository


class AccountService:

    def __init__(
        self,
        reader: AccountReader,
        session: Session,
    ):

        self.reader = reader
        self.repository = AccountRepository(session)
        self.session = session

    def sync_account(self):

        snapshot = self.reader.get_account_snapshot()

        account = self.repository.get_or_create(
            login=snapshot.login,
            server=snapshot.server,
            currency=snapshot.currency,
            leverage=snapshot.leverage,
        )

        saved_snapshot = self.repository.save_snapshot(
            account_id=account.id,
            snapshot=snapshot,
        )

        self.session.commit()

        return snapshot, saved_snapshot