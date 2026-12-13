# Reproducible browser integration suite

Status: **executed and passed in GitHub Actions** on commit `62ee8c6`. [Successful run](https://github.com/viniciuscribeiro/ai-agent-orchestrator/actions/runs/49058633802): 28 Python tests, production build, npm audit and both Chromium E2E scenarios passed (the workflow scenario on desktop and mobile). The automated browser tests ran on the CI runner, not locally.

The scenario verifies real demo authentication, workflow launch, a visible approval gate before completion, human approval, completed history and persistence after page reload. Both viewport runs assert no horizontal document overflow. Saved and visually inspected captures: [desktop](screenshots/desktop.png), [mobile](screenshots/mobile.png). Screenshots show the post-reload completed history; no run is selected in the trace panel at that point.

The first CI attempt exposed an exact-label selector issue: the nested textarea label included its content. Explicit accessible names now identify the objective and provider controls. Review also found idle WebSocket handlers did not consume disconnect events; they now observe disconnects and close after terminal status, with two regression tests. Workflow/job time bounds were added. The initial cancelled runs are not counted as successful evidence.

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

