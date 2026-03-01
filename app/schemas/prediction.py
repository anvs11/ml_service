from pydantic import BaseModel, Field
from typing import Optional

class PredictionRequest(BaseModel):
    """
    Входные данные от клиента
    """
    input_text: str = Field(..., min_length=1)
    model_id: str = "MSA"

class PredictionResponse(BaseModel):
    """
    Ответ сервера клиенту
    """
    task_id: str
    status: str
    result: Optional[str] = None
    error: Optional[str] = None
    new_balance: Optional[int] = None