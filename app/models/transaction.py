from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime, timezone

if TYPE_CHECKING:
    from models.user import User


class Transaction(SQLModel, table=True):
    """
    Запись об изменении баланса пользователя

    Фиксирует пополнения и списания с описанием операции
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    tx_id: str = Field(unique=True, index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    amount: int
    tx_type: str = Field(index=True)  # recharge или prediction
    description: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # связь с пользователем
    user: Optional["User"] = Relationship()