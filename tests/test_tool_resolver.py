"""
test_tool_resolver.py — Behavioural tests for ToolResolver.is_available().

These tests pin the contract of ToolResolver._probe via the public
is_available() entry point. They are deterministic: shutil.which is
monkeypatched in every test, so results never depend on what binaries are
actually installed on the host.

Regression coverage:
  is_available(tool_name) with the default empty fallback_cmd must consult
  shutil.which(tool_name). Before the _probe fix the generic branch was
  guarded by `if fallback_cmd:` and was skipped entirely for the one-arg
  call, so every PATH tool not listed in _CANDIDATES was falsely reported
  unavailable. test_is_available_one_arg_true is the explicit regression
  test: it fails against the broken _probe and passes after the fix.

The autouse _clear_tool_resolver_cache fixture in conftest.py clears
tool_resolver._cache before and after each test, so resolver state never
leaks between tests; no manual cache handling is needed here.
"""

import hexstrike_server as hs


def test_is_available_one_arg_true(monkeypatch):
    """
    Given: a tool name not present in ToolResolver._CANDIDATES and no
           explicit fallback_cmd
    When:  shutil.which reports the tool is on PATH
    Then:  is_available(tool_name) returns True.

    This is the regression test for the _probe defect: the one-arg call
    must reach the shutil.which probe even though fallback_cmd is empty.
    """
    assert "sometool" not in hs.ToolResolver._CANDIDATES
    monkeypatch.setattr(hs.shutil, "which", lambda name: "/usr/bin/" + name)
    assert hs.tool_resolver.is_available("sometool") is True


def test_is_available_one_arg_false(monkeypatch):
    """
    Given: a tool name not in _CANDIDATES and no explicit fallback_cmd
    When:  shutil.which reports the tool is not on PATH
    Then:  is_available(tool_name) returns False.
    """
    assert "sometool" not in hs.ToolResolver._CANDIDATES
    monkeypatch.setattr(hs.shutil, "which", lambda name: None)
    assert hs.tool_resolver.is_available("sometool") is False


def test_is_available_empty_candidate_list_false(monkeypatch):
    """
    Given: a tool whose _CANDIDATES entry is an empty list (networkminer,
           Windows-only, never available on Linux)
    When:  shutil.which would otherwise report any name as present
    Then:  is_available("networkminer") returns False, because the
           candidate branch short-circuits before the generic probe.

    This proves the candidate branch is taken whenever _CANDIDATES has an
    entry for the tool (even an empty one), independent of the _probe fix.
    """
    assert hs.ToolResolver._CANDIDATES.get("networkminer") == []
    monkeypatch.setattr(hs.shutil, "which", lambda name: "/usr/bin/" + name)
    assert hs.tool_resolver.is_available("networkminer") is False


def test_is_available_explicit_fallback_true(monkeypatch):
    """
    Given: a tool not in _CANDIDATES with an explicit multi-token
           fallback_cmd
    When:  shutil.which reports the command's first token is on PATH
    Then:  is_available(tool_name, fallback_cmd) returns True.

    Behaviour-preserving check: the explicit-fallback path must keep
    working exactly as before the _probe fix.
    """
    assert "sometool" not in hs.ToolResolver._CANDIDATES
    monkeypatch.setattr(hs.shutil, "which", lambda name: "/usr/bin/" + name)
    assert hs.tool_resolver.is_available("sometool", "sometool --flag") is True


def test_is_available_explicit_fallback_false(monkeypatch):
    """
    Given: a tool not in _CANDIDATES with an explicit fallback_cmd
    When:  shutil.which reports the command's first token is not on PATH
    Then:  is_available(tool_name, fallback_cmd) returns False.
    """
    assert "sometool" not in hs.ToolResolver._CANDIDATES
    monkeypatch.setattr(hs.shutil, "which", lambda name: None)
    assert hs.tool_resolver.is_available("sometool", "sometool --flag") is False
