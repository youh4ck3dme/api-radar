# Agent instructions — API Radar

## Lokálne prostredie

- **OS:** macOS (najnovší firmware)
- **Shell:** bash / zsh — všetky príkazy, skripty a riešenia písať pre Unix/macOS konzolu
- **Nepoužívať** Windows cesty (`C:\Users\...`), `cmd.exe`, PowerShell ani `python.exe` ako default

## Príkazy a nástroje

- Python: `python3` (nie `python`, ak nie je explicitne nastavený alias)
- Package manager: `brew` kde dáva zmysel
- Git, Docker, npm — štandardné Unix príkazy v termináli
- Cesty: Unix formát (`/Users/...`, `~/Projects/...`)

## Projekt

- Repozitár: https://github.com/youh4ck3dme/api-radar
- Backend: FastAPI (`backend/`)
- Frontend: Vue + Vite (`dashboard/`)
- Docker: `docker compose -f docker/docker-compose.yml up --build`
- Dashboard dev: http://localhost:6666
- Backend API: http://localhost:8000

## Čo agent nemá robiť

- Neodhadovať Windows cesty z historických logov v repozitári
- Nepredpokladať, že používateľ má Linux alebo Windows — vždy macOS + zsh/bash
