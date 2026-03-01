from fastapi import APIRouter, HTTPException, status, Depends
from sqlmodel import select, Session
from database.database import get_session
from models.prediction import Prediction
from models.transaction import Transaction
from models.user import User
from dependencies.auth import get_current_user_universal
from schemas.history import (
    PredictionHistoryItem,
    TransactionHistoryItem,
    PredictionsHistoryResponse,
    TransactionsHistoryResponse
)

history_router = APIRouter(prefix="/history", tags=["History"])

@history_router.get("/predictions", response_model=PredictionsHistoryResponse)
def get_predictions_history(
    current_user: User = Depends(get_current_user_universal),
    session: Session = Depends(get_session)
):
    stmt = select(Prediction).where(Prediction.user_id == current_user.id)
    predictions = session.exec(stmt).all()
    items = [
        PredictionHistoryItem(
            task_id=p.task_id,
            model_id=p.model_id,
            input_text=p.input_text,
            status=p.status.value,
            result=p.result,
            creation_time=p.creation_time
        )
        for p in predictions
    ]
    return PredictionsHistoryResponse(predictions=items)

@history_router.get("/transactions", response_model=TransactionsHistoryResponse)
def get_transactions_history(
    current_user: User = Depends(get_current_user_universal),
    session: Session = Depends(get_session)
):
    stmt = select(Transaction).where(Transaction.user_id == current_user.id)
    transactions = session.exec(stmt).all()

    items = [
        TransactionHistoryItem(
            tx_id=t.tx_id,
            amount=t.amount,
            tx_type=t.tx_type,
            description=t.description,
            timestamp=t.timestamp
        )
        for t in transactions
    ]
    return TransactionsHistoryResponse(transactions=items)