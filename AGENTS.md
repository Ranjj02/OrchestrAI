# OrchestrAI

One project, one port: FastAPI serves the API under `/api` and the built React
app everywhere else.

- `app/`: FastAPI backend. Add endpoints in `app/api/endpoints/` and register
  them in `app/api/router.py`; the `/api` prefix is added in `app/main.py`.
- `app/frontend.py`: serves `dist/spa`, with `index.html` for page routes.
- `client/`: React 18, React Router 6, TypeScript, TailwindCSS 3. Pages are in
  `client/pages/`, routes in `client/App.tsx`, API calls in `client/lib/api.ts`,
  UI components in `client/components/ui/`. Import alias: `@/*`.

## Commands

```bash
python run.py    # install, build and serve on http://localhost:8000
pnpm dev         # Vite with hot reload on :8080, forwards /api to :8000
pnpm build       # build the website into dist/spa
pnpm typecheck
pnpm test
```
