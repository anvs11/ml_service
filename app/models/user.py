from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime, timezone
import re

if TYPE_CHECKING:
    from models.wallet import Wallet

class User(SQLModel, table=True):
    """
    Пользователь системы моего ML-сервиса

    Структура соответствует domain-model
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(
        unique=True,
        index=True,
        min_length=5,
        max_length=255
    )
    password: str
    is_admin: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    # связь с кошельком
    wallet: Optional["Wallet"] = Relationship(back_populates="user")

    def __init__(self, **data):
        # обращение к родительскому классу SQLModel, распаковка data как словаря с данными
        super().__init__(**data)
        self._validate_email()
        self._validate_password()

    def _validate_email(self) -> None:
        """Проверяет корректность введенного email"""
        email_pattern = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$')
        if not email_pattern.match(self.email):
            raise ValueError("Invalid email format")

    def _validate_password(self) -> None:
        """Проверяет корректность введенного пароля"""
        if len(self.password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not re.search(r'[^a-zA-Z0-9]', self.password):
            raise ValueError("Password must contain at least one special symbol")

