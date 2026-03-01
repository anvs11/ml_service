from sqlmodel import Session, select
from typing import Optional
from models.user import User
from .wallet import create_wallet_for_user
from utils.security import get_password_hash

def get_user_by_email(email: str, session: Session) -> Optional[User]:
    """Получить пользователя по email"""
    statement = select(User).where(User.email == email)
    return session.exec(statement).first()


def create_user(user: User, session: Session) -> User:
    """Создать нового пользователя с валидацией и проверкой уникальности email"""
    if get_user_by_email(user.email, session):
        raise ValueError("User with this email already exists")

    user._validate_email()
    user._validate_password()

    user.password = get_password_hash(user.password)
    session.add(user)
    session.flush()
    create_wallet_for_user(user.id, session)
    return user