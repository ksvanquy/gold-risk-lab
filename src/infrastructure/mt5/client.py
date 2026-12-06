import MetaTrader5 as mt5

from config.settings import settings
from src.core.exceptions import MT5ConnectionError


class MT5Client:

    def __init__(self):
        self._connected = False

    def connect(self) -> None:

        kwargs = {}

        if settings.mt5_path:
            kwargs["path"] = settings.mt5_path

        if settings.mt5_login is not None:
            kwargs["login"] = settings.mt5_login

        if settings.mt5_password:
            kwargs["password"] = settings.mt5_password

        if settings.mt5_server:
            kwargs["server"] = settings.mt5_server

        initialized = mt5.initialize(**kwargs)

        if not initialized:
            error = mt5.last_error()

            raise MT5ConnectionError(
                f"Cannot initialize MT5: {error}"
            )

        terminal = mt5.terminal_info()

        if terminal is None:
            error = mt5.last_error()
            mt5.shutdown()

            raise MT5ConnectionError(
                f"Cannot read terminal info: {error}"
            )

        self._connected = True

    def disconnect(self) -> None:

        if self._connected:
            mt5.shutdown()
            self._connected = False

    def is_connected(self) -> bool:

        if not self._connected:
            return False

        return mt5.terminal_info() is not None

    def ensure_connected(self) -> None:

        if not self.is_connected():
            raise MT5ConnectionError(
                "MT5 is not connected."
            )

    def __enter__(self):

        self.connect()
        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback
    ):

        self.disconnect()