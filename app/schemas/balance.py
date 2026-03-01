from pydantic import BaseModel

class BalanceResponse(BaseModel):
    user_id: int
    balance: int

class RechargeRequest(BaseModel):
    amount: int
