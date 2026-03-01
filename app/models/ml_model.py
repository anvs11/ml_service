from sqlmodel import SQLModel, Field
from typing import Optional

class MLModel(SQLModel, table=True):
    """
    ML модель, доступная системе

    Описывает параметры модели: стоимость, ограничения, название
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    model_id: str = Field(unique=True, index=True)
    name: str
    cost: int = Field(gt=0) # gt=0 - greater than 0
    max_text_len: int = Field(default=512, gt=0)