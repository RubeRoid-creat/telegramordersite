"""Основной файл для запуска телеграм-бота"""
import asyncio
import os
import ssl
import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.session.aiohttp import AiohttpSession
from dotenv import load_dotenv
from database import Database
from handlers import router

# Загружаем переменные окружения
load_dotenv()

# Получаем токен бота
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в .env файле")


def create_ssl_context():
    """Создание SSL-контекста с настройками для обхода проблемы слабых ключей"""
    # Создаем SSL-контекст с настройками по умолчанию
    ssl_context = ssl.create_default_context()
    
    # Пытаемся установить уровень безопасности через set_ciphers
    # SECLEVEL=1 разрешает более слабые ключи (минимум 80 бит вместо 112),
    # но все еще проверяет сертификат и обеспечивает безопасность
    try:
        ssl_context.set_ciphers('DEFAULT:@SECLEVEL=1')
        print("✅ SSL-контекст настроен с SECLEVEL=1")
    except (ssl.SSLError, AttributeError, ValueError) as e:
        # Если set_ciphers не работает (например, на Windows с некоторыми версиями OpenSSL),
        # выводим предупреждение и используем контекст по умолчанию
        print(f"⚠️ Не удалось установить SECLEVEL=1: {e}")
        print("   Используется SSL-контекст по умолчанию")
        # Пытаемся установить минимальные требования к ключам как альтернативу
        try:
            ssl_context.minimum_version = ssl.TLSVersion.MINIMUM_SUPPORTED
        except AttributeError:
            pass
    
    return ssl_context


async def main():
    """Основная функция запуска бота"""
    # Инициализируем базу данных
    db = Database()
    await db.init_db()
    print("✅ База данных инициализирована")
    
    # Создаем SSL-контекст для обхода проблемы с сертификатами
    ssl_context = create_ssl_context()
    
    # Создаем aiohttp connector с кастомным SSL-контекстом
    connector = aiohttp.TCPConnector(ssl=ssl_context)
    
    # Создаем сессию для aiogram с кастомным connector
    # AiohttpSession принимает **kwargs, которые передаются в aiohttp.ClientSession
    aiohttp_session = AiohttpSession(connector=connector)
    
    # Создаем бота с кастомной сессией
    bot = Bot(token=BOT_TOKEN, session=aiohttp_session)
    dp = Dispatcher(storage=MemoryStorage())
    
    # Регистрируем роутер с обработчиками
    dp.include_router(router)
    
    print("🤖 Бот запущен...")
    
    try:
        # Запускаем бота
        await dp.start_polling(bot)
    finally:
        # Закрываем connector при завершении
        await connector.close()
        # Закрываем сессию бота
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")

