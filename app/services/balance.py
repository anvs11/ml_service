from sqlmodel import Session
from models.wallet import Wallet
from services.crud.transaction import create_transaction

def recharge_balance(user_id:int, amount: int, session: Session) -> None:
    """Пополнение баланса пользователя"""
    if amount <= 0:
        raise ValueError("Recharge amount must be positive")
    wallet = session.get(Wallet, user_id)
    if not wallet:
        raise ValueError("Wallet not found")

    wallet.balance += amount
    session.add(wallet)

    create_transaction(
        user_id=user_id,
        amount=amount,
        tx_type="recharge",
        description=f"Recharged {amount} credits",
        session=session
    )

def deduct_balance(user_id: int, amount: int, session: Session) -> None:
    """Возможность списания оплаты за операцию"""
    if amount <= 0:
        raise ValueError("Deduction amount must be positive")
    wallet = session.get(Wallet, user_id)
    if not wallet:
        raise ValueError("Wallet not found")
    if wallet.balance < amount:
        raise ValueError("Insufficient balance")
    wallet.balance -= amount
    session.add(wallet)

    create_transaction(
        user_id=user_id,
        amount=-amount,
        tx_type="prediction",
        description=f"Charged {amount} credits for prediction",
        session=session
    )