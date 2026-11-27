# Home Assistant MCP Server

Bezstanowy serwer MCP dla Home Assistant, rozwijany w Pythonie 3.12+.

## Konfiguracja środowiska

1. Skopiuj `.env.example` do `.env` i ustaw adres Home Assistant oraz token.
2. Zainstaluj zależności: `uv sync`.

## Zasady pracy

Najpierw zastosuj automatyczne poprawki Ruffa i formatowanie:

```bash
uv run ruff check --fix .
uv run ruff format .
```

Następnie uruchom kontrole, żeby upewnić się, że wszystko przechodzi:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run pytest
```