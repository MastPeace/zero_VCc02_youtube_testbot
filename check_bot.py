import asyncio

from aiogram import Bot

from config import load_settings


async def main() -> None:
    settings = load_settings()
    bot = Bot(settings.telegram_bot_token)
    me = await bot.get_me()
    print(f"Bot OK: @{me.username}")
    await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
