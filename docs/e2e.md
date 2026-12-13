# Reproducible browser integration suite

Status: **implemented, not executed locally**. These scenarios are scheduled in GitHub Actions after publication; no passing E2E result is claimed until the workflow actually runs. Existing API/unit tests and manual browser checks are separate evidence.

The suite uses a real Chromium browser, compiled frontend and an actual Uvicorn backend. It does not mock backend responses or use paid services. Each repository has its own port and `data/e2e.sqlite3` database. The server is always started by Playwright (`reuseExistingServer: false`) so tests cannot silently reuse a user's running application. Stop another server on the repository's configured port before running.

```bash
python -m pip install -r requirements.lock
cd frontend
npm ci
npm run build
npx playwright install --with-deps chromium
npm run test:e2e
```

For repositories using `requirements.lock.txt`, use that filename instead. Python must be available on PATH with backend dependencies; alternatively export `E2E_PYTHON` as the absolute path to the virtual environment's interpreter. Windows example: `$env:E2E_PYTHON = (Resolve-Path ..\.venv\Scripts\python.exe).Path` from frontend.

The config enables demonstration mode, clears optional external-model settings and uses loopback only. Data is synthetic. Tests use accessible button/field names and assertions over actual API-backed UI results. CI installs Chromium system dependencies and preserves full-page screenshots from every test (including successful runs), plus failure video/traces and HTML reports, for seven days. Desktop 1280×900 and mobile 390×844 run all scenarios serially; each also asserts no horizontal document overflow. Artifacts may contain the suite's synthetic data only. Reports and test databases are ignored by Git.

`npm run test:e2e -- --list` only discovers tests; it does not execute a browser and must not be described as a passing end-to-end run.

