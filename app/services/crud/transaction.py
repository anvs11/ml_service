from sqlmodel import Session
from models.transaction import Transaction
import uuid

def create_transaction(
    user_id: int,
    amount: int,
    tx_type: str,
    description: str,
    session: Session
) -> Transaction:
    tx = Transaction(
    tx_id=str(uuid.uuid4()),
    user_id=user_id,
    amount=amount,
    tx_type=tx_type,
    description=description
    )
    session.add(tx)
    return tx

