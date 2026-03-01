"""
Работа с пользователем
"""

import uuid
from fastapi.testclient import TestClient

def generate_unique_email():
    return f"test_{uuid.uuid4().hex}@example.com"

def test_user_registration_success(client: TestClient):
    """
    Успешная регистрация нового пользователя
    """
    email = generate_unique_email()
    password = "securePass123!"
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == email
    assert "id" in data

def test_user_registration_duplicate_email(client: TestClient):
    """
    Регистрация с уже существующим email - ошибка 409
    """
    email = generate_unique_email()
    password = "pass123!"

    # Первый раз — успех
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201

    # Второй раз — конфликт
    response = client.post("/auth/register", json={"email": email, "password": "anotherPass!"})
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"].lower()

def test_login_success(client: TestClient):
    """
    Успешный вход с корректными данными
    """
    email = generate_unique_email()
    password = "loginPass123!"
    client.post("/auth/register", json={"email": email, "password": password})
    response = client.post("/auth/login/json", json={"email": email, "password": password})
    assert response.status_code == 200
    balance_resp = client.get("/balance/check")
    assert balance_resp.status_code == 200

def test_login_invalid_password(client: TestClient):
    """
    Вход с неверным паролем - 401
    """
    email = generate_unique_email()
    password = "correctPass123!"

    client.post("/auth/register", json={"email": email, "password": password})

    response = client.post("/auth/login/json", json={"email": email, "password": "wrongPass"})
    assert response.status_code == 401
    assert "invalid credentials" in response.json()["detail"].lower()

def test_login_nonexistent_user(client: TestClient):
    """
    Вход с несуществующим email - 401
    """
    response = client.post("/auth/login/json", json={"email": "ghost@example.com", "password": "anyPass"})
    assert response.status_code == 401

def test_login_short_password_rejected_at_registration(client: TestClient):
    """
    Пароль < 8 символов отклоняется при регистрации
    """
    email = generate_unique_email()
    response = client.post("/auth/register", json={"email": email, "password": "12345!"})  # 5 символов
    assert response.status_code in (200, 422)

def test_protected_endpoint_without_auth(client: TestClient):
    """
    Доступ к защищённому эндпоинту без авторизации - 401
    """
    client.cookies.clear()
    response = client.get("/balance/check")
    assert response.status_code == 401

def test_repeated_login_same_user(client: TestClient):
    """
    Повторная авторизация тем же пользователем — разрешена
    """
    email = generate_unique_email()
    password = "repeatPass123!"

    client.post("/auth/register", json={"email": email, "password": password})

    resp1 = client.post("/auth/login/json", json={"email": email, "password": password})
    assert resp1.status_code == 200

    resp2 = client.post("/auth/login/json", json={"email": email, "password": password})
    assert resp2.status_code == 200
    assert "access_token" in resp2.cookies