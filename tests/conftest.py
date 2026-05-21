"""
conftest.py — Shared fixtures for HexStrike AI test suite.

Autouse fixtures guarantee deterministic, isolated test runs:
  - tool_resolver._cache is cleared before every test so resolver state
    does not leak between tests.
  - The module-level execute_command LRU/HexStrikeCache is cleared before
    every test so cached command results do not pollute later tests.
  - Flask test client is provided as a session-scoped fixture.

Determinism plan:
  - No real network requests; Flask test client uses TESTING=True.
  - subprocess.Popen is monkeypatched per test where needed (see
    test_executor.py). The autouse fixtures here only clear state; they do
    NOT patch subprocess globally to avoid accidentally breaking tests that
    deliberately exercise real subprocesses within the test environment.
  - tool_resolver.is_available is monkeypatched per test using
    pytest.monkeypatch where availability must be controlled.
"""

import sys
import os
import pytest

# Make the project root importable without needing an install.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import hexstrike_server as _hs


@pytest.fixture(autouse=True)
def _clear_tool_resolver_cache():
    """
    Given: a test is about to run
    When:  the tool_resolver singleton has stale _cache entries from a prior test
    Then:  clear them so each test starts from a clean resolver state.
    """
    _hs.tool_resolver._cache.clear()
    yield
    _hs.tool_resolver._cache.clear()


@pytest.fixture(autouse=True)
def _clear_command_cache():
    """
    Given: the module-level HexStrikeCache may hold results from prior runs
    When:  a new test starts
    Then:  the internal OrderedDict is cleared so no cached results can be
           returned from execute_command unexpectedly.
    """
    _hs.cache.cache.clear()
    yield
    _hs.cache.cache.clear()


@pytest.fixture(scope="session")
def flask_app():
    """Return the Flask application in testing mode."""
    _hs.app.config["TESTING"] = True
    return _hs.app


@pytest.fixture()
def client(flask_app):
    """Return a Flask test client; each test gets a fresh request context."""
    with flask_app.test_client() as c:
        yield c
