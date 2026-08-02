# Repository Guidelines

## Project Structure & Module Organization

The application combines a FastAPI backend, Vue 3 frontend, and Windows packaging. Backend code lives in `backend/app/`; keep routes and orchestration in `main.py`, persistence in `db.py`, request models in `schemas.py`, and domain services in focused `*_service.py` modules. Python tests are in `backend/tests/`. In `frontend/src/`, route-level screens belong in `views/`, reusable UI in `components/`, Pinia state in `stores/`, and shared helpers in `utils/`. Place component tests in adjacent `__tests__/` directories. Packaging files are `desktop.py`, `desktop.spec`, and `installer/`; icons and font licenses live under `assets/` and `licenses/`.

## Build, Test, and Development Commands

- `./start-dev.ps1` creates missing dependencies and starts the API on port 8848 and Vite on port 5173.
- `cd frontend; npm.cmd run dev` runs only the frontend development server.
- `cd frontend; npm.cmd run build` creates the production bundle in `frontend/dist/`.
- `./backend/.venv/Scripts/python.exe -m pytest` runs all backend tests configured by `pytest.ini`.
- `cd frontend; npm.cmd test` runs Vitest once in jsdom.
- `./build-desktop.ps1` builds the frontend, packages the desktop app with PyInstaller, and creates an installer when Inno Setup 6 is available.

Use Python 3.10+ and Node.js 20+. Install backend dependencies from `backend/requirements.txt`; desktop builds also require `requirements-build.txt`.

## Coding Style & Naming Conventions

Use four spaces in Python and two in JavaScript/Vue. Python uses `snake_case` functions and `UPPER_CASE` constants; Vue components and views use `PascalCase.vue`; JavaScript helpers use `camelCase`. Keep responsibilities aligned with the layout above. Frontend files omit semicolons and use single quotes. No formatter or linter is configured, so match nearby code and avoid drive-by formatting.

## Testing Guidelines

Write pytest functions as `test_<behavior>` in `backend/tests/test_*.py`. Name frontend tests `*.test.js` and use descriptive `describe`/`it` blocks. Cover success, validation, and persistence paths for API changes; test emitted events and rendered state for components. Before submitting, run both suites and `npm.cmd run build`. There is no enforced coverage percentage.

## Commit & Pull Request Guidelines

Recent commits use concise Conventional Commit prefixes such as `fix:` and `docs:`. Continue with an imperative subject, for example `feat: add application deadline filters`. Pull requests should explain the user-visible change, list verification commands, and link relevant issues. Include screenshots for UI changes and call out database, configuration, packaging, or data-migration impacts. Never commit generated directories, virtual environments, local `backend/data/`, installers, or secrets; these are excluded by `.gitignore`.
