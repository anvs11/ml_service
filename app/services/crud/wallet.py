from sqlmodel import Session, select
from typing import Optional
from models.wallet import Wallet

def get_wallet_by_user_id(user_id: int, session: Session) -> Optional[Wallet]:
    """Получить кошелёк по ID пользователя"""
    statement = select(Wallet).where(Wallet.user_id == user_id)
    return session.exec(statement).first()

def create_wallet_for_user(user_id: int, session: Session) -> Wallet:
    """Создать кошелек для пользователя с балансом 0"""
    wallet = Wallet(user_id=user_id, balance=0)
    session.add(wallet)
    return wallet
