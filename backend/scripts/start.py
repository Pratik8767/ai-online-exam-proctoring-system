"""Starts the application with one command. start.bat runs this file.

    python backend/scripts/start.py          Only this computer can open the application
    python backend/scripts/start.py --lan    Phones in the same network can open it too
"""

import argparse
import secrets
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
SEED_SCRIPT = Path(__file__).with_name("seed.py")


def create_env_file() -> None:
    """Create .env with a new secret key. An existing file is never changed."""
    if ENV_FILE.exists():
        return
    example = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    content = example.replace("SECRET_KEY=\n", f"SECRET_KEY={secrets.token_hex(32)}\n", 1)
    ENV_FILE.write_text(content, encoding="utf-8")
    print("Created .env with a new secret key.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the application")
    parser.add_argument("--lan", action="store_true", help="allow other devices in the network")
    parser.add_argument("--port", type=int, default=8000)
    arguments = parser.parse_args()

    create_env_file()
    subprocess.run([sys.executable, str(SEED_SCRIPT), "--sample"], check=True)

    print(f"\nOpen http://localhost:{arguments.port} in the browser. Press Ctrl+C to stop.\n")
    host = "0.0.0.0" if arguments.lan else "127.0.0.1"
    server = [
        sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", "backend",
        "--host", host, "--port", str(arguments.port),
    ]  # fmt: skip
    try:
        sys.exit(subprocess.run(server, cwd=PROJECT_ROOT, check=False).returncode)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
