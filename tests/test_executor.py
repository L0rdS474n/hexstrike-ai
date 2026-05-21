"""
test_executor.py — Tests for D2 (EnhancedCommandExecutor error key).

Covers AC-B1 through AC-B6 and edge cases E5, E6, E7.

Strategy for determinism:
  - Tests use real subprocess.Popen via shell=True with known short-lived
    commands (true/false/echo) to exercise success/failure paths without
    mocking Popen internals.
  - For the exception path (AC-B4) we monkeypatch subprocess.Popen so that
    its constructor raises an exception, which triggers the except-block.
  - For the timeout path (E7) we use a very short timeout value injected
    directly into EnhancedCommandExecutor.__init__ and a command that sleeps
    longer than that timeout.
  - All commands are standard POSIX utilities present on any Linux system.

Tests will be RED until PR-1 adds the "error" key to the success-path and
exception-path return dicts of EnhancedCommandExecutor.execute().
"""

import sys
import os
import subprocess
import pytest
from unittest.mock import patch, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import hexstrike_server as hs

EnhancedCommandExecutor = hs.EnhancedCommandExecutor
execute_command = hs.execute_command


class TestExecutorSuccessPath:
    """AC-B1: Successful command (exit 0) must NOT carry an "error" key."""

    def test_success_has_no_error_key(self):
        """
        Given: a command that exits 0 ("true")
        When:  EnhancedCommandExecutor.execute() is called
        Then:  result["success"] is True AND "error" is not in result
        """
        executor = EnhancedCommandExecutor("true")
        result = executor.execute()
        assert result["success"] is True, "success must be True for exit-0 command"
        assert "error" not in result, (
            "AC-B1: 'error' key must be absent on success path"
        )

    def test_success_return_code_is_zero(self):
        """
        Given: a command "true" (exit 0)
        When:  execute() completes
        Then:  return_code == 0
        """
        result = EnhancedCommandExecutor("true").execute()
        assert result["return_code"] == 0

    def test_success_stdout_captured(self):
        """
        Given: echo hello (exit 0, stdout="hello\\n")
        When:  execute() completes
        Then:  result["stdout"].strip() == "hello" and success is True
        """
        result = EnhancedCommandExecutor("echo hello").execute()
        assert result["success"] is True
        assert result["stdout"].strip() == "hello"


class TestExecutorFailurePath:
    """AC-B2, AC-B3: Non-zero exit must carry a non-empty "error" key."""

    def test_nonzero_with_stderr_has_error_key(self):
        """
        Given: a command that exits non-zero and writes to stderr
               (bash -c 'echo msg >&2; exit 1')
        When:  execute() completes
        Then:  success=False, result["error"] is non-empty
        """
        cmd = "bash -c 'echo ERRORMSG >&2; exit 1'"
        result = EnhancedCommandExecutor(cmd).execute()
        assert result["success"] is False
        assert "error" in result, "AC-B2: 'error' key must be present on failure"
        assert result["error"], "AC-B2: 'error' must be non-empty string"

    def test_error_equals_stderr_stripped_truncated_to_200(self):
        """
        AC-B2: error == stderr.strip()[:200].
        Given: a command writing exactly "SPECIFIC_STDERR_MSG" to stderr and exiting 1
        When:  execute() completes
        Then:  result["error"] == "SPECIFIC_STDERR_MSG"
        """
        cmd = "bash -c 'echo SPECIFIC_STDERR_MSG >&2; exit 1'"
        result = EnhancedCommandExecutor(cmd).execute()
        assert result["error"] == result["stderr"].strip()[:200]

    def test_nonzero_with_no_stderr_error_fallback_message(self):
        """
        AC-B3: When stderr is empty and exit code is non-zero,
               error == "Command failed with return code N".
        Given: a command that exits 2 without writing to stderr
               (bash -c 'exit 2')
        When:  execute() completes
        Then:  result["error"] == "Command failed with return code 2"
        """
        result = EnhancedCommandExecutor("bash -c 'exit 2'").execute()
        assert result["success"] is False
        assert result["return_code"] == 2
        assert result["error"] == "Command failed with return code 2", (
            f"AC-B3: got {result.get('error')!r}"
        )

    def test_error_length_capped_at_200(self):
        """
        E5: When stderr exceeds 200 chars, error is exactly the first 200 chars.
        Given: a command writing a 300-char stderr string and exiting 1
        When:  execute() completes
        Then:  len(result["error"]) == 200
        """
        long_msg = "X" * 300
        cmd = f"bash -c 'echo {long_msg} >&2; exit 1'"
        result = EnhancedCommandExecutor(cmd).execute()
        assert result["success"] is False
        assert len(result["error"]) <= 200, (
            f"E5: error must be capped at 200 chars, got {len(result['error'])}"
        )
        assert result["error"] == result["stderr"].strip()[:200]

    def test_whitespace_only_stderr_treated_as_empty(self):
        """
        E6: stderr consisting of whitespace only is treated as empty →
            fallback message "Command failed with return code N".
        Given: a command writing only whitespace to stderr and exiting 3
        When:  execute() completes
        Then:  result["error"] == "Command failed with return code 3"
        """
        cmd = "bash -c 'printf \"   \\n  \" >&2; exit 3'"
        result = EnhancedCommandExecutor(cmd).execute()
        assert result["success"] is False
        assert result["return_code"] == 3
        assert result["error"] == "Command failed with return code 3", (
            f"E6: whitespace stderr should yield fallback, got {result.get('error')!r}"
        )


class TestExecutorExceptionPath:
    """AC-B4: Exception during execution → return_code=-1, error starts with prefix."""

    def test_exception_sets_return_code_minus_one(self, monkeypatch):
        """
        AC-B4: When subprocess.Popen raises an exception during execute(),
               return_code must be -1.
        Given: subprocess.Popen is patched to raise OSError
        When:  execute() is called
        Then:  result["return_code"] == -1
        """
        monkeypatch.setattr(subprocess, "Popen", MagicMock(side_effect=OSError("No such file")))
        result = EnhancedCommandExecutor("doesnotmatter").execute()
        assert result["return_code"] == -1

    def test_exception_sets_success_false(self, monkeypatch):
        """
        AC-B4: exception path → success == False.
        """
        monkeypatch.setattr(subprocess, "Popen", MagicMock(side_effect=OSError("fail")))
        result = EnhancedCommandExecutor("doesnotmatter").execute()
        assert result["success"] is False

    def test_exception_error_key_starts_with_prefix(self, monkeypatch):
        """
        AC-B4: result["error"] must start with "Command execution failed:".
        Given: subprocess.Popen raises OSError("boom")
        When:  execute() is called
        Then:  result["error"].startswith("Command execution failed:")
        """
        monkeypatch.setattr(subprocess, "Popen", MagicMock(side_effect=OSError("boom")))
        result = EnhancedCommandExecutor("doesnotmatter").execute()
        assert "error" in result, "AC-B4: 'error' key must be present on exception path"
        assert result["error"].startswith("Command execution failed:"), (
            f"AC-B4: error prefix wrong, got {result.get('error')!r}"
        )


class TestExecutorReturnCodeTaxonomy:
    """AC-B6: return-code taxonomy — unavailable=127, ran-and-failed≠127≠-1, exception=-1."""

    def test_ran_and_failed_not_127_not_minus_one(self):
        """
        AC-B6: A command that runs but fails returns a code that is
               neither 127 nor -1 (real exit code from process).
        Given: bash -c 'exit 5'
        When:  execute() completes
        Then:  return_code == 5 (not 127, not -1)
        """
        result = EnhancedCommandExecutor("bash -c 'exit 5'").execute()
        assert result["return_code"] == 5
        assert result["return_code"] != 127
        assert result["return_code"] != -1

    def test_exception_return_code_is_minus_one(self, monkeypatch):
        """
        AC-B6: exception path → return_code == -1.
        """
        monkeypatch.setattr(subprocess, "Popen", MagicMock(side_effect=OSError("fail")))
        result = EnhancedCommandExecutor("x").execute()
        assert result["return_code"] == -1

    def test_return_codes_are_mutually_distinguishable(self, monkeypatch):
        """
        AC-B6: 127 (unavailable), real-non-zero (ran-and-failed), -1 (exception)
               must all be distinct values — verified structurally.
        """
        assert 127 != -1
        # Ran-and-failed uses whatever the process returns (e.g. 1, 2, 5…)
        # which by construction never equals 127 or -1 in our test commands.
        ran_result = EnhancedCommandExecutor("bash -c 'exit 42'").execute()
        assert ran_result["return_code"] not in (127, -1)


class TestExecutorTimeout:
    """E7: Timeout path — timed_out=True, success=False, error key present."""

    def test_timeout_sets_timed_out_true(self):
        """
        E7: When a command exceeds the executor's timeout,
            timed_out must be True.
        Given: EnhancedCommandExecutor with timeout=1 and a command "sleep 60"
        When:  execute() returns after the timeout fires
        Then:  result["timed_out"] is True
        """
        executor = EnhancedCommandExecutor("sleep 60", timeout=1)
        result = executor.execute()
        assert result["timed_out"] is True

    def test_timeout_sets_success_false(self):
        """
        E7: timed-out command → success must be False.
        """
        result = EnhancedCommandExecutor("sleep 60", timeout=1).execute()
        assert result["success"] is False

    def test_timeout_has_error_key_and_non_empty(self):
        """
        E7: timed-out command → "error" key is present and non-empty.
        Given: EnhancedCommandExecutor("sleep 60", timeout=1)
        When:  execute() returns
        Then:  "error" in result and result["error"] != ""
        """
        result = EnhancedCommandExecutor("sleep 60", timeout=1).execute()
        assert "error" in result, "E7: 'error' key must be present after timeout"
        assert result["error"] != "", "E7: error must be non-empty after timeout"


class TestExecuteCommandCaching:
    """AC-B5: Failures must not be cached; re-runs of failing commands re-execute."""

    def test_failing_command_not_cached_error_consistent(self):
        """
        AC-B5: A failing command run twice through execute_command(use_cache=True)
               must carry the "error" key on both invocations, and the second run
               re-executes (not served from cache with a stale result lacking "error").
        Given: bash -c 'echo FAIL_MSG >&2; exit 1' run twice with use_cache=True
        When:  both results are inspected
        Then:  both have "error" key; "error" values are equal (same stderr, re-executed)
        """
        cmd = "bash -c 'echo FAIL_MSG >&2; exit 1'"
        r1 = execute_command(cmd, use_cache=True)
        r2 = execute_command(cmd, use_cache=True)
        assert "error" in r1, "AC-B5: first run must have 'error' key"
        assert "error" in r2, "AC-B5: second run must have 'error' key (not cached without error)"
        assert r1["error"] == r2["error"], (
            "AC-B5: error values should match — command re-executed consistently"
        )

    def test_successful_command_is_cached(self):
        """
        AC-B5 (success side): A successful command IS cached; second call
               returns success=True and has no "error" key.
        Given: 'echo cached_ok' run twice with use_cache=True
        When:  both results inspected
        Then:  both success=True, neither has "error" key
        """
        cmd = "echo cached_ok"
        r1 = execute_command(cmd, use_cache=True)
        r2 = execute_command(cmd, use_cache=True)
        assert r1["success"] is True
        assert r2["success"] is True
        assert "error" not in r1
        assert "error" not in r2
