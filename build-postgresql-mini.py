#!/usr/bin/env python3

import argparse
import hashlib
import fnmatch
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path


VERSION = "19.0.0"
BASE_URL = f"https://github.com/theseus-rs/postgresql-binaries/releases/download/{VERSION}"

ASSETS = {
    ("windows", "x86_64"): "postgresql-19.0.0-x86_64-pc-windows-msvc.zip",
    ("windows", "aarch64"): "postgresql-19.0.0-aarch64-pc-windows-msvc.zip",
    ("macos", "x86_64"): "postgresql-19.0.0-x86_64-apple-darwin.tar.gz",
    ("macos", "aarch64"): "postgresql-19.0.0-aarch64-apple-darwin.tar.gz",
    ("linux", "x86_64"): "postgresql-19.0.0-x86_64-unknown-linux-gnu.tar.gz",
    ("linux", "aarch64"): "postgresql-19.0.0-aarch64-unknown-linux-gnu.tar.gz",
}

WINDOWS_SERVER_EXES = {"postgres.exe", "initdb.exe", "pg_ctl.exe"}
WINDOWS_RUNTIME_DLLS = {
    "x86_64": {
        "libpq.dll",
        "libcrypto-3-x64.dll",
        "libssl-3-x64.dll",
        "icuuc79.dll",
        "icuin79.dll",
        "icudt79.dll",
        "libxml2.dll",
        "iconv-2.dll",
        "libz.dll",
        "lz4.dll",
        "zstd.dll",
    },
    "aarch64": {
        "libpq.dll",
        "libcrypto-3-arm64.dll",
        "libssl-3-arm64.dll",
        "icuuc79.dll",
        "icuin79.dll",
        "icudt79.dll",
        "libxml2.dll",
        "iconv-2.dll",
        "libz.dll",
        "lz4.dll",
        "zstd.dll",
    },
}
WINDOWS_SERVER_MODULES = {
    "dict_snowball.dll",
    "libpqwalreceiver.dll",
    "pgoutput.dll",
    "plpgsql.dll",
}
UNIX_B_FEATURE_PATTERNS = {
    "icu": ("libicu*.so*", "libicu*.dylib", "icudt*.dat"),
    "ssl": ("libssl*.so*", "libcrypto*.so*", "libssl*.dylib", "libcrypto*.dylib"),
}


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url}")
    with urllib.request.urlopen(url) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)


def verify_sha256(archive: Path) -> None:
    sha_url = BASE_URL + "/" + archive.name + ".sha256"
    sha_file = archive.with_suffix(archive.suffix + ".sha256")
    download(sha_url, sha_file)
    expected = sha_file.read_text(encoding="ascii").split()[0].lower()
    digest = hashlib.sha256()
    with archive.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != expected:
        raise RuntimeError(f"SHA-256 mismatch for {archive.name}: expected {expected}, got {actual}")
    print(f"Verified SHA-256: {actual}")


def extract(archive: Path, destination: Path) -> Path:
    print(f"Extracting {archive.name}")
    destination.mkdir(parents=True, exist_ok=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as source:
            source.extractall(destination)
    else:
        with tarfile.open(archive, "r:gz") as source:
            source.extractall(destination)

    roots = [path for path in destination.iterdir() if path.is_dir()]
    if len(roots) != 1:
        raise RuntimeError(f"Unexpected archive layout in {archive.name}")
    return roots[0]


def remove_empty_directories(root: Path) -> None:
    for directory in sorted(root.rglob("*"), reverse=True):
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()


def windows_runtime_dlls(arch: str, disable_icu: bool, disable_ssl: bool) -> set[str]:
    libraries = set(WINDOWS_RUNTIME_DLLS[arch])
    if disable_icu:
        libraries.difference_update({"icuuc79.dll", "icuin79.dll", "icudt79.dll"})
    if disable_ssl:
        ssl_arch = "x64" if arch == "x86_64" else "arm64"
        libraries.difference_update(
            {f"libcrypto-3-{ssl_arch}.dll", f"libssl-3-{ssl_arch}.dll"}
        )
    return libraries


def prune(
    root: Path,
    platform: str,
    arch: str,
    disable_icu: bool = False,
    disable_ssl: bool = False,
) -> None:
    runtime_dlls = windows_runtime_dlls(arch, disable_icu, disable_ssl)
    disabled_patterns = []
    if disable_icu:
        disabled_patterns.extend(UNIX_B_FEATURE_PATTERNS["icu"])
    if disable_ssl:
        disabled_patterns.extend(UNIX_B_FEATURE_PATTERNS["ssl"])
    bin_dir = root / "bin"
    if bin_dir.is_dir():
        for path in bin_dir.iterdir():
            if platform == "windows":
                keep = path.is_file() and (
                    path.name in WINDOWS_SERVER_EXES
                    or path.name in runtime_dlls
                )
            else:
                keep = path.is_file() and path.name in {"postgres", "initdb", "pg_ctl"}
            if not keep:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()

    share_dir = root / "share"
    if share_dir.is_dir():
        for name in ("doc", "html", "man", "locale"):
            path = share_dir / name
            if path.exists():
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
        extension_dir = share_dir / "extension"
        if extension_dir.is_dir():
            for path in extension_dir.iterdir():
                if path.is_file() and not (
                    path.name == "plpgsql.control"
                    or path.name.startswith("plpgsql--")
                ):
                    path.unlink()

    lib_dir = root / "lib"
    if lib_dir.is_dir():
        if platform == "windows":
            for path in lib_dir.iterdir():
                if path.is_file() and path.suffix.lower() == ".dll":
                    if path.name not in WINDOWS_SERVER_MODULES:
                        path.unlink()
            for name in ("pgxs", "pkgconfig"):
                path = lib_dir / name
                if path.exists():
                    shutil.rmtree(path)
        for path in lib_dir.rglob("*"):
            if (path.is_file() or path.is_symlink()) and any(
                fnmatch.fnmatch(path.name, pattern) for pattern in disabled_patterns
            ):
                path.unlink()
        for path in lib_dir.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() in {".a", ".la", ".lib", ".pc"}:
                path.unlink()

    include_dir = root / "include"
    if include_dir.exists():
        shutil.rmtree(include_dir)
    for name in ("pgxs", "pkgconfig"):
        path = lib_dir / name
        if path.exists():
            shutil.rmtree(path)

    for name in ("README.md", "build-manifest.json", "runtime-dependencies.json",
                 "source-input.json", "target-validation.json"):
        path = root / name
        if path.is_file():
            path.unlink()

    remove_empty_directories(root)

    if platform == "windows":
        required_files = (
            [root / "bin" / name for name in WINDOWS_SERVER_EXES]
            + [root / "bin" / name for name in runtime_dlls]
            + [root / "lib" / name for name in WINDOWS_SERVER_MODULES]
            + [root / "share" / "extension" / "plpgsql.control"]
        )
        missing = [path.relative_to(root) for path in required_files if not path.is_file()]
        if missing:
            raise RuntimeError(f"Missing required Windows runtime files: {', '.join(map(str, missing))}")
    if disabled_patterns:
        remaining = [
            path.relative_to(root)
            for path in root.rglob("*")
            if any(fnmatch.fnmatch(path.name, pattern) for pattern in disabled_patterns)
        ]
        if remaining:
            raise RuntimeError(f"Disabled runtime libraries remain: {', '.join(map(str, remaining))}")


def total_size(root: Path) -> int:
    return sum(path.stat().st_size for path in root.rglob("*") if path.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download and prune PostgreSQL 19 binaries for Flutter desktop apps"
    )
    parser.add_argument(
        "--target",
        action="append",
        choices=["windows-x86_64", "windows-aarch64", "macos-x86_64",
                 "macos-aarch64", "linux-x86_64", "linux-aarch64", "all"],
        default=[],
    )
    parser.add_argument("--work", type=Path, default=Path("/tmp/postgresql-mini-build"))
    parser.add_argument("--output", type=Path, default=Path("postgresql-mini"))
    parser.add_argument("--prune-existing", type=Path)
    parser.add_argument("--disable-icu", action="store_true")
    parser.add_argument("--disable-ssl", action="store_true")
    args = parser.parse_args()

    if args.prune_existing:
        if len(args.target) != 1:
            parser.error("--prune-existing requires exactly one --target")
        if args.target[0] == "all":
            parser.error("--prune-existing cannot be used with --target all")
        platform, arch = args.target[0].split("-", 1)
        if platform not in {"windows", "linux", "macos"}:
            parser.error("--prune-existing requires a supported desktop platform")
        prune(args.prune_existing, platform, arch, args.disable_icu, args.disable_ssl)
        print(f"{platform}/{arch}: {total_size(args.prune_existing) / 1024 / 1024:.1f} MiB")
        return 0
    if args.disable_icu or args.disable_ssl:
        parser.error("--disable-icu and --disable-ssl require --prune-existing")

    if not args.target or "all" in args.target:
        targets = list(ASSETS)
    else:
        targets = []
        for item in args.target:
            platform, arch = item.split("-", 1)
            targets.append((platform, arch))

    args.output.mkdir(parents=True, exist_ok=True)
    args.work.mkdir(parents=True, exist_ok=True)

    for platform, arch in targets:
        asset_name = ASSETS[(platform, arch)]
        archive = args.work / asset_name
        if not archive.exists():
            download(BASE_URL + "/" + asset_name, archive)
        verify_sha256(archive)

        extract_dir = args.work / f"extracted-{platform}-{arch}"
        if extract_dir.exists():
            shutil.rmtree(extract_dir)
        source_root = extract(archive, extract_dir)
        prune(source_root, platform, arch)

        destination = args.output / platform / arch
        if destination.exists():
            shutil.rmtree(destination)
        shutil.move(str(source_root), str(destination))

        print(f"{platform}/{arch}: {total_size(destination) / 1024 / 1024:.1f} MiB")

    print(f"Packages written to {args.output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        raise
