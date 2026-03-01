from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from models.user import User

class Wallet(SQLModel, table=True):
    """
    Кошелёк пользователя для управления балансом

    Каждый пользователь имеет ровно один кошелёк
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True)
    balance: int = Field(default=0, ge=0)  # ge=0 - greater or equal to 0

    # связь с пользователем
    user: Optional["User"] = Relationship(back_populates="wallet")