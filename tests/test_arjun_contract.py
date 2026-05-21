"""
test_arjun_contract.py -- Contract tests for D4 (arjun_scan MCP + server).

Covers AC-E1 through AC-E3, E10, E11.

Strategy:
  - MCP-layer tests inspect hexstrike_mcp.py source (signature and data dict)
    without importing the module (avoids FastMCP + server bootstrap cost).
  - Server-layer tests use the Flask test client with execute_command
    monkeypatched so no real arjun binary is invoked.

All tests are RED until PR-1 rewrites arjun_scan to the canonical 7-param
signature and fixes the data dict shadowing bug.
"""

import sys
import os
import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import hexstrike_server as hs

# ---------------------------------------------------------------------------
# Contract fixture tables (verbatim from spec)
# ---------------------------------------------------------------------------

SERVER_ARJUN_READABLE_KEYS = {
    "url", "method", "wordlist", "delay", "threads", "stable", "additional_args",
}
MCP_ARJUN_EXPECTED_DATA_KEYS = {
    "url", "method", "wordlist", "delay", "threads", "stable", "additional_args",
}

# Keys that MUST NOT appear after PR-1
MCP_ARJUN_FORBIDDEN_PARAMS = {"data", "headers", "timeout", "output_file"}

FAKE_EXECUTOR_RESULT = {
    "stdout": "Found params: id, page",
    "stderr": "",
    "return_code": 0,
    "success": True,
    "timed_out": False,
    "partial_results": False,
    "execution_time": 0.1,
    "timestamp": "2026-01-01T00:00:00",
}


# ---------------------------------------------------------------------------
# AC-E1: arjun_scan signature
# ---------------------------------------------------------------------------

class TestArjunMcpSignature:
    """AC-E1: arjun_scan must have the canonical 7-param signature."""

    def _get_arjun_scan_sig(self):
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()
        idx = source.find("def arjun_scan")
        assert idx != -1, "arjun_scan not found in hexstrike_mcp.py"
        sig_end = source.find("):", idx)
        assert sig_end != -1
        return source[idx:sig_end + 2]

    def test_signature_has_all_canonical_params(self):
        """
        AC-E1: All 7 canonical params must be present.
        Given: arjun_scan definition in hexstrike_mcp.py
        When:  the signature is inspected
        Then:  url, method, wordlist, delay, threads, stable, additional_args all present
        """
        sig = self._get_arjun_scan_sig()
        expected = ["url", "method", "wordlist", "delay", "threads", "stable", "additional_args"]
        for param in expected:
            assert param in sig, (
                "AC-E1: param '%s' missing from arjun_scan signature" % param
            )

    def test_signature_has_no_forbidden_params(self):
        """
        AC-E1: Forbidden params (data, headers, timeout, output_file) must NOT appear.
        Given: arjun_scan definition
        When:  the signature is inspected
        Then:  none of the forbidden param names are present
        """
        sig = self._get_arjun_scan_sig()
        for param in MCP_ARJUN_FORBIDDEN_PARAMS:
            assert param not in sig, (
                "AC-E1: forbidden param '%s' found in arjun_scan signature" % param
            )

    def test_signature_has_exactly_7_params(self):
        """
        AC-E1: Exactly 7 parameters.
        Given: arjun_scan signature
        When:  param count is measured
        Then:  count == 7
        """
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()
        idx = source.find("def arjun_scan")
        sig_end = source.find("):", idx)
        sig_line = source[idx:sig_end + 2]
        open_paren = sig_line.index("(")
        params_str = sig_line[open_paren + 1:sig_end - idx]
        params = [p.strip() for p in params_str.split(",") if p.strip()]
        assert len(params) == 7, (
            "AC-E1: expected 7 params, found %d: %s" % (len(params), params)
        )

    def test_url_is_required_param(self):
        """
        AC-E1: 'url' must be a required parameter (no default value).
        Given: arjun_scan signature
        When:  the 'url' parameter declaration is inspected
        Then:  it has no '=' assignment (no default)
        """
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()
        idx = source.find("def arjun_scan")
        sig_end = source.find("):", idx)
        sig_fragment = source[idx:sig_end + 2]
        # url should appear before any '=' to be required; simplest check:
        # url should be the first param and not have a default
        open_paren = sig_fragment.index("(")
        first_param = sig_fragment[open_paren + 1:].split(",")[0].strip()
        # Should be "url: str" with no "="
        assert first_param.startswith("url"), (
            "AC-E1: 'url' should be the first (required) param, got: %r" % first_param
        )
        assert "=" not in first_param, (
            "AC-E1: 'url' must be required (no default), got: %r" % first_param
        )


# ---------------------------------------------------------------------------
# AC-E2: data dict keys
# ---------------------------------------------------------------------------

class TestArjunMcpDataDict:
    """AC-E2: arjun_scan data dict must have exactly MCP_ARJUN_EXPECTED_DATA_KEYS."""

    def test_data_dict_has_all_expected_keys(self):
        """
        AC-E2: data dict keys == {url, method, wordlist, delay, threads, stable, additional_args}.
        Given: arjun_scan function body in hexstrike_mcp.py
        When:  the 'data = {' literal is parsed
        Then:  all 7 expected keys appear
        """
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()

        def_idx = source.find("def arjun_scan")
        data_idx = source.find("data = {", def_idx)
        assert data_idx != -1, "Could not find 'data = {' in arjun_scan body"
        data_end = source.find("}", data_idx)
        data_fragment = source[data_idx:data_end + 1]

        for key in MCP_ARJUN_EXPECTED_DATA_KEYS:
            assert ('"%s"' % key) in data_fragment or ("'%s'" % key) in data_fragment, (
                "AC-E2: key '%s' missing from arjun_scan data dict" % key
            )

    def test_data_dict_has_no_forbidden_keys(self):
        """
        AC-E2: Forbidden keys (data, headers, timeout, output_file) must not be
               in the data dict.
        """
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()

        def_idx = source.find("def arjun_scan")
        data_idx = source.find("data = {", def_idx)
        assert data_idx != -1
        data_end = source.find("}", data_idx)
        data_fragment = source[data_idx:data_end + 1]

        for key in MCP_ARJUN_FORBIDDEN_PARAMS:
            assert ('"%s"' % key) not in data_fragment and ("'%s'" % key) not in data_fragment, (
                "AC-E2: forbidden key '%s' found in arjun_scan data dict" % key
            )


# ---------------------------------------------------------------------------
# AC-E3: no NameError / UnboundLocalError (shadowing bug)
# ---------------------------------------------------------------------------

class TestArjunShadowingBug:
    """
    AC-E3: The current arjun_scan assigns 'data = {...}' after using 'data' as
    a parameter name, creating a shadowing/UnboundLocalError if Python evaluates
    the parameter before the dict literal completes.

    After PR-1, the parameter named 'data' is removed; this test verifies that
    the body runs without error via a server-side integration call.
    """

    def test_arjun_server_endpoint_no_name_error(self, client, monkeypatch):
        """
        AC-E3: POST /api/tools/arjun with valid params completes without
               NameError or UnboundLocalError.
        Given: execute_command is monkeypatched to return a fake success result
        When:  POST /api/tools/arjun with {url: "http://example.com/api"}
        Then:  response status is 200 (not 500), no exception propagated
        """
        def mock_exec(command, use_cache=True):
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/arjun",
            json={"url": "http://example.com/api"},
        )
        assert resp.status_code == 200, (
            "AC-E3: Expected 200, got %d. Body: %s" % (resp.status_code, resp.data)
        )


# ---------------------------------------------------------------------------
# E10 + E11: arjun delay parameter in server command
# ---------------------------------------------------------------------------

class TestArjunDelayFlag:
    """E10/E11: delay=0 and delay=-1 must NOT produce a -d flag."""

    def test_delay_zero_no_dash_d_flag(self, client, monkeypatch):
        """
        E10: delay=0 -> no '-d' flag in arjun command.
        Given: POST /api/tools/arjun with {url: "...", delay: 0}
        When:  execute_command is called
        Then:  command does not contain " -d "
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/arjun",
            json={"url": "http://example.com/api", "delay": 0},
        )
        assert resp.status_code == 200
        cmd = captured.get("command", "")
        assert " -d " not in cmd and not cmd.endswith(" -d"), (
            "E10: delay=0 should produce no -d flag, got: %r" % cmd
        )

    def test_delay_negative_no_dash_d_flag(self, client, monkeypatch):
        """
        E11: delay=-1 -> no '-d' flag in arjun command.
        Given: POST /api/tools/arjun with {url: "...", delay: -1}
        When:  execute_command is called
        Then:  command does not contain " -d "
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/arjun",
            json={"url": "http://example.com/api", "delay": -1},
        )
        assert resp.status_code == 200
        cmd = captured.get("command", "")
        assert " -d " not in cmd and not cmd.endswith(" -d"), (
            "E11: delay=-1 should produce no -d flag, got: %r" % cmd
        )

    def test_delay_positive_adds_dash_d_flag(self, client, monkeypatch):
        """
        Positive case: delay=5 -> command contains '-d 5'.
        Given: POST /api/tools/arjun with {url: "...", delay: 5}
        When:  execute_command is called
        Then:  command contains "-d 5"
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/arjun",
            json={"url": "http://example.com/api", "delay": 5},
        )
        assert resp.status_code == 200
        cmd = captured.get("command", "")
        assert "-d 5" in cmd, (
            "Positive delay=5 should add '-d 5' to command, got: %r" % cmd
        )

    def test_missing_url_returns_400(self, client):
        """
        Validation: POST without url -> 400 Bad Request.
        """
        resp = client.post("/api/tools/arjun", json={})
        assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Server reads all keys in SERVER_ARJUN_READABLE_KEYS
# ---------------------------------------------------------------------------

class TestServerArjunContractKeys:
    """Verify the /api/tools/arjun handler reads every key in the contract table."""

    def test_server_reads_all_arjun_contract_keys(self):
        """
        Given: SERVER_ARJUN_READABLE_KEYS fixture table
        When:  the /api/tools/arjun handler source is inspected
        Then:  each key appears in a params.get() call
        """
        server_path = os.path.join(PROJECT_ROOT, "hexstrike_server.py")
        with open(server_path, "r") as f:
            source = f.read()

        handler_start = source.find('@app.route("/api/tools/arjun"')
        assert handler_start != -1
        handler_fragment = source[handler_start:handler_start + 2000]

        for key in SERVER_ARJUN_READABLE_KEYS:
            assert ('"%s"' % key) in handler_fragment or ("'%s'" % key) in handler_fragment, (
                "Server /api/tools/arjun handler does not read key '%s'" % key
            )
