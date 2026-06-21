"""Получение субтитров YouTube через MCP-сервер mcp-youtube (stdio)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Any

from config import Settings


class SubtitlesNotAvailableError(Exception):
    pass


class MCPYoutubeError(Exception):
    pass


class MCPYoutubeClient:
    """Минимальный MCP-клиент для stdio (JSON-RPC, одна строка = одно сообщение)."""

    MCP_TOOL_NAME = "download_youtube_url"

    def __init__(self, command: str, args: list[str]) -> None:
        self._command = command
        self._args = args
        self._process: subprocess.Popen[bytes] | None = None
        self._request_id = 0

    def __enter__(self) -> MCPYoutubeClient:
        self._process = _start_mcp_process(self._command, self._args)
        self._initialize()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        if self._process and self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
        self._process = None

    def fetch_subtitles(self, url: str) -> str:
        response = self._request(
            "tools/call",
            {
                "name": self.MCP_TOOL_NAME,
                "arguments": {"url": url},
            },
        )

        if "error" in response:
            raise MCPYoutubeError(response["error"].get("message", "Ошибка MCP"))

        result = response.get("result", {})
        if result.get("isError"):
            text = _extract_text(result)
            raise SubtitlesNotAvailableError(_short_error(text) or "Субтитры недоступны для этого видео")

        text = _extract_text(result)
        if not text or not text.strip():
            raise SubtitlesNotAvailableError("Субтитры пустые или недоступны для этого видео")

        return text.strip()

    def _initialize(self) -> None:
        response = self._request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "youtube-summary-bot", "version": "1.0.0"},
            },
        )
        if "error" in response:
            raise MCPYoutubeError(
                f"Не удалось инициализировать MCP: {response['error'].get('message', 'unknown')}"
            )

        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._request_id += 1
        message: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": method,
        }
        if params is not None:
            message["params"] = params

        self._send(message)
        return self._read_response(self._request_id)

    def _send(self, message: dict[str, Any]) -> None:
        if not self._process or not self._process.stdin:
            raise MCPYoutubeError("MCP-процесс не запущен")

        line = json.dumps(message, ensure_ascii=False) + "\n"
        self._process.stdin.write(line.encode("utf-8"))
        self._process.stdin.flush()

    def _read_response(self, request_id: int) -> dict[str, Any]:
        while True:
            message = self._read_message()
            if message.get("id") == request_id:
                return message

    def _read_message(self) -> dict[str, Any]:
        if not self._process or not self._process.stdout:
            raise MCPYoutubeError("MCP-процесс не запущен")

        while True:
            line = self._process.stdout.readline()
            if not line:
                stderr = ""
                if self._process.stderr:
                    stderr = self._process.stderr.read().decode("utf-8", errors="replace")
                raise MCPYoutubeError(
                    f"MCP-сервер завершился неожиданно. {stderr}".strip()
                )
            decoded = line.decode("utf-8", errors="replace").strip()
            if decoded:
                return json.loads(decoded)


def _start_mcp_process(command: str, args: list[str]) -> subprocess.Popen[bytes]:
    resolved = shutil.which(command) or command
    popen_kwargs = {
        "stdin": subprocess.PIPE,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "bufsize": 0,
    }

    if os.name == "nt" and resolved.lower().endswith((".cmd", ".bat")):
        cmdline = subprocess.list2cmdline([resolved, *args])
        return subprocess.Popen(cmdline, shell=True, **popen_kwargs)

    return subprocess.Popen([resolved, *args], **popen_kwargs)


def get_subtitles(url: str, settings: Settings) -> str:
    """
    Запускает MCP-сервер mcp-youtube из env (MCP_YOUTUBE_COMMAND / MCP_YOUTUBE_ARGS)
    и вызывает tool `download_youtube_url`.
    """
    try:
        with MCPYoutubeClient(settings.mcp_youtube_command, settings.mcp_youtube_args) as client:
            return client.fetch_subtitles(url)
    except SubtitlesNotAvailableError:
        raise
    except FileNotFoundError as exc:
        raise MCPYoutubeError(
            f"Команда MCP не найдена: {settings.mcp_youtube_command}. "
            "Проверьте MCP_YOUTUBE_COMMAND в .env"
        ) from exc
    except MCPYoutubeError:
        raise
    except Exception as exc:
        raise MCPYoutubeError(f"Ошибка при работе с MCP: {exc}") from exc


def _short_error(text: str) -> str:
    if "Error downloading video:" in text:
        text = text.split("Error downloading video:", 1)[1].strip()
    if len(text) > 800:
        lines = [line for line in text.splitlines() if line.strip()]
        for line in reversed(lines):
            if "ERROR:" in line or "Sign in to confirm" in line or "No subtitles" in line:
                return line.strip()
        return text[:800] + "..."
    return text


def _extract_text(result: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in result.get("content", []):
        if isinstance(item, dict) and item.get("type") == "text":
            parts.append(str(item.get("text", "")))
    return "\n".join(parts).strip()
