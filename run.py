"""
Start OrchestrAI: one command, one port.

    python run.py

Installs what is missing, builds the website, then serves the website and the
API together on http://localhost:8000 (set PORT to use another port).

    python run.py check                  test the database, Gemini and web search
    python run.py reset-password EMAIL   set a new password for an account
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PNPM = ["--yes", "pnpm@10.14.0"]


def run(*command):
    print(">", *command, flush=True)
    result = subprocess.run([str(part) for part in command], cwd=ROOT)
    if result.returncode:
        sys.exit(f"\nThis step failed: {' '.join(map(str, command))}")


def newer(source: Path, stamp: Path) -> bool:
    return not stamp.exists() or source.stat().st_mtime > stamp.stat().st_mtime


def prepare_env_file():
    env = ROOT / ".env"
    if env.exists():
        return
    old = ROOT / "backend" / ".env"  # left over from the two-folder layout
    source = old if old.exists() else ROOT / ".env.example"
    shutil.copyfile(source, env)
    print(f"Created .env from {source.relative_to(ROOT)}")
    if source != old:
        print("Open .env and add your GEMINI_API_KEY, then run this again.")
        sys.exit(1)


def prepare_backend():
    if not VENV_PYTHON.exists():
        run(sys.executable, "-m", "venv", VENV)
    requirements = ROOT / "requirements.txt"
    stamp = VENV / ".installed"
    if newer(requirements, stamp):
        run(VENV_PYTHON, "-m", "pip", "install", "-r", requirements)
        stamp.touch()


def prepare_frontend():
    npx = shutil.which("npx")
    if npx is None:
        sys.exit("Node.js 22 or newer is required: https://nodejs.org")
    stamp = ROOT / "node_modules" / ".installed"
    if newer(ROOT / "pnpm-lock.yaml", stamp):
        run(npx, *PNPM, "install", "--frozen-lockfile")
        stamp.touch()
    run(npx, *PNPM, "run", "build")


def main():
    prepare_env_file()
    prepare_backend()
    if sys.argv[1:2] == ["check"]:
        run(VENV_PYTHON, "-m", "scripts.check_setup")
        return
    if sys.argv[1:2] == ["reset-password"]:
        run(VENV_PYTHON, "-m", "scripts.reset_password", *sys.argv[2:])
        return
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    prepare_frontend()
    port = os.getenv("PORT", "8000")
    print(f"\nOrchestrAI is starting on http://localhost:{port}\n", flush=True)
    try:
        run(VENV_PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", port,
            "--timeout-graceful-shutdown", "3")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
