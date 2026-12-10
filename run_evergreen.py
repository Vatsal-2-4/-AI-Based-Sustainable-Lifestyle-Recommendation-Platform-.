"""Start the local landing page and Streamlit app together."""

from pathlib import Path
from subprocess import Popen, TimeoutExpired
import sys
from time import sleep


def main():
    project = Path(__file__).resolve().parent
    services = (
        ("Dashboard", ["streamlit", "run", "app.py", "--server.address", "127.0.0.1",
                       "--server.port", "8502", "--server.headless", "true"]),
        ("Landing page", ["http.server", "8503", "--bind", "127.0.0.1", "--directory", "landing"]),
    )
    processes = []
    try:
        for name, args in services:
            processes.append((name, Popen([sys.executable, "-m", *args], cwd=project)))
        print("Open http://localhost:8503/ once the servers finish starting. Press Ctrl+C to stop both.", flush=True)
        while True:
            for name, process in processes:
                if process.poll() is not None:
                    print(f"{name} exited with status {process.returncode}.", file=sys.stderr)
                    return 1
            sleep(0.4)
    except KeyboardInterrupt:
        return 0
    finally:
        for _, process in processes:
            if process.poll() is None:
                process.terminate()
        for _, process in processes:
            try:
                process.wait(timeout=3)
            except TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    sys.exit(main())
