# PostgreSQL 19 Mini for Flutter Desktop

The build script downloads official PostgreSQL 19.0.0 binaries from
`theseus-rs/postgresql-binaries`, verifies each archive with SHA-256, and
creates platform-specific server packages.

## Downloads

Prebuilt packages are available from the
[PostgreSQL Mini 19.0.0 release](https://github.com/chuanhaisoft/postgresql-mini/releases/tag/v19.0.0):

- Windows x86-64
- Windows ARM64
- macOS x86-64
- macOS ARM64
- Linux x86-64
- Linux ARM64

Verify downloaded assets with `SHA256SUMS.txt`.

## Build

```bash
python3 build-postgresql-mini.py --target all
```

Build one platform:

```bash
python3 build-postgresql-mini.py --target linux-x86_64
python3 build-postgresql-mini.py --target windows-x86_64
python3 build-postgresql-mini.py --target macos-aarch64
```

Available targets:

- `windows-x86_64`
- `windows-aarch64`
- `macos-x86_64`
- `macos-aarch64`
- `linux-x86_64`
- `linux-aarch64`

Output layout:

```text
postgresql-mini/
  linux/x86_64/
  linux/aarch64/
  macos/x86_64/
  macos/aarch64/
  windows/x86_64/
  windows/aarch64/
```

Each package keeps:

- Server executables: `postgres`, `initdb`, and `pg_ctl`
- Runtime libraries and core PostgreSQL data
- Core `plpgsql` extension files
- Core text-search and replication modules
- `LICENSE` and `COPYRIGHT`
- Required runtime DLLs on Windows

The package does not contain `psql` or other PostgreSQL command-line tools.

Windows packages also remove Python, development headers/libraries, encoding
conversion modules, and optional contrib extensions. Their runtime DLL set is
based on the recursive PE import closure of the server executables and `libpq`.
They still depend on the Microsoft Visual C++ runtime being available on the
target system (or bundled by the Flutter app).
Use UTF-8 databases; the non-UTF-8 encoding conversion modules are omitted.

The Windows package keeps ICU, OpenSSL, XML, LZ4, and Zstandard DLLs because
the upstream PostgreSQL executables import them. Removing those libraries
requires rebuilding PostgreSQL rather than pruning the existing binaries.

Measured on the upstream 19.0.0 archives, Windows x86-64 shrinks from
123.38 MiB / 2,913 files to 57.57 MiB / 688 files; Windows ARM64 shrinks from
125.32 MiB / 2,913 files to 57.67 MiB / 688 files.

## Windows B variant

The manual `Build PostgreSQL Mini B` workflows rebuild PostgreSQL 19.0.0 with
ICU and SSL disabled, then smoke-test the server natively before adding
B-specific archives to the release. PL/Python is disabled too, so its Python
runtime cannot reintroduce an OpenSSL dependency. The original A packages
remain available. B databases should use UTF-8 and `C` locale, and clients
should set `sslmode=disable`.
The Linux B builds also disable XML/XSLT because the bundled Debian `libxml2`
links to ICU; macOS and Windows B builds retain XML support.

The tested B packages are available from the same release:

- [Windows x86-64](https://github.com/chuanhaisoft/postgresql-mini/releases/download/v19.0.0/postgresql-mini-19.0.0-b-windows-x86_64.zip) — 15.29 MiB unpacked
- [Windows ARM64](https://github.com/chuanhaisoft/postgresql-mini/releases/download/v19.0.0/postgresql-mini-19.0.0-b-windows-aarch64.zip) — 15.46 MiB unpacked
- [Linux x86-64](https://github.com/chuanhaisoft/postgresql-mini/releases/download/v19.0.0/postgresql-mini-19.0.0-b-linux-x86_64.tar.gz)
- [Linux ARM64](https://github.com/chuanhaisoft/postgresql-mini/releases/download/v19.0.0/postgresql-mini-19.0.0-b-linux-aarch64.tar.gz)
- [macOS x86-64](https://github.com/chuanhaisoft/postgresql-mini/releases/download/v19.0.0/postgresql-mini-19.0.0-b-macos-x86_64.tar.gz)
- [macOS ARM64](https://github.com/chuanhaisoft/postgresql-mini/releases/download/v19.0.0/postgresql-mini-19.0.0-b-macos-aarch64.tar.gz)

Verify Windows B packages with `SHA256SUMS-B.txt` and Unix B packages with
`SHA256SUMS-B-UNIX.txt`. B removes ICU locale/collation support and TLS; use
the A package if either capability is required.
