"""Полная проверка pipeline на конкретном YouTube URL."""

import asyncio
import sys

from config import load_settings
from summarizer import summarize
from utils import is_youtube_url
from youtube_service import get_subtitles

TEST_URL = "https://www.youtube.com/watch?v=3ZOm_Jsht2E&list=PLl6gbdzpV93QT3lioanA0l8942-BHE9A3"


async def main() -> None:
    settings = load_settings()
    print("URL valid:", is_youtube_url(TEST_URL))

    print("1/2 Получаю субтитры через MCP...")
    subtitles = await asyncio.to_thread(get_subtitles, TEST_URL, settings)
    print(f"    Субтитры: {len(subtitles)} символов")

    print("2/2 Делаю summary через Ollama...")
    summary = await asyncio.to_thread(summarize, subtitles, settings)
    print(f"    Summary: {len(summary)} символов")
    print("-" * 40)
    print(summary)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        sys.exit(1)
