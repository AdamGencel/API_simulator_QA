from decimal import Decimal
from enum import StrEnum
from typing import NamedTuple

from pydantic import AliasPath, BaseModel, ConfigDict, Field


class WalletStatus(StrEnum):
    ACTIVE = "ACTIVE"


class QuoteStatus(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    PAYMENT_OUT_PROCESSED = "PAYMENT_OUT_PROCESSED"
    EXPIRED = "EXPIRED"


class PaymentStatus(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    EXPIRED = "EXPIRED"


class QuoteState(NamedTuple):
    quote_status: QuoteStatus
    payment_status: PaymentStatus

    def __str__(self) -> str:
        return f"{self.quote_status}/{self.payment_status}"


ACCEPTED_STATE = QuoteState(QuoteStatus.ACCEPTED, PaymentStatus.PROCESSING)
_SETTLED_STATE = QuoteState(QuoteStatus.PAYMENT_OUT_PROCESSED, PaymentStatus.SUCCESS)
_EXPIRED_STATE = QuoteState(QuoteStatus.EXPIRED, PaymentStatus.EXPIRED)
_FINAL_STATES = frozenset({_SETTLED_STATE, _EXPIRED_STATE})


class _ApiResponse(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")


class Wallet(_ApiResponse):
    id: int
    currency: str = Field(validation_alias=AliasPath("currency", "code"))
    balance: Decimal
    status: WalletStatus


class Quote(_ApiResponse):
    uuid: str
    output_amount: Decimal = Field(validation_alias="amountOut")
    quote_status: QuoteStatus = Field(validation_alias="quoteStatus")
    payment_status: PaymentStatus = Field(validation_alias="paymentStatus")

    @property
    def state(self) -> QuoteState:
        return QuoteState(self.quote_status, self.payment_status)

    @property
    def is_settled(self) -> bool:
        return self.state == _SETTLED_STATE

    @property
    def is_final(self) -> bool:
        return self.state in _FINAL_STATES
