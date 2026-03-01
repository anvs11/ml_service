from dataclasses import dataclass, field
from typing import List, Optional
import re
from datetime import datetime, timezone
from enum import Enum


class TaskStatus(str, Enum):
    """
    Статусы задачи предсказания

    Наследование от str позволяет использовать значения как строки
    """
    PENDING = "pending"
    VALIDATED = "validated"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Wallet:
    """Класс для управления балансом пользователя

    Attributes:
      user_id (int): Идентификатор пользователя, которому принадлежит баланс
      balance (int): Текущий баланс в кредитах
    """
    user_id: int
    balance: int = 0

    def __post_init__(self) -> None:
        if self.balance < 0:
            raise ValueError("Balance cannot be negative")

    def recharge(self, amount: int) -> None:
        """Пополнение баланса"""
        if amount <= 0:
            raise ValueError("Recharge amount must be positive")
        self.balance += amount

    def deduct(self, amount: int) -> bool:
        """Возможность списания оплаты за операцию"""
        if amount <= 0:
            raise ValueError("Deduction amount must be positive")
        if self.balance >= amount:
            self.balance -= amount
            return True
        return False


@dataclass
class User:
    """
    Класс для представления пользователя в системе.

    Attributes:
      id (int): Уникальный идентификатор пользователя
      email (str): Email пользователя
      password (str): Пароль пользователя
      is_admin (bool): Роль администратора
    """
    id: int
    email: str
    password: str
    is_admin: bool = False

    def __post_init__(self) -> None:
        self._validate_email()
        self._validate_password()

    def _validate_email(self) -> None:
        """Проверяет корректность введенного email."""
        email_pattern = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$')
        if not email_pattern.match(self.email):
            raise ValueError("Invalid email format")

    def _validate_password(self) -> None:
        """Проверяет корректность введенного пароля."""
        if len(self.password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not re.search(r'[^a-zA-Z0-9]', self.password):
            raise ValueError("Password must contain at least one special symbol")


@dataclass
class Admin(User):
    """
    Класс для реализации роли администратора

    Наследует все атрибуты и методы класса User, но имеет
    дополнительную возможность модерации пополнений
    (возможность просматривать историю трансляций попробую реализовать позднее)

    Attributes:
      id (int): Уникальный идентификатор администратора
      email (str): Email администратора
      password (str): Пароль администратора
      is_admin (bool): Роль администратора (всегда True)
    """

    def __post_init__(self) -> None:
        super().__post_init__()
        self.is_admin = True

    def top_up_user_balance(self, wallet: Wallet, amount: int) -> None:
        if amount <= 0:
            raise ValueError("Recharge amount must be positive")
        wallet.recharge(amount)


@dataclass
class MLModel:
    """
    Класс для проверки запроса перед отправкой в ML модель

    Attributes:
      model_id (str): Уникальный идентификатор модели (для возможности добавить
                      в будущем еще модели под другие задачи - масштабируемость)
      name (str): Понятное человеку название модели
      cost (int): Стоимость запроса в условных кредитах
      max_text_len (int): Максимальная длина текста в символах
    """
    model_id: str
    name: str
    cost: int
    max_text_len: int = 512

    def __post_init__(self) -> None:
        if self.cost <= 0:
            raise ValueError("Cost must be a positive integer")

    def validate_text(self, text: str) -> None:
        """Проверка на возможность обработать текст"""
        if not isinstance(text, str):
            raise ValueError("Input must be a string")
        if len(text.strip()) == 0:
            raise ValueError("Text cannot be empty")
        if len(text) > self.max_text_len:
            raise ValueError(f"Text too long. Maximum allowed: {self.max_text_len} characters")

    def get_cost(self) -> int:
        return self.cost


@dataclass
class Prediction:
    """
    Класс представляет один запрос пользователя на предсказание

    Attributes:
      task_id (str): Идентификатор задачи
      user_id (int): Идентификатор пользователя
      model_id (str): Идентификатор модели
      input_text (str): Входной текст для анализа
      status (TaskStatus): Текущий статус задачи
      result (Optional[str]): Результат предсказания
      error (Optional[str]): Описание ошибки, если не пройдена валидация
      creation_time (datetime): Время создания задачи
    """
    task_id: str
    user_id: int
    model_id: str
    input_text: str
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[str] = None
    error: Optional[str] = None
    creation_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def validate(self, model: MLModel) -> None:
        """Проверяет текст и обновляет статус"""
        if self.status != TaskStatus.PENDING:
            raise ValueError("Task is not in 'pending' state")
        try:
            model.validate_text(self.input_text)
            self.status = TaskStatus.VALIDATED
        except ValueError as e:
            self.status = TaskStatus.FAILED
            self.error = str(e)

    def mark_completed(self, prediction: str) -> None:
        """Фиксирует результат предсказания после успешной обработки
           и помечает задачу как завершенную"""
        if self.status != TaskStatus.VALIDATED:
            raise ValueError("Text must be validated")
        self.result = prediction
        self.status = TaskStatus.COMPLETED

    def is_validated(self) -> bool:
        """Возвращает True, если задача успешно прошла валидацию"""
        return self.status == TaskStatus.VALIDATED

    def has_failed(self) -> bool:
        """Возвращает True, если задача завершилась с ошибкой на этапе валидации"""
        return self.status == TaskStatus.FAILED


@dataclass
class Transaction:
    """
    Класс представляет запись об изменении баланса пользователя

    Attributes:
      tx_id (str): Уникальный идентификатор транзакции
      user_id (int): ID пользователя
      amount (int): Сумма изменения баланса (положительная — пополнение, отрицательная — списание)
      tx_type (str): Тип транзакции ("recharge" или "prediction")
      description (str): Описание операции
      timestamp (datetime): Время создания транзакции
    """
    tx_id: str
    user_id: int
    amount: int
    tx_type: str
    description: str  # чтобы пользователь видел, за что были списаны или начислены условные кредиты
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        """Проверяет валидность. Чтобы изменение баланса и описание операции
        не были пустыми, а также чтобы тип операции соответствовал имеющимся вариантам"""
        if self.amount == 0:
            raise ValueError("Transaction amount cannot be zero")
        if self.tx_type not in ("recharge", "prediction"):
            raise ValueError("Transaction type must be 'recharge' or 'prediction'")
        if not self.description.strip():
            raise ValueError("Transaction description cannot be empty")


def main() -> None:
    try:
        # создаю пользователя
        user = User(
            id=1,
            email="random@gmail.com",
            password="123!3214_pass"
        )

        wallet = Wallet(user_id=user.id, balance=0)

        # пополняю баланс
        wallet.recharge(15)
        print(f"Balance after recharge: {wallet.balance}")

        # создаю ML модель
        text_classifier = MLModel(
            model_id="MSA",
            name="Multilingual Sentiment Analysis",
            cost=1
        )
        # задаю задачу на предсказание
        prediction_task = Prediction(
            task_id="task_001",
            user_id=user.id,
            model_id=text_classifier.model_id,
            input_text="Этот сервис очень полезен. Я в восторге!"
        )

        # валидация текста, списание кредитов и имитация выполнения модели
        prediction_task.validate(text_classifier)
        if prediction_task.is_validated():
            print("Successful validation")
            cost = text_classifier.get_cost()
            if wallet.deduct(cost):
                print(f"Deducted {cost} credit. New balance: {wallet.balance}")
                prediction_result = "Very Positive"
                prediction_task.mark_completed(prediction_result)
                print(f"Prediction result: {prediction_task.result}")

                # cоздаю транзакцию списания
                tx = Transaction(
                    tx_id="tx_001",
                    user_id=user.id,
                    amount=-cost,
                    tx_type="prediction",
                    description=f"Списание за анализ тональности: task_{prediction_task.task_id}"
                )
                print(f"Transaction created: {tx.description}")
            else:
                print("Insufficient balance")
        else:
            print(f"Validation failed: {prediction_task.error}")
    except ValueError as e:
        print(f"Error: {e}")