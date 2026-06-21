import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _parse_args(raw: str) -> list[str]:
    raw = raw.strip()
    if not raw:
        return []
    return raw.split()


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    ollama_base_url: str
    ollama_model: str
    mcp_youtube_command: str
    mcp_youtube_args: list[str]
    chunk_size: int = 6000


def load_settings() -> Settings:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN не задан в .env")

    command = os.getenv("MCP_YOUTUBE_COMMAND", "").strip()
    if not command:
        raise ValueError("MCP_YOUTUBE_COMMAND не задан в .env")

    return Settings(
        telegram_bot_token=token,
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:1b").strip(),
        mcp_youtube_command=command,
        mcp_youtube_args=_parse_args(os.getenv("MCP_YOUTUBE_ARGS", "")),
    )
