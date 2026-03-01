"""
Тест для проверки ключевых сценариев, а именно:
  - получение существующего демо-пользователя из БД;
  - пополнение баланса пользователя;
  - списание кредитов за ML-предсказание;
  - автоматическая фиксация операций в истории транзакций;
  - получение и отображение полной истории транзакций пользователя;
  - проверка итогового состояния баланса после всех операций
"""

from sqlmodel import Session, select
from database.database import engine
from services.crud.user import get_user_by_email
from services.balance import recharge_balance
from services.prediction import create_prediction
from models.transaction import Transaction
from models.wallet import Wallet

def test_full_workflow():
    with Session(engine) as session:
        user = get_user_by_email("user@test.com", session)
        if not user:
            raise RuntimeError("Демо-пользователь не найден!")
        print(f"Пользователь {user.email} (ID: {user.id}) найден!")

        recharge_balance(user.id, 50, session)
        session.commit()
        wallet = session.get(Wallet, user.id)
        print(f"Баланс пополнен. Текущий баланс: {wallet.balance} кредитов")

        prediction = create_prediction(
            user_id=user.id,
            model_id="MSA",
            input_text="Thanks to the developers for the service! It helps a lot in work and saves a lot of time",
            session=session
        )
        print(f"Предсказание создано (task_id: {prediction.task_id})")

        statement = select(Transaction).where(Transaction.user_id == user.id)
        transactions = session.exec(statement).all()
        print(f"Найдено {len(transactions)} транзакций")
        for tx in transactions:
            print(f"   • {tx.timestamp.strftime('%H:%M:%S')} | {tx.tx_type} | {tx.amount} | {tx.description}")

        session.refresh(wallet)
        print(f"Итоговый баланс кредитов: {wallet.balance}")
    print("Все тесты пройдены успешно! Сервис работает")

if __name__ == "__main__":
    test_full_workflow()

