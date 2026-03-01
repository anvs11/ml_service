import time
from fastapi import HTTPException, status
from jose import jwt, JWTError
from database.config import get_settings
import logging

logger = logging.getLogger(__name__)

settings = get_settings()
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = 3600


def create_access_token(email: str) -> str:
    expire = int(time.time()) + ACCESS_TOKEN_EXPIRE_SECONDS
    payload = {"sub": email, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_access_token(token: str) -> dict:
    try:
        logger.debug(f"Attempting to decode token: {token[:20]}...")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        logger.debug(f"Decoded payload: {payload}")

        exp = payload.get("exp")
        if exp is None:
            raise HTTPException(status_code=400, detail="Token has no expiration")

        current_time = int(time.time())
        logger.debug(f"Current time: {current_time}, Token expires at: {exp}")

        if current_time > exp:
            logger.warning("Token expired")
            raise HTTPException(status_code=403, detail="Token expired")

        return payload

    except JWTError as e:
        logger.error(f"JWT decode error: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")