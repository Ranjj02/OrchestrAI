# OrchestrAI

AI business research: several Gemini agents (planner, research, competitor,
risk, report) work together to produce an executive report.

The website and the API are one project and run on one port.

## What you need

- Python 3.11 or newer
- Node.js 22 or newer
- MongoDB running on your computer, or a MongoDB Atlas connection string
- A Gemini API key from https://aistudio.google.com/apikey

## Run it

```bash
python run.py
```

The first run creates a `.env` file and stops. Add your `GEMINI_API_KEY` (and
`MONGODB_URI` if you use Atlas) to it, then run the same command again. It
installs everything, builds the website and starts the app:

- Website: http://localhost:8000
- API: http://localhost:8000/api
- API docs: http://localhost:8000/docs

Set the `PORT` environment variable to use another port. Press Ctrl+C to stop.

If you had the older version with `backend/` and `frontend/` folders, your
`backend/.env` is copied to `.env` automatically.

## Folders

| Path | What it is |
| --- | --- |
| `app/` | Python API (FastAPI) and the AI agents |
| `client/` | Website (React) |
| `public/` | Static files for the website |
| `run.py` | Installs, builds and starts everything |

## Working on the website

For hot reload, keep `python run.py` running and, in a second terminal, run
`npm run dev`, then open http://localhost:8080. API calls are forwarded to
port 8000.
