"""Основной файл для запуска телеграм-бота"""
import asyncio
import os
import ssl
import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.session.aiohttp import AiohttpSession, USER_AGENT, SERVER_SOFTWARE
from aiogram import __version__
from dotenv import load_dotenv
from database import Database
from handlers import router

# Загружаем переменные окружения
load_dotenv()

# Получаем токен бота
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в .env файле")


def safe_print(*args, **kwargs):
    """Безопасный вывод с обработкой ошибок кодировки для Windows"""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        # Преобразуем все аргументы в строки и удаляем проблемные символы
        safe_args = []
        for arg in args:
            if isinstance(arg, str):
                # Кодируем в ASCII, заменяя проблемные символы на '?'
                try:
                    # Пытаемся кодировать в cp1251 с заменой
                    arg = arg.encode('cp1251', errors='replace').decode('cp1251')
                except (UnicodeEncodeError, UnicodeDecodeError):
                    # Если и это не работает, используем только ASCII
                    arg = arg.encode('ascii', errors='replace').decode('ascii')
            safe_args.append(str(arg))
        print(*safe_args, **kwargs)


def create_ssl_context():
    """Создание SSL-контекста с настройками для обхода проблемы слабых ключей"""
    # Создаем SSL-контекст с настройками по умолчанию
    ssl_context = ssl.create_default_context()
    
    # Пытаемся установить уровень безопасности через set_ciphers
    # SECLEVEL=1 разрешает более слабые ключи (минимум 80 бит вместо 112),
    # но все еще проверяет сертификат и обеспечивает безопасность
    try:
        ssl_context.set_ciphers('DEFAULT:@SECLEVEL=1')
        safe_print("✅ SSL-контекст настроен с SECLEVEL=1")
    except (ssl.SSLError, AttributeError, ValueError) as e:
        # Если set_ciphers не работает (например, на Windows с некоторыми версиями OpenSSL),
        # выводим предупреждение и используем контекст по умолчанию
        safe_print(f"⚠️ Не удалось установить SECLEVEL=1: {e}")
        print("   Используется SSL-контекст по умолчанию")
        # Пытаемся установить минимальные требования к ключам как альтернативу
        try:
            ssl_context.minimum_version = ssl.TLSVersion.MINIMUM_SUPPORTED
        except AttributeError:
            pass
    
    return ssl_context


class CustomAiohttpSession(AiohttpSession):
    """Кастомная сессия AiohttpSession с поддержкой кастомного SSL-контекста"""
    
    def __init__(self, ssl_context=None, **kwargs):
        self._custom_ssl_context = ssl_context
        super().__init__(**kwargs)
    
    async def create_session(self) -> aiohttp.ClientSession:
        """Создание сессии с кастомным SSL-контекстом"""
        # Проверяем, нужно ли пересоздать сессию (как в оригинальном методе)
        if hasattr(self, '_should_reset_connector') and self._should_reset_connector:
            await self.close()
        
        # Если сессии нет или она закрыта, создаем новую с кастомным SSL
        if self._session is None or self._session.closed:
            if self._custom_ssl_context:
                # Создаем connector с кастомным SSL-контекстом
                connector = aiohttp.TCPConnector(ssl=self._custom_ssl_context)
                # Создаем сессию с кастомным connector
                self._session = aiohttp.ClientSession(
                    connector=connector,
                    headers={
                        USER_AGENT: f"{SERVER_SOFTWARE} aiogram/{__version__}",
                    },
                )
                if hasattr(self, '_should_reset_connector'):
                    self._should_reset_connector = False
            else:
                # Если SSL-контекст не указан, используем стандартный метод
                return await super().create_session()
        
        return self._session


async def main():
    """Основная функция запуска бота"""
    # Инициализируем базу данных
    db = Database()
    await db.init_db()
    safe_print("✅ База данных инициализирована")
    
    # Создаем SSL-контекст для обхода проблемы с сертификатами
    ssl_context = create_ssl_context()
    
    # Создаем кастомную сессию для aiogram с SSL-контекстом
    aiohttp_session = CustomAiohttpSession(ssl_context=ssl_context)
    
    # Создаем бота с кастомной сессией
    bot = Bot(token=BOT_TOKEN, session=aiohttp_session)
    dp = Dispatcher(storage=MemoryStorage())
    
    # Регистрируем роутер с обработчиками
    dp.include_router(router)
    
    safe_print("🤖 Бот запущен...")
    
    try:
        # Запускаем бота
        await dp.start_polling(bot)
    finally:
        # Закрываем сессию бота
        if bot.session:
            await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        safe_print("\n👋 Бот остановлен")

