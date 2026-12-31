#!/usr/bin/env python3

import platform
import re
import subprocess
import sys
from pathlib import Path


FORBIDDEN = re.compile(r"libicu|libssl|libcrypto", re.IGNORECASE)
SERVER_BINARIES = ("postgres", "initdb", "pg_ctl")


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} <package-root>", file=sys.stderr)
        return 2

    root = Path(sys.argv[1]).resolve()
    missing = [name for name in SERVER_BINARIES if not (root / "bin" / name).is_file()]
    if missing:
        raise RuntimeError(f"Missing server binaries: {', '.join(missing)}")

    if platform.system() == "Darwin":
        command = ["otool", "-L"]
    else:
        command = ["readelf", "-d"]

    checked = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        try:
            result = subprocess.run(command + [str(path)], capture_output=True, text=True)
        except OSError as error:
            raise RuntimeError(f"Unable to inspect binary dependencies with {command[0]}: {error}") from error
        if result.returncode != 0:
            continue
        checked += 1
        matches = FORBIDDEN.findall(result.stdout)
        if matches:
            raise RuntimeError(f"Forbidden ICU/OpenSSL dependency in {path.relative_to(root)}")

    print(f"Verified {checked} binaries contain no ICU or OpenSSL dependencies")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1)
