from enum import Enum
from typing import Optional


class BrantaPaymentExceptionReason(str, Enum):
    # The API key was issued for a different environment than the one the SDK is set to. Nothing was sent.
    ApiKeyWrongEnvironment = "api_key_wrong_environment"


class BrantaPaymentException(Exception):
    def __init__(self, message: str = "", reason: Optional[BrantaPaymentExceptionReason] = None) -> None:
        super().__init__(message)
        self.reason = reason


class IncompleteError(Exception):
    pass
