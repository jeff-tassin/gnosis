"""Backs up a database with pg_dump before a migration changes it."""

import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from db import settings
from db.migrations import MigrationError

BACKUP_DIR = Path.home() / ".gnosis" / "backups"
KEPT = 10
# Homebrew does not put libpq's tools on the PATH.
_HOMEBREW_DIRS = [
    Path("/opt/homebrew/opt/libpq/bin"),
    Path("/usr/local/opt/libpq/bin"),
]


def back_up(server_version: int) -> Path:
    """Dump the configured database and return the file.

    The dump holds every note and password hash, so only its owner can read it.
    """
    pg_dump = find_pg_dump(server_version)
    BACKUP_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    BACKUP_DIR.chmod(0o700)
    url = settings.url()
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    path = BACKUP_DIR / f"{url.database}_{stamp}.dump"
    # Named .dump only once it is complete.
    partial = path.with_suffix(".partial")
    partial.touch(mode=0o600)
    try:
        result = subprocess.run(
            [
                *(str(pg_dump), "--format=custom", f"--file={partial}"),
                *(f"--host={url.host}", f"--port={url.port}"),
                *(f"--username={url.username}", "--no-password", str(url.database)),
            ],
            env={**os.environ, "PGPASSWORD": str(url.password)},
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise MigrationError(
                f"The backup failed, so nothing was changed:\n{result.stderr.strip()}"
            )
        partial.rename(path)
    finally:
        partial.unlink(missing_ok=True)
    for old in sorted(BACKUP_DIR.glob(f"{url.database}_*.dump"))[:-KEPT]:
        old.unlink()
    return path


def find_pg_dump(server_version: int) -> Path:
    """The first pg_dump that can dump a server of this major version."""
    on_path = shutil.which("pg_dump")
    candidates = [Path(on_path)] if on_path else []
    candidates += [directory / "pg_dump" for directory in _HOMEBREW_DIRS]
    for candidate in candidates:
        if candidate.is_file() and _major_version(candidate) >= server_version:
            return candidate
    raise MigrationError(
        f"A backup needs pg_dump {server_version} or newer, and none was found, so"
        " nothing was changed. Install it with `brew install libpq`."
    )


def _major_version(pg_dump: Path) -> int:
    output = subprocess.run(
        [str(pg_dump), "--version"], capture_output=True, text=True, check=False
    ).stdout
    match = re.search(r"\) (\d+)", output)
    return int(match[1]) if match else 0
