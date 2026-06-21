# YouTube Summary Bot (MVP)

Telegram-бот, который принимает ссылку на YouTube, получает субтитры через MCP-сервер [`@anaisbetts/mcp-youtube`](https://github.com/anaisbetts/mcp-youtube), делает summary локально через Ollama и отправляет результат обратно в Telegram.

Проект рассчитан на домашнее задание: простой код, без Docker, без БД, без LangChain.

## Как это работает

```
Telegram → bot.py → handlers.py
                         ↓
              youtube_service.py  →  MCP mcp-youtube (stdio)  →  yt-dlp  →  субтитры
                         ↓
              summarizer.py       →  Ollama (localhost)        →  summary на русском
                         ↓
                    Telegram
```

### Где используется MCP

MCP вызывается **только** в файле `youtube_service.py`:

- запуск процесса из переменных `MCP_YOUTUBE_COMMAND` и `MCP_YOUTUBE_ARGS`
- handshake по протоколу MCP (stdio)
- вызов tool `download_youtube_url` с параметром `url`

Команда запуска MCP **не захардкожена** в коде — только в `.env`.

## Структура проекта

```
.
├── bot.py              # точка входа, запуск polling
├── handlers.py         # /start и обработка YouTube URL
├── config.py           # загрузка .env
├── youtube_service.py  # MCP-клиент → mcp-youtube
├── summarizer.py       # summary через Ollama API
├── utils.py            # валидация URL, разбиение текста
├── requirements.txt
├── .env.example
└── README.md
```

## Требования

- Python 3.11+
- Node.js + npx (для MCP `mcp-youtube`)
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) в PATH
- [Ollama](https://ollama.com/) локально
- Telegram Bot Token от [@BotFather](https://t.me/BotFather)

## Установка

### 1. Клонирование и виртуальное окружение

```bash
cd "youtube summary"
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Установка Ollama

Скачайте Ollama с [ollama.com](https://ollama.com/) и установите.

Проверка:

```bash
ollama --version
ollama serve
```

### 3. Скачивание модели

```bash
ollama pull llama3.2:1b
```

Модель задаётся в `.env` через `OLLAMA_MODEL`. Для более качественного summary можно использовать `llama3.2:3b`, но она тяжелее.

### 4. Установка yt-dlp

**Windows (winget):**

```bash
winget install yt-dlp
```

**Windows (pip):**

```bash
pip install yt-dlp
```

**Linux/macOS:**

```bash
pip install yt-dlp
# или через пакетный менеджер системы
```

Проверка:

```bash
yt-dlp --version
```

### 5. Настройка MCP `mcp-youtube`

Используется npm-пакет [`@anaisbetts/mcp-youtube`](https://www.npmjs.com/package/@anaisbetts/mcp-youtube).

Он работает через **stdio** (стандартный ввод/вывод) и внутри вызывает `yt-dlp`.

Типичная конфигурация в `.env`:

```env
MCP_YOUTUBE_COMMAND=npx
MCP_YOUTUBE_ARGS=-y @anaisbetts/mcp-youtube
```

> **Важно:** точный способ запуска зависит от вашей ОС и установки Node.js.
>
> - Если `npx` не в PATH на Windows, укажите полный путь, например:
>   `MCP_YOUTUBE_COMMAND=C:\Program Files\nodejs\npx.cmd`
> - На Linux/macOS обычно достаточно `npx` из PATH.
> - Аргументы передаются через пробел в одной строке `MCP_YOUTUBE_ARGS`.

> **Windows:** для `npx` бот запускает MCP через `shell=True`, потому что `npx.cmd` — batch-файл.
> Если не работает, установите глобально:
> `npm install -g @anaisbetts/mcp-youtube`
> и укажите `MCP_YOUTUBE_COMMAND=node` + путь к `dist/index.js`.

Проверка MCP без Telegram:

```bash
python test_mcp.py
```

### 6. Настройка `.env`

Скопируйте пример:

```bash
copy .env.example .env
```

Заполните:

```env
TELEGRAM_BOT_TOKEN=ваш_токен_от_BotFather

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:1b

MCP_YOUTUBE_COMMAND=npx
MCP_YOUTUBE_ARGS=-y @anaisbetts/mcp-youtube
```

## Запуск

```bash
python bot.py
```

## Пример использования

1. Откройте бота в Telegram.
2. Отправьте `/start`.
3. Пришлите ссылку, например:
   `https://www.youtube.com/watch?v=dQw4w9WgXcQ`
4. Бот ответит:
   - `Получаю субтитры...`
   - `Делаю summary...`
5. Получите summary в формате:

```
Краткое содержание
- ...
- ...

Ключевые идеи
- ...

Вывод
...
```

## Длинные видео

Если субтитры длинные, `summarizer.py` делает summary в **2 этапа**:

1. Разбивает текст на чанки (~6000 символов) и делает промежуточные конспекты.
2. Собирает итоговое summary из конспектов.

## Типичные ошибки

| Ошибка | Причина | Решение |
|--------|---------|---------|
| `Это не похоже на ссылку YouTube` | Неверный URL | Отправьте ссылку `youtube.com` или `youtu.be` |
| `Субтитры недоступны` | У видео нет субтитров | Попробуйте другое видео с включёнными субтитрами |
| `Ollama не запущен` | Сервис Ollama не работает | Запустите `ollama serve` |
| `Модель ... не найдена` | Модель не скачана | `ollama pull llama3.2:1b` |
| `Команда MCP не найдена` | Неверный `MCP_YOUTUBE_COMMAND` | Проверьте путь к `npx` / `node` |
| `Не удалось получить субтитры через MCP` | Нет `yt-dlp` или Node.js | Установите зависимости, проверьте `.env` |
| MCP зависает / нет ответа | Неверный формат протокола или `npx` на Windows | Используйте `python test_mcp.py`, проверьте PATH |
| `[WinError 193]` на Windows | `npx` запущен без shell | Обновите `youtube_service.py` или используйте `node` + путь к скрипту |
| Бот молчит | Неверный `TELEGRAM_BOT_TOKEN` | Проверьте токен в `.env` |

## Зависимости Python

| Пакет | Назначение |
|-------|------------|
| `aiogram` | Telegram Bot API |
| `requests` | HTTP-запросы к Ollama |
| `python-dotenv` | Загрузка `.env` |

## Примечание про github-mcp-server

В задании упоминался [github-mcp-server](https://github.com/github/github-mcp-server) — он **не используется** в этом проекте. Для YouTube-субтитров нужен именно `mcp-youtube` (`@anaisbetts/mcp-youtube`).
