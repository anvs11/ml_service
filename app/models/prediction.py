from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime, timezone
from enum import Enum

if TYPE_CHECKING:
    from models.user import User
    from models.ml_model import MLModel

class TaskStatus(str, Enum):
    """
    Статусы задачи предсказания

    Наследование от str позволяет использовать значения как строки
    """
    PENDING = "pending"
    VALIDATED = "validated"
    COMPLETED = "completed"
    FAILED = "failed"


class Prediction(SQLModel, table=True):
    """
    Запрос пользователя на ML-предсказание

    Хранит входной текст, статус обработки и результат
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: str = Field(unique=True, index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    model_id: str = Field(foreign_key="mlmodel.model_id", index=True)
    input_text: str
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[str] = None
    error: Optional[str] = None
    creation_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # связь с пользователем и ml-моделью
    user: Optional["User"] = Relationship()
    #  ML-модель не должна знать о своих предсказаниях, поэтому связь односторонняя
    ml_model: Optional["MLModel"] = Relationship()