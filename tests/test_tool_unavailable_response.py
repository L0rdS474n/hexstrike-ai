"""
test_tool_unavailable_response.py — Tests for D1 (canonical unavailable envelope).

Covers AC-A1, AC-A2, AC-A3, and edge case E1 (networkminer empty candidates).

All tests are RED before PR-1 introduces tool_unavailable_response().

Given/When/Then structure is documented inline per AC reference.
"""

import sys
import os
import pytest
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import hexstrike_server as hs

# ---------------------------------------------------------------------------
# Helper — AC-A1 / AC-A2: exact 7-key set
# ---------------------------------------------------------------------------

EXPECTED_KEYS = {"success", "error", "stdout", "stderr", "return_code", "partial_results", "timestamp"}
FORBIDDEN_KEYS = {"timed_out", "execution_time"}


class TestToolUnavailableResponseHelper:
    """
    Tests for the tool_unavailable_response() helper function (D1).

    These tests will FAIL until tool_unavailable_response is added to
    hexstrike_server.py (PR-1 red phase).
    """

    # AC-A1 -----------------------------------------------------------------

    def test_returns_two_tuple(self):
        """
        Given: tool_unavailable_response is called with tool name "ghidra"
        When:  the function executes
        Then:  the return value is a 2-tuple (body_dict, status_code)
        """
        result = hs.tool_unavailable_response("ghidra")
        assert isinstance(result, tuple), "Must return a tuple"
        assert len(result) == 2, "Tuple must have exactly 2 elements"

    def test_status_code_is_200(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  the response tuple is inspected
        Then:  element[1] equals 200
        """
        _, status = hs.tool_unavailable_response("ghidra")
        assert status == 200

    def test_body_success_is_false(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  the body dict is inspected
        Then:  body["success"] is False (not falsy — strict False)
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert body["success"] is False

    def test_body_error_message_contains_tool_name(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  the body["error"] field is inspected
        Then:  it equals exactly "Tool 'ghidra' is not available on this system"
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert body["error"] == "Tool 'ghidra' is not available on this system"

    def test_body_stdout_is_empty_string(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  body["stdout"] is inspected
        Then:  it is an empty string (not None, not absent)
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert body["stdout"] == ""

    def test_body_stderr_contains_tool_name(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  body["stderr"] is inspected
        Then:  it contains the string "ghidra"
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert "ghidra" in body["stderr"]

    def test_body_stderr_contains_ToolResolver(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  body["stderr"] is inspected
        Then:  it contains the string "ToolResolver"
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert "ToolResolver" in body["stderr"]

    def test_body_return_code_is_127(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  body["return_code"] is inspected
        Then:  it equals 127 (POSIX "command not found")
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert body["return_code"] == 127

    def test_body_partial_results_is_false(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  body["partial_results"] is inspected
        Then:  it is False
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert body["partial_results"] is False

    def test_body_timestamp_is_iso8601(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  body["timestamp"] is inspected
        Then:  it parses successfully with datetime.fromisoformat
               (exact value is not asserted — only parseability)
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        ts = body["timestamp"]
        # Will raise ValueError if not valid ISO-8601 — that is the assertion.
        datetime.fromisoformat(ts)

    # AC-A2 -----------------------------------------------------------------

    def test_body_has_exactly_7_keys(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  the body dict keys are inspected
        Then:  exactly the 7 keys {success, error, stdout, stderr,
               return_code, partial_results, timestamp} are present
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert set(body.keys()) == EXPECTED_KEYS

    def test_body_has_no_timed_out_key(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  the body dict is inspected
        Then:  the key "timed_out" is absent
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert "timed_out" not in body

    def test_body_has_no_execution_time_key(self):
        """
        Given: tool_unavailable_response("ghidra") is called
        When:  the body dict is inspected
        Then:  the key "execution_time" is absent
        """
        body, _ = hs.tool_unavailable_response("ghidra")
        assert "execution_time" not in body

    # AC-A3 -----------------------------------------------------------------

    def test_different_tool_names_produce_different_errors(self):
        """
        Given: tool_unavailable_response is called twice with different tool names
        When:  the error fields are compared
        Then:  each error message contains its respective tool name and they differ
        """
        body_a, _ = hs.tool_unavailable_response("nmap")
        body_b, _ = hs.tool_unavailable_response("sqlmap")
        assert "nmap" in body_a["error"]
        assert "sqlmap" in body_b["error"]
        assert body_a["error"] != body_b["error"]

    def test_different_tool_names_produce_different_stderr(self):
        """
        Given: tool_unavailable_response called with "nmap" then "sqlmap"
        When:  the stderr fields are compared
        Then:  each stderr contains its respective tool name and they differ
        """
        body_a, _ = hs.tool_unavailable_response("nmap")
        body_b, _ = hs.tool_unavailable_response("sqlmap")
        assert "nmap" in body_a["stderr"]
        assert "sqlmap" in body_b["stderr"]
        assert body_a["stderr"] != body_b["stderr"]

    def test_bodies_differ_only_in_tool_name_fields_and_timestamp(self):
        """
        Given: tool_unavailable_response("toolA") and tool_unavailable_response("toolB")
        When:  all non-tool-specific, non-timestamp fields are compared
        Then:  success, stdout, return_code, partial_results are identical
               between both calls
        """
        body_a, _ = hs.tool_unavailable_response("toolA")
        body_b, _ = hs.tool_unavailable_response("toolB")
        for field in ("success", "stdout", "return_code", "partial_results"):
            assert body_a[field] == body_b[field], (
                f"Field '{field}' should be identical for all unavailable tools"
            )

    # Edge case E1 ----------------------------------------------------------

    def test_networkminer_empty_candidates_is_unavailable(self):
        """
        E1: networkminer has _CANDIDATES entry == [] (empty list).
        Given: ToolResolver._CANDIDATES["networkminer"] is []
        When:  tool_resolver.is_available("networkminer") is called
        Then:  it returns False (no candidates → always unavailable)
        """
        # Verify the fixture fact stated in the spec first.
        assert hs.ToolResolver._CANDIDATES["networkminer"] == [], (
            "networkminer must have an empty candidate list per spec"
        )
        assert hs.tool_resolver.is_available("networkminer") is False

    def test_tool_unavailable_response_for_networkminer(self):
        """
        E1 continuation: tool_unavailable_response("networkminer") should produce
        a valid canonical envelope even for the empty-candidates case.

        Given: networkminer is always unavailable (empty candidates)
        When:  tool_unavailable_response("networkminer") is called
        Then:  the response satisfies AC-A1 + AC-A2
        """
        body, status = hs.tool_unavailable_response("networkminer")
        assert status == 200
        assert set(body.keys()) == EXPECTED_KEYS
        assert body["success"] is False
        assert "networkminer" in body["error"]
        assert "networkminer" in body["stderr"]
        assert body["return_code"] == 127
        datetime.fromisoformat(body["timestamp"])
