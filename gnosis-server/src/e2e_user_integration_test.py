"""Tests for the script that manages the browser tests' users."""

import sys

import pytest

import e2e_user


@pytest.mark.parametrize("name", [None, "gnosis", "gnosis_dev"])
def test_only_a_test_database_is_changed(name, monkeypatch):
    if name is None:
        monkeypatch.delenv("GNOSIS_DB_NAME")
    else:
        monkeypatch.setenv("GNOSIS_DB_NAME", name)
    monkeypatch.setattr(sys, "argv", ["e2e_user.py", "delete", "jeff"])
    with pytest.raises(ValueError, match="Not a test database name"):
        e2e_user.main()
