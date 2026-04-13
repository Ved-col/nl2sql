from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parent
PYTHON_EXE = Path(sys.executable)
API_URL = "http://127.0.0.1:8000"


def _wait_for_health(timeout_seconds: int = 30) -> None:
    start = time.time()
    while time.time() - start < timeout_seconds:
        try:
            response = requests.get(f"{API_URL}/health", timeout=2)
            if response.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.5)
    raise RuntimeError("FastAPI did not become healthy in time.")


def _print_chat_result(payload: dict) -> None:
    print("\n" + "=" * 70)
    print(payload.get("message", ""))
    print("- SQL")
    print(payload.get("sql_query", ""))
    print("- Rows")
    print(json.dumps(payload.get("rows", []), indent=2))
    print("=" * 70 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local NL2SQL app and chat from terminal.")
    parser.add_argument(
        "--question",
        type=str,
        help="Ask a single question. If omitted, starts interactive prompt.",
    )
    parser.add_argument(
        "--skip-seed",
        action="store_true",
        help="Skip running seed_memory.py before server start.",
    )
    args = parser.parse_args()

    db_path = ROOT / "clinic.db"
    if not db_path.exists():
        print("clinic.db not found, running setup_database.py ...")
        subprocess.run([str(PYTHON_EXE), "setup_database.py"], cwd=ROOT, check=True)

    if not args.skip_seed:
        print("Seeding Vanna memory ...")
        subprocess.run([str(PYTHON_EXE), "seed_memory.py"], cwd=ROOT, check=True)

    print("Starting FastAPI server ...")
    server = subprocess.Popen(
        [str(PYTHON_EXE), "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=ROOT,
    )

    try:
        _wait_for_health()
        if args.question:
            response = requests.post(
                f"{API_URL}/chat", json={"question": args.question}, timeout=60
            )
            if response.status_code >= 400:
                raise RuntimeError(
                    f"/chat failed ({response.status_code}): {response.text}"
                )
            _print_chat_result(response.json())
            return

        print("Interactive mode (type 'exit' to stop):")
        while True:
            question = input("You> ").strip()
            if question.lower() in {"exit", "quit"}:
                break
            if not question:
                continue
            try:
                response = requests.post(
                    f"{API_URL}/chat", json={"question": question}, timeout=60
                )
                if response.status_code >= 400:
                    print(f"Error: {response.text}")
                    continue
                _print_chat_result(response.json())
            except requests.RequestException as exc:
                print(f"Request failed: {exc}")
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Run failed: {exc}")
        raise SystemExit(1)
