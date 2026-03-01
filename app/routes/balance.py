from fastapi import APIRouter, HTTPException, status, Depends
from sqlmodel import Session
from dependencies.auth import get_current_user_universal  # ← ИМЕННО ЭТОТ ИМПОРТ
from database.database import get_session
from services.balance import recharge_balance
from services.crud.wallet import get_wallet_by_user_id
from models.wallet import Wallet
from models.user import User
from schemas.balance import BalanceResponse, RechargeRequest

balance_router = APIRouter(prefix="/balance", tags=["Balance"])

@balance_router.get("/check")
def check_balance(
    current_user: User = Depends(get_current_user_universal),  # ← ИСПОЛЬЗУЕМ УНИВЕРСАЛЬНУЮ ЗАВИСИМОСТЬ
    session: Session = Depends(get_session)
):
    wallet = session.get(Wallet, current_user.id)
    if not wallet:
        raise HTTPException(404, "Wallet not found")
    return {"balance": wallet.balance}

@balance_router.post("/recharge", response_model=BalanceResponse)
def recharge_balance_endpoint(
    request: RechargeRequest,
    current_user: User = Depends(get_current_user_universal),  # ← ТО ЖЕ САМОЕ
    session: Session = Depends(get_session)
):
    if request.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be positive"
        )
    try:
        recharge_balance(current_user.id, request.amount, session)
        session.commit()
        wallet = get_wallet_by_user_id(current_user.id, session)
        if not wallet:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found after recharge"
            )
        return BalanceResponse(user_id=current_user.id, balance=wallet.balance)
    except ValueError as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail="Failed to recharge balance")