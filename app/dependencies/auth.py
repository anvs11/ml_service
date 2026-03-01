import asyncio
import json
from fastapi import Depends, HTTPException, status, Request
from models.user import User
from database.database import get_session
from sqlmodel import Session
from services.crud.user import get_user_by_email
from utils.jwt_handler import verify_access_token
from utils.security import verify_password

# # === Для Web-интерфейса (cookies) ===
# oauth2_cookie = OAuth2PasswordBearerWithCookie(token_url="/auth/login")
#
# def get_current_user_from_cookie(
#     token: str = Depends(oauth2_cookie),
#     session: Session = Depends(get_session)
# ) -> User:
#     # Убираем внешние двойные кавычки
#     if token and token.startswith('"') and token.endswith('"'):
#         token = token[1:-1]
#         print(">>> AFTER QUOTE STRIP:", repr(token))
#
#     # Убираем "Bearer ", если остался
#     if token and token.startswith("Bearer "):
#         token = token[7:]
#         print(">>> AFTER BEARER STRIP:", repr(token))
#     try:
#         payload = verify_access_token(token)
#         email = payload["sub"]
#     except Exception:
#         raise HTTPException(status_code=401, detail="Invalid or expired token")
#     user = get_user_by_email(email, session)
#     if not user:
#         raise HTTPException(status_code=401, detail="User not found")
#     return user
#
# # ===  Для REST API / Swagger (Bearer header) ===
# bearer_security = HTTPBearer(auto_error=False)
#
# def get_current_user_from_header(
#     credentials: HTTPAuthorizationCredentials = Depends(bearer_security),
#     session: Session = Depends(get_session)
# ) -> User:
#     if not credentials or not credentials.credentials:
#         raise HTTPException(status_code=401, detail="Not authenticated")
#     try:
#         payload = verify_access_token(credentials.credentials)
#         email = payload["sub"]
#     except Exception:
#         raise HTTPException(status_code=401, detail="Invalid or expired token")
#     user = get_user_by_email(email, session)
#     if not user:
#         raise HTTPException(status_code=401, detail="User not found")
#     return user

async def get_current_user_universal(
    request: Request,
    session: Session = Depends(get_session)
) -> User:
    token = None

    # 1. Пробуем cookie
    token = request.cookies.get("access_token")
    if token:
        # Убираем кавычки, если есть
        if token.startswith('"') and token.endswith('"'):
            token = token[1:-1]
        # Убираем "Bearer ", если есть
        if token.startswith("Bearer "):
            token = token[7:]
    else:
        # 2. Пробуем заголовок Authorization
        auth = request.headers.get("Authorization")
        if auth and auth.startswith("Bearer "):
            token = auth[7:]
        else:
            # 3. Пробуем тело запроса как JSON (для бота!)
            try:
                body = await request.body()
                if body:
                    data = json.loads(body.decode())
                    email = data.get("email")
                    password = data.get("password")
                    if email and password:
                        user = get_user_by_email(email, session)
                        if user and verify_password(password, user.password):
                            return user
            except:
                pass

    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = verify_access_token(token)
        email = payload["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = get_user_by_email(email, session)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user