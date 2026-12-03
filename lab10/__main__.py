"""Run integration tests before opening the Lab 10 command-line menu."""

import sys

from lab10.startup import run_application


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(run_application())
