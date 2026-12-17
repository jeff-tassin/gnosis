"""Tests for the script that manages the browser tests' users."""

import sys

import pytest

import e2e_user
from db import testing


def test_only_the_test_server_is_changed(monkeypatch):
    monkeypatch.setattr(testing, "_MARKER", "gnosis_no_such_marker")
    monkeypatch.setattr(sys, "argv", ["e2e_user.py", "delete", "jeff"])
    with pytest.raises(testing.TestServerError, match="not the test server"):
        e2e_user.main()
