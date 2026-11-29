# Home Assistant MCP Server

Bezstanowy serwer MCP dla Home Assistant, rozwijany w Pythonie 3.12+.

## Konfiguracja środowiska

1. Skopiuj `.env.example` do `.env` i ustaw adres Home Assistant oraz token.
2. Zainstaluj zależności: `uv sync`.

## Uruchomienie serwera MCP

Po skonfigurowaniu `.env` i zainstalowaniu zależności przez `uv sync` uruchom serwer z katalogu głównego projektu:

```bash
uv run ha-mcp
```

Serwer korzysta z transportu `stdio`. Komunikuje się z klientem MCP przez standardowe wejście i wyjście procesu.
Uruchomiony serwer oczekuje komunikatów klienta MCP.

## Testowanie przez MCP Inspector

Wymagane są Node.js z npm/npx oraz `uv` dostępne w `PATH`.

Z katalogu głównego projektu uruchom:

```bash
npx -y @modelcontextprotocol/inspector@latest uv run ha-mcp
```

Inspector sam uruchomi proces serwera. Otwórz adres wypisany w terminalu w przeglądarce i połącz się z serwerem.

W zakładce `Tools` wybierz odpowiednie narzędzie oraz je wywołaj.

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
