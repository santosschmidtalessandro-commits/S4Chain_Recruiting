"""Starts the API and the demo page together: python run.py   (Ctrl+C stops both)"""
import socket
import subprocess
import sys
import time
from pathlib import Path

import db
from load import load

FOLDER = Path(__file__).parent
PORT = 8000


def port_is_open():
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def main():
    if port_is_open():
        sys.exit(f"Port {PORT} is already in use. Close the old API window and try again.")
    if not db.get_tenders():
        print(f"{load(FOLDER / 'data' / 'tenders.json')} tenders loaded")

    api = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--log-level", "warning"],
                           cwd=FOLDER)
    try:
        for _ in range(60):  # wait up to 30 seconds
            if api.poll() is not None:
                sys.exit("The API could not start. The reason is shown above.")
            if port_is_open():
                break
            time.sleep(0.5)
        else:
            sys.exit("The API did not start in time.")
        print("API and page are running. Press Ctrl+C to stop both.")
        subprocess.run([sys.executable, "-m", "streamlit", "run", "demo.py"], cwd=FOLDER)
    except KeyboardInterrupt:
        pass
    finally:
        api.terminate()
        api.wait()
        print("Stopped.")


if __name__ == "__main__":
    main()
