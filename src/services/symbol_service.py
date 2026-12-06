from sqlalchemy.orm import Session

from src.infrastructure.mt5.symbol_reader import SymbolReader
from src.infrastructure.database.repositories import SymbolRepository


class SymbolService:

    def __init__(
        self,
        reader: SymbolReader,
        session: Session,
    ):

        self.reader = reader
        self.repository = SymbolRepository(session)
        self.session = session

    def sync_symbol(self, symbol: str):

        spec = self.reader.get_symbol_spec(symbol)

        saved = self.repository.save(spec)

        self.session.commit()

        return spec, saved