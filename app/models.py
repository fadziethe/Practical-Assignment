"""Request and response models (Pydantic).

The API speaks camelCase on the wire (customerId, recipientId, createdAt) while
the Python code and database use snake_case. Pydantic aliases bridge the two.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class TransferCreate(BaseModel):
    """Body for POST /transfers."""

    model_config = ConfigDict(populate_by_name=True)

    customer_id: int = Field(alias="customerId")
    recipient_id: int = Field(alias="recipientId")
    # Amount is validated for range in the endpoint so we can return a clear
    # 400 message; here we only require that it is a number.
    amount: Decimal


class TransferOut(BaseModel):
    """A transfer as returned by the API."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    customer_id: int = Field(serialization_alias="customerId")
    recipient_id: int = Field(serialization_alias="recipientId")
    amount: Decimal
    fee: Decimal
    total: Decimal
    status: str
    created_at: datetime = Field(serialization_alias="createdAt")
