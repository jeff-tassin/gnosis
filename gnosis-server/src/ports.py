"""The ports this checkout uses.

A git worktree reserves a port slot, and scripts/wt writes the slot's ports to
gnosis-server/.env. Docker Compose reads that file by itself; the server and the
tests read it here, and the client in gnosis-client/ports.ts.
"""

import os
from pathlib import Path

_CHECKOUT = Path(__file__).resolve().parents[2]


class NoPortSlotError(Exception):
    def __init__(self) -> None:
        super().__init__(
            "This git worktree has no port slot, so it would use the main"
            " checkout's ports. Run `scripts/wt init` in it to reserve one."
        )


def get_port(variable: str, default: int, checkout: Path = _CHECKOUT) -> int:
    """The environment variable, else the worktree's slot, else the default.

    The default belongs to the main checkout, so a worktree without a slot is
    refused.
    """
    value = os.environ.get(variable) or read_env(checkout).get(variable)
    if value:
        return int(value)
    # In a worktree .git is a file that points to the main checkout's .git.
    if (checkout / ".git").is_file():
        raise NoPortSlotError
    return default


def read_env(checkout: Path = _CHECKOUT) -> dict[str, str]:
    """The variables in gnosis-server/.env, which only worktrees have."""
    try:
        text = (checkout / "gnosis-server" / ".env").read_text()
    except FileNotFoundError:
        return {}
    lines = (line.strip() for line in text.splitlines())
    pairs = (line.split("=", 1) for line in lines if "=" in line and line[0] != "#")
    return {name.strip(): value.strip() for name, value in pairs}
