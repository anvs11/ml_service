"""
Основной файл для регистрации и входа
"""
from fastapi import Response, Form, Body
from fastapi.responses import RedirectResponse
from utils.jwt_handler import create_access_token
from fastapi import APIRouter, HTTPException, status, Depends
from database.database import get_session
from database.config import get_settings
from services.crud.user import create_user, get_user_by_email
from services.balance import recharge_balance
from schemas.user import UserRegister, UserLogin, UserResponse
from models.user import User
from utils.security import verify_password
from pydantic import BaseModel
from typing import Optional

auth_router = APIRouter(prefix="/auth", tags=["Authentification"])

@auth_router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, session=Depends(get_session)):
    """
    Регистрация нового пользователя
    автоматически начисляется 100 демо-кредитов
    """
    if get_user_by_email(user_data.email, session):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )
    try:
        user = User(email=user_data.email, password=user_data.password)
        create_user(user, session)
        recharge_balance(user.id, 100, session)
        session.commit()
        session.refresh(user)
        return user
    except ValueError as e:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user"
        )

settings = get_settings()

# === Web-форма: form-data ===
@auth_router.post("/login")
def login_web(
    response: Response,
    email: str = Form(),
    password: str = Form(),
    session=Depends(get_session)
):
    user = get_user_by_email(email, session)
    if not user or not verify_password(password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    access_token = create_access_token(user.email)
    response.set_cookie(
        key=settings.COOKIE_NAME or "access_token",
        value=access_token,
        httponly=True,
        max_age=3600,
        secure=False,
        samesite="lax"
    )
    return {"user_id": user.id, "email": user.email}


# === Бот / REST API / Тесты: JSON ===
@auth_router.post("/login/json")
def login_json(
    response: Response,
    login_data: UserLogin,
    session=Depends(get_session)
):
    user = get_user_by_email(login_data.email, session)
    if not user or not verify_password(login_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    access_token = create_access_token(user.email)
    response.set_cookie(
        key=settings.COOKIE_NAME or "access_token",
        value=access_token,
        httponly=True,
        max_age=3600,
        secure=False,
        samesite="lax"
    )
    return {"user_id": user.id, "email": user.email}

@auth_router.get("/logout", response_class=RedirectResponse)
def logout():
    response = RedirectResponse(url="/")
    response.delete_cookie(settings.COOKIE_NAME or "access_token")
    return response