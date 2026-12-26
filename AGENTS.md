# OrchestrAI

One project, one port: FastAPI serves the API under `/api` and the built React
app everywhere else.

- `app/`: FastAPI backend. Add endpoints in `app/api/endpoints/` and register
  them in `app/api/router.py`; the `/api` prefix is added in `app/main.py`.
  Every endpoint that touches user data depends on `current_user` and filters by
  `user_id`.
- `app/orchestrator/`: the research workflow. Save progress after every step, so
  that a job can resume. Every loop needs a limit in `app/config/settings.py`.
- `app/agents/`: one class per agent. Wrap user and web text with `data()`.
- `app/services/llm.py`: the only place that calls Gemini.
- `app/services/source_quality.py`: which sites are trusted, and how much.
- `app/services/files.py`: text from uploaded files. Only the text is stored.
- `app/frontend.py`: serves `dist/spa`, with `index.html` for page routes.
- `client/`: React 18, React Router 6, TypeScript, TailwindCSS 3. Pages are in
  `client/pages/`, routes in `client/App.tsx`, API calls in `client/lib/api.ts`,
  scenario arithmetic in `client/lib/scenario.ts` (keep it equal to
  `scenario_metrics` in `app/agents/specialists.py`),
  UI components in `client/components/ui/`. Import alias: `@/*`.
  Colours are named in `tailwind.config.ts` (forest, honey, mist...); do not write
  hex values in pages.

## Commands

```bash
python run.py    # install, build and serve on http://localhost:8000
pnpm dev         # Vite with hot reload on :8080, forwards /api to :8000
pnpm build       # build the website into dist/spa
pnpm typecheck
pnpm test
python -m pytest  # needs MongoDB; Gemini is faked in tests/fake_llm.py
ruff check app tests scripts run.py
```
