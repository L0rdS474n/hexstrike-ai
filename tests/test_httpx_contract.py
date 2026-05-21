"""
test_httpx_contract.py -- Contract tests for D3 (httpx_probe MCP + server).

Covers AC-D1 through AC-D5 and edge case E8.

Strategy:
  - MCP-layer tests inspect the Python function object (signature introspection)
    and verify the data dict constructed by the function via a monkeypatched
    hexstrike_client.safe_post.  No real HTTP connection is made.
  - Server-layer tests use the Flask test client (from conftest) to POST
    directly to /api/tools/httpx, monkeypatching execute_command so no
    real httpx binary is invoked.

All tests are RED until:
  - PR-1 removes the dead first definition (AC-D1)
  - PR-1 rewrites the surviving definition to the canonical 10-param signature
    (AC-D2 / AC-D3)
  - PR-1 adds "ports" handling to the server handler (AC-D4)
"""

import sys
import os
import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import hexstrike_server as hs

# ---------------------------------------------------------------------------
# Contract fixture tables (verbatim from spec CONTRACT FIXTURE TABLES)
# ---------------------------------------------------------------------------

SERVER_HTTPX_READABLE_KEYS = {
    "target", "targets",  # targets = legacy alias
    "probe", "tech_detect", "status_code", "content_length",
    "title", "web_server", "ports", "threads", "additional_args",
}
MCP_HTTPX_EXPECTED_DATA_KEYS = {
    "target", "probe", "tech_detect", "status_code", "content_length",
    "title", "web_server", "ports", "threads", "additional_args",
}


# ---------------------------------------------------------------------------
# Helpers for server-layer tests
# ---------------------------------------------------------------------------

FAKE_EXECUTOR_RESULT = {
    "stdout": "http://example.com [200]",
    "stderr": "",
    "return_code": 0,
    "success": True,
    "timed_out": False,
    "partial_results": False,
    "execution_time": 0.1,
    "timestamp": "2026-01-01T00:00:00",
}


# ---------------------------------------------------------------------------
# AC-D1: exactly ONE httpx_probe definition in hexstrike_mcp.py
# ---------------------------------------------------------------------------

class TestHttpxMcpSingleDefinition:
    """AC-D1: Only one httpx_probe definition must survive after PR-1."""

    def test_exactly_one_httpx_probe_definition(self):
        """
        AC-D1: After PR-1, hexstrike_mcp.py has exactly ONE def httpx_probe.
        Given: the source file hexstrike_mcp.py is read
        When:  occurrences of 'def httpx_probe' are counted
        Then:  the count equals 1

        NOTE: this test is RED now because the file currently has 2 definitions.
        """
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()
        count = source.count("def httpx_probe")
        assert count == 1, (
            "AC-D1: Expected exactly 1 'def httpx_probe' in hexstrike_mcp.py, "
            "found %d" % count
        )


# ---------------------------------------------------------------------------
# AC-D2: canonical 10-param signature of the surviving httpx_probe
# ---------------------------------------------------------------------------

class TestHttpxMcpSignature:
    """AC-D2: The surviving httpx_probe must have the exact canonical signature."""

    def _get_last_httpx_probe_sig(self):
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()
        idx = source.rfind("def httpx_probe")
        assert idx != -1
        sig_end = source.find("):", idx)
        assert sig_end != -1
        return source[idx:sig_end + 2]

    def test_signature_has_all_required_params(self):
        """
        AC-D2: All 10 canonical parameter names must appear in the last definition.
        Given: the last def httpx_probe signature in hexstrike_mcp.py
        When:  expected parameter names are checked
        Then:  all 10 are present
        """
        sig = self._get_last_httpx_probe_sig()
        expected_params = [
            "target", "probe", "tech_detect", "status_code", "content_length",
            "title", "web_server", "ports", "threads", "additional_args",
        ]
        for param in expected_params:
            assert param in sig, (
                "AC-D2: param '%s' missing from httpx_probe signature" % param
            )

    def test_signature_has_no_legacy_params(self):
        """
        AC-D2: The surviving definition must NOT contain legacy params
               targets, target_file, methods, output_file.
        Given: the last def httpx_probe signature
        When:  forbidden parameter names are checked
        Then:  none of them appear
        """
        sig = self._get_last_httpx_probe_sig()
        forbidden_params = ["targets", "target_file", "methods", "output_file"]
        for param in forbidden_params:
            assert param not in sig, (
                "AC-D2: forbidden param '%s' found in httpx_probe signature" % param
            )

    def test_signature_has_exactly_10_params(self):
        """
        AC-D2: Exactly 10 parameters total.
        Given: the last def httpx_probe signature
        When:  parameter names are counted
        Then:  count == 10
        """
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()
        idx = source.rfind("def httpx_probe")
        sig_end = source.find("):", idx)
        sig_line = source[idx:sig_end + 2]
        open_paren = sig_line.index("(")
        params_str = sig_line[open_paren + 1:sig_end - idx]
        params = [p.strip() for p in params_str.split(",") if p.strip()]
        assert len(params) == 10, (
            "AC-D2: expected 10 params, found %d: %s" % (len(params), params)
        )


# ---------------------------------------------------------------------------
# AC-D3: data dict keys sent to server by the MCP httpx_probe function
# ---------------------------------------------------------------------------

class TestHttpxMcpDataDict:
    """AC-D3: The data dict body sent to safe_post must match MCP_HTTPX_EXPECTED_DATA_KEYS."""

    def test_data_dict_keys_match_contract(self):
        """
        AC-D3: The data dict in the surviving httpx_probe body must have
               exactly the keys in MCP_HTTPX_EXPECTED_DATA_KEYS.
        Given: the source of the last httpx_probe body is parsed
        When:  the dict literal following 'data = {' is inspected
        Then:  each expected key appears, no forbidden keys exist
        """
        mcp_path = os.path.join(PROJECT_ROOT, "hexstrike_mcp.py")
        with open(mcp_path, "r") as f:
            source = f.read()

        def_idx = source.rfind("def httpx_probe")
        data_idx = source.find("data = {", def_idx)
        assert data_idx != -1, "Could not find 'data = {' in surviving httpx_probe"
        data_end = source.find("}", data_idx)
        data_fragment = source[data_idx:data_end + 1]

        for key in MCP_HTTPX_EXPECTED_DATA_KEYS:
            assert ('"%s"' % key) in data_fragment or ("'%s'" % key) in data_fragment, (
                "AC-D3: key '%s' missing from httpx_probe data dict" % key
            )

        forbidden = {"targets", "target_file", "methods", "output_file"}
        for key in forbidden:
            assert ('"%s"' % key) not in data_fragment and ("'%s'" % key) not in data_fragment, (
                "AC-D3: forbidden key '%s' found in httpx_probe data dict" % key
            )


# ---------------------------------------------------------------------------
# AC-D4: Server /api/tools/httpx with ports parameter
# ---------------------------------------------------------------------------

class TestServerHttpxPortsParam:
    """AC-D4: Server handler must include -ports when ports is non-empty."""

    def test_ports_nonempty_adds_ports_flag(self, client, monkeypatch):
        """
        AC-D4: POST /api/tools/httpx with ports="80,443"
               -> built command contains "-ports 80,443".
        Given: execute_command is monkeypatched to capture the command string
        When:  POST /api/tools/httpx with {target: "example.com", ports: "80,443"}
        Then:  the captured command contains "-ports 80,443"
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/httpx",
            json={"target": "example.com", "ports": "80,443"},
        )
        assert resp.status_code == 200
        assert "command" in captured, "execute_command was not called"
        assert "-ports 80,443" in captured["command"], (
            "AC-D4: '-ports 80,443' not in command: %r" % captured["command"]
        )

    def test_ports_empty_omits_ports_flag(self, client, monkeypatch):
        """
        AC-D4: POST with ports="" -> command must NOT contain "-ports".
        Given: execute_command is monkeypatched
        When:  POST /api/tools/httpx with {target: "example.com", ports: ""}
        Then:  captured command does not contain "-ports"
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/httpx",
            json={"target": "example.com", "ports": ""},
        )
        assert resp.status_code == 200
        assert "-ports" not in captured.get("command", ""), (
            "AC-D4: '-ports' should be absent when ports='', got: %r" % captured.get("command")
        )

    def test_ports_absent_omits_ports_flag(self, client, monkeypatch):
        """
        AC-D4 (no-ports key): POST without 'ports' key -> no "-ports" in command.
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/httpx",
            json={"target": "example.com"},
        )
        assert resp.status_code == 200
        assert "-ports" not in captured.get("command", "")


# ---------------------------------------------------------------------------
# AC-D5 + E8: Legacy "targets" alias and target-wins-over-targets
# ---------------------------------------------------------------------------

class TestServerHttpxTargetAlias:
    """AC-D5: Legacy targets key resolves correctly; E8: target wins when both set."""

    def test_legacy_targets_key_resolves(self, client, monkeypatch):
        """
        AC-D5: POST with only "targets" (no "target") -> server resolves it correctly,
               returns 200, execute_command is called with the target in the command.
        Given: execute_command is monkeypatched
        When:  POST /api/tools/httpx with {targets: "legacy.example.com"}
        Then:  status 200, command contains "legacy.example.com"
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/httpx",
            json={"targets": "legacy.example.com"},
        )
        assert resp.status_code == 200
        assert "command" in captured
        assert "legacy.example.com" in captured["command"], (
            "AC-D5: legacy target not in command: %r" % captured["command"]
        )

    def test_target_wins_when_both_set(self, client, monkeypatch):
        """
        E8: When both "target" and "targets" are in the request body,
            "target" value wins.
        Given: POST with target="winner.com" and targets="loser.com"
        When:  execute_command is called
        Then:  command contains "winner.com" and NOT "loser.com"
        """
        captured = {}

        def mock_exec(command, use_cache=True):
            captured["command"] = command
            return dict(FAKE_EXECUTOR_RESULT)

        monkeypatch.setattr(hs, "execute_command", mock_exec)

        resp = client.post(
            "/api/tools/httpx",
            json={"target": "winner.com", "targets": "loser.com"},
        )
        assert resp.status_code == 200
        assert "winner.com" in captured.get("command", ""), (
            "E8: 'winner.com' not in command: %r" % captured.get("command")
        )
        assert "loser.com" not in captured.get("command", ""), (
            "E8: 'loser.com' should not appear when target wins"
        )

    def test_missing_target_returns_400(self, client):
        """
        Validation: POST without any target -> 400 Bad Request.
        Given: no "target" and no "targets" in request body
        When:  POST /api/tools/httpx
        Then:  status 400 (existing behavior must be preserved)
        """
        resp = client.post("/api/tools/httpx", json={})
        assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Server reads all keys in SERVER_HTTPX_READABLE_KEYS
# ---------------------------------------------------------------------------

class TestServerHttpxContractKeys:
    """Verify the server handler reads every key in the contract fixture table."""

    def test_server_reads_all_contract_keys(self):
        """
        Given: SERVER_HTTPX_READABLE_KEYS fixture table
        When:  the source of the /api/tools/httpx handler is inspected
        Then:  each key appears in a params.get() call in the handler body
        """
        server_path = os.path.join(PROJECT_ROOT, "hexstrike_server.py")
        with open(server_path, "r") as f:
            source = f.read()

        handler_start = source.find('@app.route("/api/tools/httpx"')
        assert handler_start != -1
        handler_fragment = source[handler_start:handler_start + 3000]

        # "targets" is the legacy alias; verified via AC-D5 runtime test above
        keys_to_check = SERVER_HTTPX_READABLE_KEYS - {"targets"}
        for key in keys_to_check:
            assert ('"%s"' % key) in handler_fragment or ("'%s'" % key) in handler_fragment, (
                "Server /api/tools/httpx handler does not read key '%s'" % key
            )
