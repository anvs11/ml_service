from sqlmodel import Session, select
from typing import Optional
from models.ml_model import MLModel

def get_model_by_id(model_id: str, session: Session) -> Optional[MLModel]:
    """Получить Ml-модель по id"""
    statement = select(MLModel).where(MLModel.model_id == model_id)
    return session.exec(statement).first()