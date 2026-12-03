# Changelog

## [1.0.2] - 2026-12-03

### Added
- Live progress indicator during AI calls: shows a stage-specific status message
  and an elapsed-seconds counter that updates every second. Messages are tailored
  per endpoint (`/api/questions`, `/api/followup`, `/api/assessment`) and progress
  through meaningful stages (e.g. "Retrieving passages…", "First AI call…",
  "Running independent review…", "Taking a while — model may be warming up").
  The notice sticks to the top of the viewport while scrolling so it stays visible.

## [1.0.1] - 2026-12-03

### Fixed
- `corpus.py`: `read_text()` now passes `encoding='utf-8'`, preventing a silent
  `UnicodeDecodeError` on Windows where the default locale is cp1252. The corpus
  cache was being written as UTF-8 (fixed in v1.0.0) but read back with the system
  locale, causing the corpus to appear empty on every startup.

## [1.0.0] - 2026-12-03

### Added
- `providers.py`: multi-provider AI transport supporting OpenAI (Responses API), generic OpenAI-compatible Chat Completions, and native Ollama
- `start.sh`: macOS / Linux launcher with Python detection, OS-specific install instructions, and automatic requirements install
- Automatic `.env` loading in `server.py` — no manual environment variable setup required for local use
- Automatic corpus download on first startup when fewer than 5 sources are indexed — server and browser open immediately while indexing runs in the background
- Python availability check in both launchers with actionable install instructions if missing

### Changed
- `START-WINDOWS.bat`: now detects Python, installs requirements via pip before starting the server, and cross-references `bash start.sh` for non-Windows users
- `providers.py`: loopback addresses (`127.0.0.1`, `localhost`, `::1`) are exempt from the HTTPS requirement when an API key is configured, enabling authenticated local servers over HTTP

### Fixed
- `corpus.py`: `write_text()` now passes `encoding='utf-8'`, preventing a `UnicodeEncodeError` on Windows systems where the default locale encoding is cp1252
