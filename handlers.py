import asyncio
import logging

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from config import Settings
from summarizer import OllamaNotRunningError, SummarizationError, summarize
from utils import (
    format_subtitle_error,
    is_youtube_url,
    normalize_youtube_url,
    split_telegram_messages,
    truncate_telegram,
)
from youtube_service import MCPYoutubeError, SubtitlesNotAvailableError, get_subtitles

logger = logging.getLogger(__name__)
router = Router()

START_TEXT = (
    "Привет! Отправьте ссылку на YouTube-видео, и я сделаю краткое содержание.\n\n"
    "Пример:\n"
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ\n\n"
    "Длинные видео (1+ час) могут обрабатываться несколько минут."
)


async def _send_long_message(message: Message, text: str) -> None:
    for part in split_telegram_messages(text):
        await message.answer(part)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(START_TEXT)


@router.message(F.text)
async def handle_youtube_url(message: Message, settings: Settings) -> None:
    raw_url = (message.text or "").strip()

    if not is_youtube_url(raw_url):
        await message.answer(
            "Это не похоже на ссылку YouTube.\n\n"
            "Отправьте URL вида:\n"
            "https://www.youtube.com/watch?v=VIDEO_ID\n"
            "или https://youtu.be/VIDEO_ID"
        )
        return

    url = normalize_youtube_url(raw_url)
    if url != raw_url.strip():
        logger.info("Normalized URL: %s -> %s", raw_url, url)

    status = await message.answer("Получаю субтитры...")

    try:
        subtitles = await asyncio.to_thread(get_subtitles, url, settings)
    except SubtitlesNotAvailableError as exc:
        await status.edit_text(f"Субтитры недоступны: {format_subtitle_error(str(exc))}")
        return
    except MCPYoutubeError as exc:
        logger.exception("MCP error")
        await status.edit_text(
            truncate_telegram(
                f"Не удалось получить субтитры через MCP:\n{format_subtitle_error(str(exc))}\n\n"
                "Проверьте MCP_YOUTUBE_COMMAND / MCP_YOUTUBE_ARGS и наличие yt-dlp."
            )
        )
        return
    except Exception as exc:
        logger.exception("Unexpected subtitle error")
        await status.edit_text(f"Ошибка при получении субтитров: {format_subtitle_error(str(exc))}")
        return

    await status.edit_text(
        f"Делаю summary... (субтитры: {len(subtitles):,} символов, это может занять несколько минут)"
    )

    try:
        summary = await asyncio.to_thread(summarize, subtitles, settings)
    except OllamaNotRunningError as exc:
        await status.edit_text(str(exc))
        return
    except SummarizationError as exc:
        logger.exception("Summarization error")
        await status.edit_text(truncate_telegram(f"Не удалось сделать summary: {exc}"))
        return
    except Exception as exc:
        logger.exception("Unexpected summarization error")
        await status.edit_text(truncate_telegram(f"Ошибка summary: {exc}"))
        return

    await status.delete()
    await _send_long_message(message, summary)
