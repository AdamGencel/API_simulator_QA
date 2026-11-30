from datetime import UTC, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any, NamedTuple

from pydantic import (
    AfterValidator,
    AliasPath,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    NaiveDatetime,
)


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


PENDING_STATE = QuoteState(QuoteStatus.PENDING, PaymentStatus.PENDING)
ACCEPTED_STATE = QuoteState(QuoteStatus.ACCEPTED, PaymentStatus.PROCESSING)
_SETTLED_STATE = QuoteState(QuoteStatus.PAYMENT_OUT_PROCESSED, PaymentStatus.SUCCESS)
_EXPIRED_STATE = QuoteState(QuoteStatus.EXPIRED, PaymentStatus.EXPIRED)
_FINAL_STATES = frozenset({_SETTLED_STATE, _EXPIRED_STATE})
ACCEPTANCE_WINDOW = timedelta(seconds=20)
# The simulator stamps quote times in whole seconds, so a quote may expire up to 1 s early.
EARLIEST_EXPIRY_AGE = ACCEPTANCE_WINDOW - timedelta(seconds=1)


class _ApiResponse(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")


class Wallet(_ApiResponse):
    id: int
    currency: str = Field(validation_alias=AliasPath("currency", "code"))
    precision: int = Field(validation_alias=AliasPath("currency", "quantityPrecision"))
    balance: Decimal
    status: WalletStatus


class Quote(_ApiResponse):
    uuid: str
    source_currency: str = Field(validation_alias="from")
    target_currency: str = Field(validation_alias="to")
    source_wallet_id: int = Field(validation_alias=AliasPath("usePayInMethod", "id"))
    target_wallet_id: int = Field(validation_alias=AliasPath("usePayOutMethod", "id"))
    source_amount: Decimal = Field(validation_alias="amountIn")
    service_fee: Decimal = Field(validation_alias="fee")
    price: Decimal
    output_amount: Decimal = Field(validation_alias="amountOut")
    quote_status: QuoteStatus = Field(validation_alias="quoteStatus")
    payment_status: PaymentStatus = Field(validation_alias="paymentStatus")
    created_at: datetime = Field(validation_alias="dateCreated")
    acceptance_expires_at: datetime = Field(validation_alias="acceptanceExpiryDate")

    @property
    def state(self) -> QuoteState:
        return QuoteState(self.quote_status, self.payment_status)

    @property
    def is_settled(self) -> bool:
        return self.state == _SETTLED_STATE

    @property
    def is_expired(self) -> bool:
        return self.state == _EXPIRED_STATE

    @property
    def is_final(self) -> bool:
        return self.state in _FINAL_STATES


class Account(_ApiResponse):
    # A validation error quotes its input, and this input holds the token.
    model_config = ConfigDict(hide_input_in_errors=True)

    access_token: str = Field(repr=False)
    token_expires_at: AwareDatetime = Field(validation_alias="expiry")


class Echo(_ApiResponse):
    # The simulator renders the token's expiry in UTC with no zone.
    token_expires_at: Annotated[
        NaiveDatetime, AfterValidator(lambda naive_utc: naive_utc.replace(tzinfo=UTC))
    ] = Field(validation_alias="auth_token_expiry_time")
    request_body: dict[str, Any] = Field(validation_alias="request_payload")
