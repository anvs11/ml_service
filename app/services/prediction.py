from sqlmodel import Session
import uuid
from models.prediction import Prediction, TaskStatus
from services.crud.ml_model import get_model_by_id
from services.balance import deduct_balance

def create_prediction(
        user_id: int,
        model_id: str,
        input_text: str,
        session: Session
) -> Prediction:
    """
    Создать запрос на предсказание
    Автоматически списывает кредиты за предсказание
    """
    model = get_model_by_id(model_id, session)
    if not model:
        raise ValueError(f"Model '{model_id}' not found")
    # валидация текста аналогично domain_model.py
    if not input_text or not input_text.strip():
        raise ValueError("Text cannot be empty")
    if len(input_text) > model.max_text_len:
        raise ValueError(f"Text too long. Maximum allowed: {model.max_text_len} chars")

    prediction = Prediction(
        task_id=str(uuid.uuid4()),
        user_id=user_id,
        model_id=model_id,
        input_text=input_text,
        status=TaskStatus.PENDING
    )
    session.add(prediction)

    deduct_balance(user_id, model.cost, session)

    session.commit()
    session.refresh(prediction)
    return prediction