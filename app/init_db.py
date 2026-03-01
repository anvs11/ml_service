"""
Инициализация базы данных демо-данными:
  - создание таблиц в PostgreSQL на основе ORM-моделей;
  - добавление демо-пользователя и демо-администратора;
  - автоматическое создание кошелька для каждого пользователя;
  - пополнение баланса;
  - регистрация базовой ML-модели
"""

from sqlmodel import SQLModel, Session
from database.database import engine
from services.crud.user import create_user
from services.balance import recharge_balance

from models.user import User
from models.wallet import Wallet
from models.ml_model import MLModel
from models.transaction import Transaction
from models.prediction import Prediction

def init_and_populate():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        if session.get(User, 1): # идемпотентность
            print("Demo data already exists")
            return
        user = User(email="user@test.com", password="UserPass123!")
        create_user(user, session)
        recharge_balance(user.id, 100, session)

        admin = User(email="admin@test.com", password="AdminPass123!", is_admin=True)
        create_user(admin, session)
        recharge_balance(admin.id, 1000, session)

        model = MLModel(
            model_id="MSA",
            name="Multilingual Sentiment Analysis",
            cost=1
        )
        session.add(model)
        session.commit()
        print("Demo data created successfully!")

if __name__ == "__main__":
    init_and_populate()
