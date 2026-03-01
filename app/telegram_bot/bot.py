"""
Не взаимодействует напрямую с базой данных -
все операции будут вызывать FastAPI-сервис
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from .config import BOT_TOKEN
from .handlers import register_handlers

async def main():
    """
    Точка входа для Telegram-бота:

    - настраивается логирование;
    - создается объект бота;
    - объявляется хранилище состояний пользователей в памяти;
    - объявляется диспетчер (центральный маршрутизатор сообщений);
    - регистрация обработчиков команд и запуск опроса Telegram на новые сообщения
    """
    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    register_handlers(dp)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())


