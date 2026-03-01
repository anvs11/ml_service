import uuid
from fastapi.testclient import TestClient
from utils.constants import MODEL_PRICING

def generate_unique_email():
    return f"test_{uuid.uuid4().hex}@example.com"

def test_balance_initial_value_after_registration(client: TestClient):
    """
    После регистрации пользователь получает начальный баланс (100 кредитов)
    """
    email = generate_unique_email()
    password = "pass123!"

    client.post("/auth/register", json={"email": email, "password": password})

    client.post("/auth/login/json", json={"email": email, "password": password})

    balance_resp = client.get("/balance/check")
    assert balance_resp.status_code == 200
    assert balance_resp.json()["balance"] == 100

def test_balance_recharge_success(client: TestClient):
    """
    Успешное пополнение баланса
    """
    email = generate_unique_email()
    password = "pass123!"
    client.post("/auth/register", json={"email": email, "password": password})
    client.post("/auth/login/json", json={"email": email, "password": password})

    recharge_amount = 250
    resp = client.post("/balance/recharge", json={"amount": recharge_amount})
    assert resp.status_code == 200
    data = resp.json()
    assert data["balance"] == 100 + recharge_amount

    balance_resp = client.get("/balance/check")
    assert balance_resp.json()["balance"] == 350

def test_balance_recharge_invalid_amount(client: TestClient):
    """
    Пополнение с некорректной суммой (<= 0) - ошибка
    """
    email = generate_unique_email()
    password = "pass123!"
    client.post("/auth/register", json={"email": email, "password": password})
    client.post("/auth/login/json", json={"email": email, "password": password})

    for invalid_amount in [0, -10, -100]:
        resp = client.post("/balance/recharge", json={"amount": invalid_amount})
        assert resp.status_code == 400, f"Expected error for amount={invalid_amount}"

def test_transaction_history_contains_recharge(client: TestClient):
    """
    История транзакций содержит запись о пополнении
    """
    email = generate_unique_email()
    password = "pass123!"
    client.post("/auth/register", json={"email": email, "password": password})
    client.post("/auth/login/json", json={"email": email, "password": password})

    client.post("/balance/recharge", json={"amount": 50})

    resp = client.get("/history/transactions")
    assert resp.status_code == 200
    data = resp.json()
    transactions = data["transactions"]
    assert len(transactions) >= 2  # регистрация (100) + пополнение (50)

    recharge_tx = next(
        (t for t in transactions if t["tx_type"] == "recharge" and t["amount"] == 50),
        None
    )
    assert recharge_tx is not None
    assert recharge_tx["amount"] == 50
    assert "Recharged" in recharge_tx["description"]

def test_insufficient_balance_returns_402(client: TestClient):
    """
    API возвращает 402 при недостатке средств
    """
    email = generate_unique_email()
    password = "pass123!"
    client.post("/auth/register", json={"email": email, "password": password})
    client.post("/auth/login/json", json={"email": email, "password": password})

    balance_resp = client.get("/balance/check")
    assert balance_resp.json()["balance"] == 100

    pred_data = {"input_text": "This is a test", "model_id": "EXPENSIVE_MODEL"}
    response = client.post("/predict", json=pred_data)

    assert response.status_code == 402
    assert "insufficient balance" in response.json()["detail"].lower()