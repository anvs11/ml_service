"""
По заданию бот должен поддерживать базовые операции:
- авторизация пользователя;
- отправка данных для предсказания;
- просмотр баланса
"""
import aiohttp
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from .config import API_BASE_URL
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
import logging

logger = logging.getLogger(__name__)
class AuthStates(StatesGroup):
    not_authenticated = State()
    authenticated = State()

router = Router()

async def api_post(endpoint: str, json_data: dict, cookies: dict = None) -> tuple[dict, int, dict]:
    """
    Выполнение POST-запроса к FastAPI
    """
    async with aiohttp.ClientSession() as session:
        async with session.post(f"{API_BASE_URL}{endpoint}", json=json_data, cookies=cookies) as resp:
            try:
                cookies_resp = {key: morsel.value for key, morsel in resp.cookies.items()}
                return await resp.json(), resp.status, cookies_resp
            except Exception:
                return {"detail": "Server error"}, resp.status, {}

async def api_get(endpoint: str, cookies: dict = None) -> tuple[dict, int]:
    """
    Выполняет GET-запрос к FastAPI с передачей cookies
    """
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{API_BASE_URL}{endpoint}", cookies=cookies) as resp:
            try:
                return await resp.json(), resp.status
            except Exception:
                return {"detail": "Server error"}, resp.status

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    """
    Приветствие и авторизация
    """
    await message.answer(
        "Привет! Для работы с ML-сервисом необходимо войти или зарегистрироваться:\n\n"
        "/register <email> <password> — регистрация\n"
        "/login <email> <password> — вход\n"
    )

@router.message(Command("register"))
async def cmd_register(message: Message, state: FSMContext):
    try:
        _, email, password = message.text.split(" ", 2)
    except ValueError:
        await message.answer("Используй: /register email password")
        return

    data, status, _ = await api_post("/auth/register", {"email": email, "password": password})
    if status == 201:
        await state.update_data(user_id=data["id"])
        await state.set_state(AuthStates.authenticated)
        logger.info(f"User registered: id={data['id']}, email={email}")
        await message.answer("Регистрация прошла успешно!\nТеперь войдите через /login")
    else:
        logger.warning(f"Registration failed for {email}: {data.get('detail')}")
        await message.answer(f"Ошибка: {data.get('detail', 'Неизвестная ошибка')}")

@router.message(Command("login"))
async def cmd_login(message: Message, state: FSMContext):
    """Вход пользователя через REST API"""
    try:
        _, email, password = message.text.split(" ", 2)
    except ValueError:
        await message.answer("Используй: /login email password")
        return

    data, status, cookies = await api_post("/auth/login/json", {"email": email, "password": password})
    if status == 200:
        await state.update_data(user_id=data["user_id"], cookies=cookies)
        await state.set_state(AuthStates.authenticated)
        logger.info(f"User logged: id={data['user_id']}, email={email}")
        await message.answer(
            "Вход выполнен!\n"
            "/balance — проверить баланс\n"
            "/predict <текст> — отправить на анализ\n"
            "/recharge <N> — пополнить баланс\n"
            "/history — история предсказаний\n"
            "/transactions — история транзакций"
        )
    else:
        logger.warning(f"Login failed for {email}: {data.get('detail')}")
        await message.answer(f"Ошибка: {data.get('detail', 'Неизвестная ошибка')}")

@router.message(Command("balance"))
async def cmd_balance(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state != AuthStates.authenticated:
        await message.answer("Для работы с сервисом войди через /login")
        return

    user_data = await state.get_data()
    cookies = user_data.get("cookies")
    if not cookies:
        await message.answer("Ошибка: сессия устарела")
        return

    data, status = await api_get("/balance/check", cookies=cookies)
    if status == 200:
        await message.answer(f"Баланс: {data['balance']} кредитов")
    else:
        await message.answer(f"Ошибка: {data.get('detail', 'Не удалось получить баланс')}")

@router.message(Command("recharge"))
async def cmd_recharge(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state != AuthStates.authenticated:
        await message.answer("Для работы с сервисом войди через /login")
        return

    user_data = await state.get_data()
    cookies = user_data.get("cookies")
    if not cookies:
        await message.answer("Ошибка: пользователь не авторизован")
        return

    try:
        _, amount_str = message.text.split(" ", 1)
        amount = int(amount_str)
        if amount <= 0:
            raise ValueError()
    except (ValueError, IndexError):
        await message.answer("Используй: /recharge <число>")
        return

    data, status, _ = await api_post("/balance/recharge", {"amount": amount}, cookies=cookies)
    if status == 200:
        logger.info(f"Balance recharged: amount={amount}")
        await message.answer(f"Пополнение на {amount} кредитов\nНовый баланс: {data['balance']}")
    else:
        logger.error(f"Recharge failed: {data.get('detail')}")
        await message.answer(f"Ошибка: {data.get('detail', 'Не удалось пополнить баланс')}")


@router.message(Command("predict"))
async def cmd_predict(message: Message, state: FSMContext):
    """Предсказание через REST API"""
    current_state = await state.get_state()
    if current_state != AuthStates.authenticated:
        await message.answer("Для работы с сервисом войди через /login")
        return

    user_data = await state.get_data()
    cookies = user_data.get("cookies")
    if not cookies:
        await message.answer("Ошибка: пользователь не авторизован")
        return

    text = message.text.replace("/predict", "", 1).strip()
    if not text:
        await message.answer("Используй: /predict <текст>")
        return

    data, status, _ = await api_post("/predict", {
        "input_text": text,
        "model_id": "MSA"
    }, cookies=cookies)

    if status == 200:
        logger.info(f"Prediction requested: '{text[:20]}...'")
        await message.answer(
            f"Предсказание:\n"
            f"Статус: {data['status']}\n"
            f"Результат: {data.get('result', '—')}\n"
            f"Новый баланс: {data.get('new_balance', '—')}"
        )
    else:
        logger.error(f"Prediction failed: {data.get('detail')}")
        await message.answer(f"Ошибка: {data.get('detail', 'Не удалось выполнить предсказание')}")

@router.message(Command("history"))
async def cmd_history(message: Message, state: FSMContext):
    """Просмотр истории предсказаний пользователя через REST API"""
    current_state = await state.get_state()
    if current_state != AuthStates.authenticated:
        await message.answer("Для работы с сервисом войди через /login")
        return

    user_data = await state.get_data()
    cookies = user_data.get("cookies")
    if not cookies:
        await message.answer("Ошибка: пользователь не авторизован")
        return

    data, status = await api_get("/history/predictions", cookies=cookies)
    if status == 200 and data.get("predictions"):
        items = []
        for p in data["predictions"]:
            res = p.get("result", "—")
            items.append(f"{p['input_text'][:30]}...\n   Статус: {p['status']}, Результат: {res}")
        await message.answer("История предсказаний:\n\n" + "\n\n".join(items))
    elif status == 200:
        await message.answer("Нет предсказаний")
    else:
        await message.answer(f"Ошибка: {data.get('detail', 'Не удалось загрузить историю')}")

@router.message(Command("transactions"))
async def cmd_transactions(message: Message, state: FSMContext):
    """Просмотр истории транзакций пользователя через REST API"""
    current_state = await state.get_state()
    if current_state != AuthStates.authenticated:
        await message.answer("Для работы с сервисом войди через /login")
        return

    user_data = await state.get_data()
    cookies = user_data.get("cookies")
    if not cookies:
        await message.answer("Ошибка: пользователь не авторизован")
        return

    data, status = await api_get("/history/transactions", cookies=cookies)
    if status == 200 and data.get("transactions"):
        items = []
        for t in data["transactions"]:
            typ = "Пополнение" if t["tx_type"] == "recharge" else "Списание"
            items.append(f"{typ}: {abs(t['amount'])} кредитов\n   {t['description']}")
        await message.answer("История транзакций:\n\n" + "\n\n".join(items))
    elif status == 200:
        await message.answer("Нет транзакций")
    else:
        await message.answer(f"Ошибка: {data.get('detail', 'Не удалось загрузить историю')}")

def register_handlers(dp):
    dp.include_router(router)