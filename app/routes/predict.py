import uuid
import json
import pika
import logging
from dependencies.auth import get_current_user_universal
from models.user import User
from fastapi import APIRouter, HTTPException, status, Depends
from sqlmodel import Session, select
from database.database import get_session
from database.config import get_settings
from models.prediction import Prediction, TaskStatus
from models.wallet import Wallet
from schemas.prediction import PredictionRequest, PredictionResponse
from services.balance import deduct_balance
from services.rm.rm import send_task
from utils.constants import MODEL_PRICING, DEFAULT_COST

logger = logging.getLogger(__name__)

settings = get_settings()
predict_router = APIRouter(prefix="/predict", tags=["Predict"])


@predict_router.post("", response_model=PredictionResponse)
def predict(
    request: PredictionRequest,
    current_user: User = Depends(get_current_user_universal),  # ← получаем пользователя из JWT
    session: Session = Depends(get_session)
):
    user_id = current_user.id
    wallet = session.get(Wallet, user_id)
    cost = MODEL_PRICING.get(request.model_id, DEFAULT_COST)

    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    if wallet.balance < cost:
        raise HTTPException(status_code=402, detail="Insufficient balance")

    task_id = str(uuid.uuid4())

    prediction = Prediction(
        task_id=task_id,
        user_id=user_id,
        model_id=request.model_id,
        input_text=request.input_text,
        status=TaskStatus.PENDING
    )
    session.add(prediction)

    logger.info(f"Saving prediction to DB: {task_id}")
    session.commit()
    session.refresh(wallet)
    logger.info(f"Prediction saved to DB: {task_id}")

    task_data = {
        "task_id": task_id,
        "user_id": user_id,
        "input_text": request.input_text,
        "model_id": request.model_id,
        "cost": cost
    }

    try:
        logger.info(f"Sending task to RabbitMQ: {task_id}")
        send_task(task_data)
        logger.info(f"Task sent to RabbitMQ: {task_id}")
    except Exception as e:
        logger.error(f"RabbitMQ error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to queue prediction task")

    return PredictionResponse(
        task_id=task_id,
        status="pending",
        result=None,
        new_balance=None
    )

@predict_router.get("/{task_id}", response_model=PredictionResponse)
def get_prediction_status(
    task_id: str,
    current_user: User = Depends(get_current_user_universal),  # ← добавь защиту
    session: Session = Depends(get_session)
):
    logger.info(f"Fetching status for task_id: {task_id}")
    prediction = session.exec(
        select(Prediction).where(Prediction.task_id == task_id)
    ).first()

    if not prediction:
        logger.warning(f"Task not found: {task_id}")
        raise HTTPException(status_code=404, detail="Task not found")

    if prediction.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    logger.info(f"Found task {task_id}: status={prediction.status}, result={prediction.result}")
    return PredictionResponse(
        task_id=prediction.task_id,
        status=prediction.status.value.lower(),  # "pending", "completed", "failed"
        result=prediction.result,
        error=prediction.error,
        new_balance=None
    )


