"""Быстрая проверка MCP mcp-youtube без Telegram."""

from config import load_settings
from youtube_service import get_subtitles

TEST_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


def main() -> None:
    settings = load_settings()
    print("MCP command:", settings.mcp_youtube_command, settings.mcp_youtube_args)
    print("Получаю субтитры...")
    text = get_subtitles(TEST_URL, settings)
    print(f"OK: получено {len(text)} символов")
    print("Превью:", text[:300].replace("\n", " "))


if __name__ == "__main__":
    main()
