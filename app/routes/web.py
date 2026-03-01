from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from models.user import User
from models.transaction import Transaction
from models.wallet import Wallet
from models.prediction import Prediction, TaskStatus
from models.user import User as UserModel
from services.rm.rm import send_task
from services.balance import deduct_balance
import uuid
from sqlmodel import select, Session
from dependencies.auth import get_current_user_universal
from utils.jwt_handler import create_access_token
from utils.security import verify_password
from utils.jwt_handler import verify_access_token
from services.crud.user import get_user_by_email
from services.crud.user import create_user
from services.balance import recharge_balance as svc_recharge
from database.config import get_settings
from database.database import get_session
import logging
from utils.constants import MODEL_PRICING, DEFAULT_COST

logger = logging.getLogger(__name__)

settings = get_settings()
templates = Jinja2Templates(directory="view")
web_router = APIRouter()

# === Существующие GET-страницы ===

@web_router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    token = request.cookies.get("access_token")
    user = None
    if token:
        try:
            payload = verify_access_token(token.removeprefix("Bearer "))
            with next(get_session()) as session:
                user = get_user_by_email(payload["sub"], session)
        except:
            pass
    return templates.TemplateResponse("index.html", {"request": request, "user": user})

@web_router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    current_user: User = Depends(get_current_user_universal),
    session=Depends(get_session)
):
    # Баланс
    wallet = session.exec(select(Wallet).where(Wallet.user_id == current_user.id)).first()
    balance = wallet.balance if wallet else 0

    # История предсказаний
    predictions = session.exec(
        select(Prediction)
        .where(Prediction.user_id == current_user.id)
        .order_by(Prediction.creation_time.desc())
        .limit(10)
    ).all()

    # История транзакций (пополнения + списания)
    transactions = session.exec(
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.timestamp.desc())
        .limit(10)
    ).all()

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user": current_user,
        "balance": balance,
        "predictions": predictions,
        "transactions": transactions
    })

@web_router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

# === POST-эндпоинт для обработки формы входа ===

@web_router.post("/login", response_class=RedirectResponse)
async def login_submit(request: Request, session=Depends(get_session)):
    try:
        logger.info(">>> Received POST /login")

        form = await request.form()
        email = form.get("username")
        password = form.get("password")

        logger.info(f"Form data received: email={email}, password_present={'yes' if password else 'no'}")

        if not email or not password:
            logger.warning("Missing email or password")
            return RedirectResponse(url="/login?error=missing", status_code=303)

        user = get_user_by_email(email, session)
        if not user:
            logger.warning(f"No user found with email: {email}")
            return RedirectResponse(url="/login?error=invalid", status_code=303)

        if not verify_password(password, user.password):
            logger.warning(f"Invalid password for user: {email}")
            return RedirectResponse(url="/login?error=invalid", status_code=303)

        access_token = create_access_token(user.email)
        logger.info(f"Login successful for user: {email}")

        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(
            key=settings.COOKIE_NAME or "access_token",
            value=access_token,
            httponly=True,
            max_age=3600,
            secure=False,
            samesite="lax"
        )
        return response

    except Exception as e:
        logger.error(f"Unexpected error in /login: {e}", exc_info=True)
        # Можно вернуть ошибку или редирект
        return RedirectResponse(url="/login?error=server", status_code=303)

@web_router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@web_router.post("/web/register", response_class=HTMLResponse)
def web_register(
    request: Request,
    email: str = Form(),
    password: str = Form(),
    session: Session = Depends(get_session)
):
    try:
        if not email or not password or len(password) < 8:
            return templates.TemplateResponse("register.html", {
                "request": request,
                "error": "Email и пароль (минимум 8 символов) обязательны"
            })

        if get_user_by_email(email, session):
            return templates.TemplateResponse("register.html", {
                "request": request,
                "error": "Пользователь с таким email уже существует"
            })

        user = User(email=email, password=password)
        create_user(user, session)
        svc_recharge(user.id, 100, session)
        session.commit()
        logger.info(f"New user registered: {email}")
        return RedirectResponse(url="/login?registered=1", status_code=303)

    except ValueError as e:
        session.rollback()
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": str(e)
        })
    except Exception as e:
        session.rollback()
        logger.error(f"Registration failed: {e}")
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Ошибка при регистрации. Попробуйте позже."
        })

@web_router.post("/web/recharge", response_class=RedirectResponse)
async def web_recharge(
    request: Request,
    current_user: User = Depends(get_current_user_universal),
    session: Session = Depends(get_session)
):
    try:
        form = await request.form()
        amount = int(form.get("amount", 0))
        if amount > 0:
            svc_recharge(current_user.id, amount, session)
            session.commit()
            logger.info(f"Recharged {amount} credits for user {current_user.email}")
    except Exception as e:
        logger.error(f"Recharge failed: {e}")
        session.rollback()
    return RedirectResponse(url="/dashboard", status_code=303)


@web_router.post("/web/predict", response_class=RedirectResponse)
async def web_predict(
    request: Request,
    current_user: User = Depends(get_current_user_universal),
    session: Session = Depends(get_session)
):
    try:
        form = await request.form()
        text = form.get("text", "").strip()
        model_id = form.get("model_id", "MSA")
        if text:
            cost = MODEL_PRICING.get(model_id, DEFAULT_COST)
            wallet = session.exec(select(Wallet).where(Wallet.user_id == current_user.id)).first()
            if not wallet or wallet.balance < cost:
                logger.warning(f"Insufficient balance for user {current_user.email}")
                return RedirectResponse(url="/dashboard", status_code=303)

            task_id = str(uuid.uuid4())
            prediction = Prediction(
                task_id=task_id,
                user_id=current_user.id,
                model_id=model_id,
                input_text=text,
                status=TaskStatus.PENDING
            )
            session.add(prediction)
            session.commit()

            task_data = {
                "task_id": task_id,
                "user_id": current_user.id,
                "input_text": text,
                "model_id": model_id,
                "cost": cost
            }
            send_task(task_data)
            logger.info(f"Prediction task created, cost={cost}")
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        session.rollback()
    return RedirectResponse(url="/dashboard", status_code=303)