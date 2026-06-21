"""Быстрая проверка Ollama summary."""

from config import load_settings
from summarizer import summarize

SAMPLE = """
We're no strangers to love. You know the rules and so do I.
A full commitment's what I'm thinking of. You wouldn't get this from any other guy.
"""

def main() -> None:
    settings = load_settings()
    print("Ollama:", settings.ollama_base_url, settings.ollama_model)
    summary = summarize(SAMPLE, settings)
    print("Summary length:", len(summary))
    print(summary)


if __name__ == "__main__":
    main()
