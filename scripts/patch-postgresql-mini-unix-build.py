#!/usr/bin/env python3

import argparse
from pathlib import Path


PATCHES = {
    "linux": {
        "dockerfiles/Dockerfile.linux-gnu": (
            ("        libicu-dev \\\n", ""),
            ("        libssl-dev \\\n", ""),
            ("        libxml2-dev \\\n", ""),
            ("        libxslt-dev \\\n", ""),
            ("      --with-icu \\\n", "      --without-icu \\\n"),
            ("      --with-openssl \\\n", "      --without-openssl \\\n"),
            ("      --with-libxml \\\n", "      --without-libxml \\\n"),
            ("      --with-libxslt \\\n", "      --without-libxslt \\\n"),
            ("      $([ $major_version -ge 15 ] && echo \"--with-python\") \\\n",
             "      --without-python \\\n"),
        ),
    },
    "macos": {
        "scripts/configure-macos.sh": (
            ("brew install --overwrite python@3.12\n",
             "if brew list --versions openssl@1.1 >/dev/null 2>&1; then\n"
             "    brew unlink openssl@1.1 || true\n"
             "fi\n"),
            ("fop jq icu4c libxml2 libxslt llvm@16 lz4 openssl@3 pkgconf python@3.13 readline zstd",
             "jq libxml2 libxslt lz4 pkgconf readline zstd"),
            ("for formula in icu4c libxml2 libxslt lz4 openssl@3 readline zstd; do",
             "for formula in libxml2 libxslt lz4 readline zstd; do"),
            ("export PYTHON=\"$(brew --prefix python@3.13)/bin/python3.13\"\n",
             "export PYTHON=\"$(command -v python3)\"\n"),
        ),
        "scripts/macos-options.sh": (
            ("--with-icu --without-ldap", "--without-icu --without-ldap"),
            ("--with-lz4 --with-openssl --with-pgport", "--with-lz4 --without-openssl --with-pgport"),
            ("configure_options+=(--with-python)", "configure_options+=(--without-python)"),
            ("configure_options+=(--with-llvm --with-zstd)", "configure_options+=(--without-llvm --with-zstd)"),
        ),
        "scripts/build-macos.sh": (
            ("for feature in USE_ICU USE_LZ4 USE_OPENSSL USE_LIBXML USE_LIBXSLT; do",
             "for feature in USE_LZ4 USE_LIBXML USE_LIBXSLT; do"),
            ("if [ \"$major_version\" -ge 15 ]; then\n"
             "    find \"$INSTALL_DIRECTORY/lib\" -type f \\( -name plpython3.so -o -name plpython3.dylib \\) | grep -q .\n"
             "fi\n", ""),
            ("if [ \"$major_version\" -ge 16 ]; then\n"
             "    grep -q '^#define USE_LLVM 1$' src/include/pg_config.h\n"
             "    grep -q '^#define USE_ZSTD 1$' src/include/pg_config.h\n"
             "fi\n", ""),
        ),
    },
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply PostgreSQL Mini B build options")
    parser.add_argument("--platform", choices=PATCHES, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    args = parser.parse_args()

    for relative, replacements in PATCHES[args.platform].items():
        path = args.upstream / relative
        text = path.read_text(encoding="utf-8")
        for old, new in replacements:
            count = text.count(old)
            if count != 1:
                raise RuntimeError(f"Expected one occurrence of {old!r} in {path}; found {count}")
            text = text.replace(old, new, 1)
        path.write_text(text, encoding="utf-8")
        print(f"Patched {path.relative_to(args.upstream)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
