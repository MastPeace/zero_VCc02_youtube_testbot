import re

YOUTUBE_PATTERNS = (
    re.compile(r"(?:https?://)?(?:www\.)?youtube\.com/watch\?[^\s]*v=[\w-]+", re.I),
    re.compile(r"(?:https?://)?(?:www\.)?youtube\.com/shorts/[\w-]+", re.I),
    re.compile(r"(?:https?://)?(?:www\.)?youtu\.be/[\w-]+", re.I),
    re.compile(r"(?:https?://)?(?:www\.)?youtube\.com/embed/[\w-]+", re.I),
)
VIDEO_ID_PATTERN = re.compile(
    r"(?:[?&]v=|youtu\.be/|/shorts/|/embed/)([\w-]{11})",
    re.I,
)
TELEGRAM_MAX_LENGTH = 4096


def is_youtube_url(text: str) -> bool:
    text = text.strip()
    return any(pattern.search(text) for pattern in YOUTUBE_PATTERNS)


def normalize_youtube_url(url: str) -> str:
    """Оставляет только одно видео — без list= и других параметров плейлиста."""
    url = url.strip()
    match = VIDEO_ID_PATTERN.search(url)
    if match:
        return f"https://www.youtube.com/watch?v={match.group(1)}"
    return url


def truncate_telegram(text: str, max_length: int = 4000) -> str:
    text = text.strip()
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def split_telegram_messages(text: str, max_length: int = 4000) -> list[str]:
    text = text.strip()
    if len(text) <= max_length:
        return [text]

    parts: list[str] = []
    while text:
        if len(text) <= max_length:
            parts.append(text)
            break
        split_at = text.rfind("\n", 0, max_length)
        if split_at <= 0:
            split_at = max_length
        parts.append(text[:split_at].strip())
        text = text[split_at:].strip()
    return parts


def format_subtitle_error(raw: str) -> str:
    if "Sign in to confirm" in raw or "not a bot" in raw:
        return (
            "YouTube временно блокирует загрузку субтитров. "
            "Попробуйте через несколько минут или отправьте ссылку без параметра list=."
        )
    if "Downloading playlist" in raw or "youtube:tab" in raw:
        return (
            "Не удалось получить субтитры: ссылка содержит плейлист. "
            "Бот теперь берёт только одно видео — отправьте ссылку ещё раз."
        )
    if "No subtitles" in raw or "no subtitles" in raw.lower():
        return "У этого видео нет субтитров."
    return truncate_telegram(raw, 500)


def split_text(text: str, chunk_size: int) -> list[str]:
    text = text.strip()
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            split_at = text.rfind("\n", start, end)
            if split_at > start:
                end = split_at
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end

    return chunks
