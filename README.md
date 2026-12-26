# OrchestrAI

Ask a business question. A team of AI agents plans the research, searches the
web, checks its facts, looks for gaps in its own work, and writes a report with
sources.

- **My business**: fill in your industry, city, size, budget and goals once.
  Questions about "we" or "our" then get advice that fits you.
- **My files**: add PDF, Excel, CSV or text files. Agents read them next to the
  web and cite them. Their text goes to Gemini, and on its free plan Google may
  use it to improve its products, so do not add private files.
- **Compare options**: "Indore, Jaipur or Kochi?" gives a table and a winner.
- **Try your own numbers**: change rent, price or sales in the Money tab and see
  profit and payback at once.
- **Check again**: research an old question again and see what changed.

## What you need

- Python 3.11 or newer
- Node.js 22 or newer
- MongoDB running on your computer, or a MongoDB Atlas connection string
- A Gemini API key from https://aistudio.google.com/apikey
- For reports with real sources: a free Tavily key from https://tavily.com

## Run it

```bash
python run.py
```

The first run creates a `.env` file and stops. Add your `GEMINI_API_KEY` and
`TAVILY_API_KEY` (and `MONGODB_URI` if you use Atlas), then check that everything is reachable:

```bash
python run.py check
```

Start the app and open http://localhost:8000:

```bash
python run.py
```

Create an account on the first page. The **first** account receives all reports
made before accounts existed, so create your own account before sharing the
site. Later, set `ALLOW_REGISTRATION=false` in `.env` to stop new sign-ups.

With Docker instead (it includes MongoDB), after creating `.env`:

```bash
docker compose up --build
```

## How a question is researched

```
question
   |
Assessor ---- too vague? ----> asks you, once
   |
Planner <---- Critic: missing, duplicate or irrelevant tasks?
   |
   +--------> you approve the plan (optional)
   |
Research, Competitor, Risk and Financial agents, in parallel
   each one: search -> write findings -> enough evidence? -> search again
   |
Fact Checker: does each cited source really say that? removes claims that fail
   |
Critic: gaps or contradictions? ----> adds tasks, once (checked too)
   |
Report <----- Critic: does it answer the question, with evidence?
   |
Fact Checker: removes citations that do not support their sentence
   |
report, sources and evidence score ----> follow-up questions
```

- **Every loop has a limit**, and each job has a time, call and token budget.
  They are all in `app/config/settings.py` and can be set in `.env`.
- **Agent output is validated** with the Pydantic models in
  `app/schemas/agents.py`. An invalid answer goes back for correction.
- **A failed task does not stop the job.** The report is marked as partly
  complete and lists what is missing. "Retry failed tasks" runs only those.
- **Jobs survive a restart.** Every step is saved in MongoDB, which is also the
  job queue. An interrupted job continues after its last finished step.
- **Citations are checked in code.** A source number that does not exist is
  removed, and a finding without a source is labelled "No source".
- **Sources are ranked in code** (`app/services/source_quality.py`): official
  sites, established news and your own files count most. Blogs and social media
  are left out of the web search. Change `EXCLUDED_DOMAINS` in `.env` to adjust it.
- **The evidence score** counts things: findings with a source, the kind of
  sources, findings confirmed by a second publisher, finished tasks, recent
  sources, open contradictions. It is not the
  chance that the recommendation is right.

## Folders

| Path | What it is |
| --- | --- |
| `app/agents/` | Assessor, planner, critic, the four specialists, fact checker, report writer |
| `app/orchestrator/` | The workflow above |
| `app/worker.py`, `app/jobs/` | Background worker, queue and checkpoints |
| `app/services/llm.py` | All calls to Gemini: retries, limits, validation, search |
| `app/auth/`, `app/api/` | Accounts and the API (documented at `/docs`) |
| `client/` | Website (React) |
| `tests/` | Backend tests |

MongoDB collections: `users`, `sessions`, `research_jobs`, `agent_tasks`,
`sources`, `files`, `audit_logs`, `search_cache` and `rate_limits`. The collection of the
first version, `research_history`, is only read.

## Development

```bash
.venv/bin/pip install -r requirements-dev.txt
```

```bash
.venv/bin/python -m pytest
```

On Windows use `.venv\Scripts\` instead of `.venv/bin/`. The tests need MongoDB
but no Gemini key, and they use a temporary database of their own.

For hot reload of the website, keep `python run.py` running and, in a second
terminal, run `npm run dev`, then open http://localhost:8080.

## Putting it online

- Serve it over HTTPS and set `COOKIE_SECURE=true`.
- Behind a proxy, start uvicorn with `--proxy-headers` and
  `--forwarded-allow-ips` set to the proxy, or all visitors share one login limit.
- Set `METRICS_TOKEN` to enable Prometheus metrics at `/api/metrics`. Logs are
  JSON lines with a request id and job id. `/api/ready` also checks MongoDB.
- To scale, set `RUN_WORKER=false` for the web servers and run
  `python -m app.worker` separately, as many times as you need. The Gemini rate
  limit is per process.
- Turn on backups in MongoDB, and test restoring one.
- Read Google's terms for Grounding with Google Search. They have rules on
  showing search suggestions and storing results. `SEARCH_CACHE_HOURS=0` turns
  the search cache off.

## Problems

| Problem | What to do |
| --- | --- |
| "The database is not reachable", or an SSL handshake error with Atlas | In Atlas, open Network Access and allow your current IP address. Then run `python run.py check`. |
| Rate limit or quota errors | Use `MODEL_NAME=gemini-flash-lite-latest`. The free plan allows only about 20 requests a day for `gemini-flash-latest`, and one question takes roughly 15 to 30. |
| Findings say "No source" | No page supported the claim, or web search was not available. Many free Gemini plans do not include it, so add a `TAVILY_API_KEY`. `python run.py check` tests it. |
| Forgot a password | `python run.py reset-password you@example.com` |
