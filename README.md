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
- `LICENSE` and `COPYRIGHT`
- Runtime DLLs on Windows

The package does not contain `psql` or other PostgreSQL command-line tools.
