from pydantic import BaseModel, EmailStr
from pydantic import Field

class UserRegister(BaseModel):
    """
    Валидация данных при регистрации нового пользователя
    """
    email: EmailStr
    password: str = Field(..., min_length=8)

class UserLogin(BaseModel):
    """
    Валидация данных при входе в систему
    """
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    """
    Формат ответа API при успешной регистрации/логине
    """
    id: int
    email: EmailStr
    is_admin: bool
    model_config = {"from_attributes": True}