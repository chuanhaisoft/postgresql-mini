#!/usr/bin/env python3

import sys
from pathlib import Path


REPLACEMENTS = (
    ('  "$PKG_CONFIG" --print-errors --exists icu-uc icu-i18n\n', ""),
    ("  icu \\\n", ""),
    ('  "$openssl_package" \\\n', ""),
    ("    -Dicu=enabled \\\n", "    -Dicu=disabled \\\n"),
    ("    -Dssl=openssl \\\n", "    -Dssl=none \\\n"),
)


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} <upstream-build-windows.sh>", file=sys.stderr)
        return 2

    path = Path(sys.argv[1])
    text = path.read_text(encoding="utf-8")
    for old, new in REPLACEMENTS:
        count = text.count(old)
        if count != 1:
            raise RuntimeError(f"Expected one occurrence of {old!r} in {path}; found {count}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    print(f"Patched PostgreSQL 19.0.0 build: ICU disabled, SSL disabled")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
