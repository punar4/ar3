"""Test setup: every test run uses a throwaway ledger and a fixed secret, never ./ar3.db."""

import pytest

import ledger as lg


@pytest.fixture(autouse=True)
def isolated_ledger(tmp_path, monkeypatch):
    monkeypatch.setenv("AR3_DB_PATH", str(tmp_path / "ar3_test.db"))
    monkeypatch.setenv("AR3_SECRET", "test-secret")
    monkeypatch.setattr(lg, "_default", None)
    yield
    monkeypatch.setattr(lg, "_default", None)
