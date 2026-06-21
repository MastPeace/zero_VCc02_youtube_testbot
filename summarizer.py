"""Локальное summary через Ollama API."""

from __future__ import annotations

import requests

from config import Settings
from utils import split_text

SUMMARY_PROMPT = """Ты помощник, который делает краткое содержание видео на русском языке.

На основе текста субтитров составь summary строго в таком формате:

Краткое содержание
- (5–7 коротких буллетов с главными тезисами)

Ключевые идеи
- (3–5 ключевых идей)

Вывод
(1–2 предложения с итогом)

Пиши только на русском. Без вводных фраз и без повторения инструкций.

Текст субтитров:
{text}
"""

CHUNK_SUMMARY_PROMPT = """Сожми фрагмент субтитров YouTube-видео в краткий конспект на русском (5–8 предложений).
Сохрани факты, имена и ключевые мысли.

Фрагмент:
{text}
"""

FINAL_SUMMARY_PROMPT = """На основе промежуточных конспектов фрагментов видео составь итоговое summary на русском.

Формат ответа:

Краткое содержание
- (5–7 буллетов)

Ключевые идеи
- (3–5 идей)

Вывод
(1–2 предложения)

Промежуточные конспекты:
{text}
"""


class OllamaNotRunningError(Exception):
    pass


class SummarizationError(Exception):
    pass


def summarize(text: str, settings: Settings) -> str:
    chunks = split_text(text, settings.chunk_size)

    if len(chunks) == 1:
        prompt = SUMMARY_PROMPT.format(text=chunks[0])
        return _generate(prompt, settings)

    partial_summaries: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        prompt = CHUNK_SUMMARY_PROMPT.format(text=chunk)
        partial = _generate(prompt, settings)
        partial_summaries.append(f"Фрагмент {index}:\n{partial}")

    combined = "\n\n".join(partial_summaries)
    final_prompt = FINAL_SUMMARY_PROMPT.format(text=combined)
    return _generate(final_prompt, settings)


def _generate(prompt: str, settings: Settings) -> str:
    url = f"{settings.ollama_base_url}/api/generate"
    payload = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
    }

    try:
        response = requests.post(url, json=payload, timeout=300)
    except requests.ConnectionError as exc:
        raise OllamaNotRunningError(
            "Ollama не запущен или недоступен. "
            f"Проверьте, что сервис работает по адресу {settings.ollama_base_url}"
        ) from exc
    except requests.RequestException as exc:
        raise SummarizationError(f"Ошибка запроса к Ollama: {exc}") from exc

    if response.status_code == 404:
        raise SummarizationError(
            f"Модель '{settings.ollama_model}' не найдена. "
            f"Скачайте её: ollama pull {settings.ollama_model}"
        )

    if not response.ok:
        raise SummarizationError(
            f"Ollama вернула ошибку {response.status_code}: {response.text[:300]}"
        )

    data = response.json()
    result = str(data.get("response", "")).strip()
    if not result:
        raise SummarizationError("Ollama вернула пустой ответ")

    return result
