"""Tests for how a checkout finds its ports."""

import pytest

from ports import NoPortSlotError, get_port

VARIABLE = "GNOSIS_SERVER_PORT"


@pytest.fixture(autouse=True)
def no_override(monkeypatch):
    monkeypatch.delenv(VARIABLE, raising=False)


@pytest.fixture
def main_checkout(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "gnosis-server").mkdir()
    return tmp_path


@pytest.fixture
def worktree(tmp_path):
    (tmp_path / ".git").write_text("gitdir: /main/.git/worktrees/wt\n")
    (tmp_path / "gnosis-server").mkdir()
    return tmp_path


def reserve(checkout):
    (checkout / "gnosis-server" / ".env").write_text(f"# Slot 2\n\n{VARIABLE}=7098\n")


def test_main_checkout_uses_the_default(main_checkout):
    assert get_port(VARIABLE, 7078, main_checkout) == 7078


def test_worktree_uses_its_slot(worktree):
    reserve(worktree)
    assert get_port(VARIABLE, 7078, worktree) == 7098


def test_worktree_without_a_slot_is_refused(worktree):
    with pytest.raises(NoPortSlotError, match="scripts/wt init"):
        get_port(VARIABLE, 7078, worktree)


def test_environment_variable_wins(worktree, monkeypatch):
    monkeypatch.setenv(VARIABLE, "9000")
    assert get_port(VARIABLE, 7078, worktree) == 9000
    reserve(worktree)
    assert get_port(VARIABLE, 7078, worktree) == 9000
