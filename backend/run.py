"""Starts the API and the demo together: python run.py   (Ctrl+C stops both)

On the first start it creates the database tables and imports the sample tenders.
"""

import socket
import subprocess
import sys
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
API_PORT, DEMO_PORT = 8000, 8501


def port_in_use(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def prepare_database() -> None:
    from sqlalchemy import func, select

    from app import cli
    from app.core.database import get_session_factory
    from app.tenders.models import Tender

    cli.migrate()
    with get_session_factory()() as db:
        has_tenders = db.scalar(select(func.count()).select_from(Tender))
    if not has_tenders:
        cli.main(["import-tenders"])


def main() -> None:
    sys.path.insert(0, str(FOLDER))
    for port in (API_PORT, DEMO_PORT):
        if port_in_use(port):
            sys.exit(f"Port {port} is already in use. Stop the program that uses it and try again.")
    prepare_database()

    api = subprocess.Popen(  # noqa: S603 - fixed arguments
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(API_PORT), "--log-level", "warning"],
        cwd=FOLDER,
    )
    try:
        for _ in range(60):
            if api.poll() is not None:
                sys.exit("The API could not start. The reason is shown above.")
            if port_in_use(API_PORT):
                break
            time.sleep(0.5)
        else:
            sys.exit("The API did not start in time.")
        print(f"\nAPI:  http://127.0.0.1:{API_PORT}/docs\nDemo: http://localhost:{DEMO_PORT}\nCtrl+C stops both.\n")
        subprocess.run(  # noqa: S603 - fixed arguments
            [sys.executable, "-m", "streamlit", "run", "demo/app.py", "--server.port", str(DEMO_PORT)],
            cwd=FOLDER,
            check=False,
        )
    except KeyboardInterrupt:
        pass
    finally:
        api.terminate()
        api.wait()
        print("Stopped.")


if __name__ == "__main__":
    main()
