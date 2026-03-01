import time
import pytest
from fastapi.testclient import TestClient
from utils.constants import MODEL_PRICING
import uuid

def generate_unique_email():
    return f"test_{uuid.uuid4().hex}@example.com"

def test_full_user_journey(client: TestClient):
    # Регистрация
    email = generate_unique_email()
    password = "pass123!"
    reg_data = {"email": email, "password": password}
    response = client.post("/auth/register", json=reg_data)
    assert response.status_code == 201

    # Вход и получение cookie
    login_data = {"email": email, "password": password}
    response = client.post("/auth/login/json", json=login_data)
    assert response.status_code == 200

    # Проверка начального баланса
    response = client.get("/balance/check")
    assert response.status_code == 200
    initial_balance = response.json()["balance"]
    assert initial_balance == 100

    # Пополнение баланса
    recharge_amount = 50
    response = client.post("/balance/recharge", json={"amount": recharge_amount})
    assert response.status_code == 200

    # Проверка баланса после пополнения
    response = client.get("/balance/check")
    assert response.status_code == 200
    balance_after_recharge = response.json()["balance"]
    assert balance_after_recharge == initial_balance + recharge_amount

    # Отправка ML-запроса
    pred_data = {"input_text": "I love testing!", "model_id": "MSA"}
    response = client.post("/predict", json=pred_data)
    assert response.status_code == 200
    task_id = response.json()["task_id"]

    # Ждём обработки
    max_wait = 30
    for _ in range(max_wait):
        response = client.get(f"/predict/{task_id}")
        if response.json()["status"] == "completed":
            result_data = response.json()
            break
        time.sleep(1)
    else:
        pytest.fail(f"Task {task_id} did not complete within {max_wait} seconds")

    assert result_data["result"] in ["Very Positive", "Positive", "Neutral", "Negative", "Very Negative"]

    # Проверяем баланс после списания
    response = client.get("/balance/check")
    assert response.status_code == 200
    final_balance = response.json()["balance"]
    msa_cost = MODEL_PRICING["MSA"]
    expected_balance = balance_after_recharge - msa_cost
    assert final_balance == expected_balance

    # Проверяем историю предсказаний
    response = client.get("/history/predictions")
    assert response.status_code == 200
    data = response.json()
    predictions = data["predictions"]
    assert len(predictions) >= 1
    assert any(p["task_id"] == task_id for p in predictions)

    # Проверяем историю транзакций
    response = client.get("/history/transactions")
    assert response.status_code == 200
    data = response.json()
    transactions = data["transactions"]
    assert len(transactions) >= 2  # пополнение + списание

    # Проверяем наличие операции пополнения
    recharge_tx = next(
        (t for t in transactions if t["tx_type"] == "recharge" and t["amount"] == recharge_amount),
        None
    )
    assert recharge_tx is not None
    assert recharge_tx["amount"] == recharge_amount

    # Проверяем наличие операции списания
    prediction_tx = next((t for t in transactions if t["tx_type"] == "prediction"), None)
    assert prediction_tx is not None
    assert prediction_tx["amount"] == -msa_cost
