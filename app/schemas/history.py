from pydantic import BaseModel
from typing import List
from datetime import datetime

class PredictionHistoryItem(BaseModel):
    task_id: str
    model_id: str
    input_text: str
    status: str
    result: str | None
    creation_time: datetime

class TransactionHistoryItem(BaseModel):
    tx_id: str
    amount: int
    tx_type: str
    description: str
    timestamp: datetime

class PredictionsHistoryResponse(BaseModel):
    predictions: List[PredictionHistoryItem]

class TransactionsHistoryResponse(BaseModel):
    transactions: List[TransactionHistoryItem]