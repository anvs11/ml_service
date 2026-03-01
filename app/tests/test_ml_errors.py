import uuid
from unittest.mock import patch
from fastapi.testclient import TestClient
from utils.constants import MODEL_PRICING

def generate_email():
    return f"test_{uuid.uuid4().hex}@example.com"

def test_predict_empty_text_returns_error(client: TestClient):
    """
    Пустой текст - ошибка валидации
    """
    email = generate_email()
    password = "pass123!"
    client.post("/auth/register", json={"email": email, "password": password})
    client.post("/auth/login/json", json={"email": email, "password": password})

    # Пустой текст
    resp = client.post("/predict", json={"input_text": "", "model_id": "MSA"})
    assert resp.status_code in (400, 422)

    # Отсутствует input_text
    resp = client.post("/predict", json={"model_id": "MSA"})
    assert resp.status_code in (400, 422)

def test_predict_very_long_text_handled_gracefully(client: TestClient):
    """
    Очень длинный текст — модель должна обработать (или хотя бы не упасть)
    """
    email = generate_email()
    password = "pass123!"
    client.post("/auth/register", json={"email": email, "password": password})
    client.post("/auth/login/json", json={"email": email, "password": password})

    long_text = "This is a very long text. " * 1000  # ~25k символов
    resp = client.post("/predict", json={"input_text": long_text, "model_id": "MSA"})
    assert resp.status_code in (200, 422)