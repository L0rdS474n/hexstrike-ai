"""
test_tool_availability_gating.py -- Tests for PR-3 (tool availability gating).

Covers AC-C1, AC-C2, AC-C3, AC-C4, AC-C8.

Strategy:
  - For each gated handler under test, tool_resolver.is_available is
    monkeypatched to deterministically return True or False.
  - execute_command is also monkeypatched to a sentinel so we can assert
    it was called (AC-C2) or never called (AC-C1).
  - AC-C4 is a static grep test: no shutil.which or os.path.exists in
    handler bodies.
  - AC-C8 tests via the Flask test client that the MCP-level contract
    (success=False, non-empty error) is satisfied end-to-end.

Tests are RED before PR-3 because no gating exists yet.
"""

import sys
import os
import pytest
from unittest.mock import MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import hexstrike_server as hs

EXPECTED_UNAVAIL_KEYS = {
    "success", "error", "stdout", "stderr",
    "return_code", "partial_results", "timestamp",
}

FAKE_SUCCESS_RESULT = {
    "stdout": "scan output",
    "stderr": "",
    "return_code": 0,
    "success": True,
    "timed_out": False,
    "partial_results": False,
    "execution_time": 0.1,
    "timestamp": "2026-01-01T00:00:00",
}

# Minimal valid payloads for gated handlers (must pass input validation).
GATED_HANDLER_PAYLOADS = [
    ("/api/tools/httpx",    {"target": "example.com"},                            "httpx"),
    ("/api/tools/arjun",    {"url": "http://example.com/api"},                    "arjun"),
    ("/api/tools/nmap",     {"target": "192.168.1.1"},                            "nmap"),
    ("/api/tools/gobuster", {"url": "http://example.com",
                             "wordlist": "/usr/share/wordlists/common.txt"},      "gobuster"),
    ("/api/tools/sqlmap",   {"url": "http://example.com/?id=1"},                  "sqlmap"),
    ("/api/tools/nuclei",   {"target": "example.com"},                            "nuclei"),
]

# Routes against which AC-C4 (static grep) is enforced.
GATED_ROUTES = [
    '/api/tools/httpx',
    '/api/tools/arjun',
    '/api/tools/nmap',
    '/api/tools/gobuster',
    '/api/tools/sqlmap',
    '/api/tools/nuclei',
]


class TestGatingUnavailableReturnsCanonicalEnvelope:
    """
    AC-C1: When a gated handler's tool is unavailable, it must return the
           canonical unavailable envelope AND must NOT call execute_command.
    """

    @pytest.mark.parametrize("endpoint,payload,tool_name", GATED_HANDLER_PAYLOADS)
    def test_unavailable_tool_returns_success_false(
        self, client, monkeypatch, endpoint, payload, tool_name
    ):
        """
        AC-C1: unavailable tool -> success=False in response body.
        Given: tool_resolver.is_available is patched to return False for all tools
               AND execute_command is patched to a sentinel
        When:  POST endpoint with valid payload
        Then:  response body contains success=False
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        execute_sentinel = MagicMock(return_value=dict(FAKE_SUCCESS_RESULT))
        monkeypatch.setattr(hs, "execute_command", execute_sentinel)

        resp = client.post(endpoint, json=payload)
        if resp.status_code == 404:
            pytest.skip("Handler %s not yet implemented" % endpoint)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["success"] is False, (
            "AC-C1: %s should return success=False when tool unavailable" % endpoint
        )

    @pytest.mark.parametrize("endpoint,payload,tool_name", GATED_HANDLER_PAYLOADS)
    def test_unavailable_tool_execute_command_not_called(
        self, client, monkeypatch, endpoint, payload, tool_name
    ):
        """
        AC-C1: unavailable tool -> execute_command must NOT be called.
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        execute_sentinel = MagicMock(return_value=dict(FAKE_SUCCESS_RESULT))
        monkeypatch.setattr(hs, "execute_command", execute_sentinel)

        resp = client.post(endpoint, json=payload)
        if resp.status_code == 404:
            pytest.skip("Handler %s not yet implemented" % endpoint)
        assert execute_sentinel.call_count == 0, (
            "AC-C1: execute_command must not be called when tool is unavailable"
        )

    @pytest.mark.parametrize("endpoint,payload,tool_name", GATED_HANDLER_PAYLOADS)
    def test_unavailable_tool_response_has_canonical_keys(
        self, client, monkeypatch, endpoint, payload, tool_name
    ):
        """
        AC-C1: unavailable tool response body must have exactly the 7 canonical keys.
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        monkeypatch.setattr(hs, "execute_command", MagicMock(return_value=dict(FAKE_SUCCESS_RESULT)))

        resp = client.post(endpoint, json=payload)
        if resp.status_code == 404:
            pytest.skip("Handler %s not yet implemented" % endpoint)
        body = resp.get_json()
        assert set(body.keys()) == EXPECTED_UNAVAIL_KEYS, (
            "AC-C1: %s unavailable body keys wrong: %s" % (endpoint, set(body.keys()))
        )

    @pytest.mark.parametrize("endpoint,payload,tool_name", GATED_HANDLER_PAYLOADS)
    def test_unavailable_tool_error_is_non_empty(
        self, client, monkeypatch, endpoint, payload, tool_name
    ):
        """
        AC-C1 + AC-C8: unavailable tool -> non-empty error field.
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        monkeypatch.setattr(hs, "execute_command", MagicMock(return_value=dict(FAKE_SUCCESS_RESULT)))

        resp = client.post(endpoint, json=payload)
        if resp.status_code == 404:
            pytest.skip("Handler %s not yet implemented" % endpoint)
        body = resp.get_json()
        assert body.get("error"), (
            "AC-C1/C8: error field must be non-empty when tool unavailable"
        )

    @pytest.mark.parametrize("endpoint,payload,tool_name", GATED_HANDLER_PAYLOADS)
    def test_unavailable_tool_return_code_127(
        self, client, monkeypatch, endpoint, payload, tool_name
    ):
        """
        AC-C1: unavailable envelope must have return_code=127.
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        monkeypatch.setattr(hs, "execute_command", MagicMock(return_value=dict(FAKE_SUCCESS_RESULT)))

        resp = client.post(endpoint, json=payload)
        if resp.status_code == 404:
            pytest.skip("Handler %s not yet implemented" % endpoint)
        body = resp.get_json()
        assert body.get("return_code") == 127, (
            "AC-C1: return_code must be 127 for unavailable tool, got %r" % body.get("return_code")
        )


class TestGatingAvailableCallsExecuteOnce:
    """
    AC-C2: When a gated handler's tool IS available, execute_command is called
           exactly once.
    """

    @pytest.mark.parametrize("endpoint,payload,tool_name", GATED_HANDLER_PAYLOADS)
    def test_available_tool_execute_command_called_once(
        self, client, monkeypatch, endpoint, payload, tool_name
    ):
        """
        AC-C2: available tool -> execute_command called exactly once.
        Given: is_available -> True, execute_command is a counting sentinel
        When:  POST endpoint with valid payload
        Then:  execute_command.call_count == 1
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: True)
        execute_sentinel = MagicMock(return_value=dict(FAKE_SUCCESS_RESULT))
        monkeypatch.setattr(hs, "execute_command", execute_sentinel)

        resp = client.post(endpoint, json=payload)
        if resp.status_code == 404:
            pytest.skip("Handler %s not yet implemented" % endpoint)
        assert resp.status_code != 500, (
            "AC-C2: handler crashed unexpectedly: %s" % resp.data
        )
        assert execute_sentinel.call_count == 1, (
            "AC-C2: execute_command must be called exactly once when tool available, "
            "got %d calls" % execute_sentinel.call_count
        )


class TestGatingFiresAfterInputValidation:
    """
    AC-C3: Gating fires AFTER input validation. A request missing a required
           param must still return 400, not the unavailable envelope.
    """

    def test_httpx_missing_target_returns_400_not_unavailable(self, client, monkeypatch):
        """
        AC-C3: POST /api/tools/httpx without 'target' -> 400, not unavailable 200.
        Given: is_available -> False (gating would fire if reached)
        When:  POST /api/tools/httpx with empty body
        Then:  status 400
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        resp = client.post("/api/tools/httpx", json={})
        assert resp.status_code == 400, (
            "AC-C3: missing required param should return 400, not 200 (gating must be after validation)"
        )

    def test_arjun_missing_url_returns_400_not_unavailable(self, client, monkeypatch):
        """
        AC-C3: POST /api/tools/arjun without 'url' -> 400, not unavailable 200.
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        resp = client.post("/api/tools/arjun", json={})
        assert resp.status_code == 400, (
            "AC-C3: missing url should return 400 before gating fires"
        )

    def test_nmap_missing_target_returns_400_not_unavailable(self, client, monkeypatch):
        """
        AC-C3: POST /api/tools/nmap without 'target' -> 400 before gating.
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        resp = client.post("/api/tools/nmap", json={})
        if resp.status_code == 404:
            pytest.skip("nmap handler not yet implemented")
        assert resp.status_code == 400, (
            "AC-C3: missing nmap target should return 400 before gating fires"
        )


class TestGatingUsesToolResolver:
    """
    AC-C4: Static test that handler bodies use tool_resolver.is_available()
           exclusively -- no shutil.which or os.path.exists in handler code.
    """

    def test_handler_bodies_no_shutil_which(self):
        """
        AC-C4: No gated handler body calls shutil.which() directly.
        Given: hexstrike_server.py source is read
        When:  each gated route handler body is extracted
        Then:  'shutil.which' does not appear in any handler body
        """
        server_path = os.path.join(PROJECT_ROOT, "hexstrike_server.py")
        with open(server_path, "r") as f:
            source = f.read()

        for route in GATED_ROUTES:
            route_key = '@app.route("%s"' % route
            route_start = source.find(route_key)
            if route_start == -1:
                continue
            next_route = source.find("@app.route(", route_start + 1)
            handler_body = source[route_start:next_route] if next_route != -1 else source[route_start:]

            assert "shutil.which" not in handler_body, (
                "AC-C4: handler for %s uses shutil.which directly; "
                "must use tool_resolver.is_available() instead" % route
            )

    def test_handler_bodies_no_os_path_exists_for_binary_check(self):
        """
        AC-C4: No gated handler body calls os.path.exists() for binary check.
        """
        server_path = os.path.join(PROJECT_ROOT, "hexstrike_server.py")
        with open(server_path, "r") as f:
            source = f.read()

        for route in GATED_ROUTES:
            route_key = '@app.route("%s"' % route
            route_start = source.find(route_key)
            if route_start == -1:
                continue
            next_route = source.find("@app.route(", route_start + 1)
            handler_body = source[route_start:next_route] if next_route != -1 else source[route_start:]

            assert "os.path.exists" not in handler_body, (
                "AC-C4: handler for %s uses os.path.exists for tool check; "
                "must use tool_resolver.is_available() instead" % route
            )


class TestGatingEndToEndEnvelope:
    """
    AC-C8: End-to-end: MCP client receives success=False + non-empty error
           for an unavailable tool.
    """

    def test_httpx_unavailable_end_to_end_envelope(self, client, monkeypatch):
        """
        AC-C8: End-to-end envelope correctness for /api/tools/httpx.
        Given: tool_resolver.is_available patched to False
        When:  POST /api/tools/httpx with a valid target
        Then:  success=False, non-empty error, no timed_out, no execution_time,
               return_code=127
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        monkeypatch.setattr(hs, "execute_command", MagicMock(return_value=dict(FAKE_SUCCESS_RESULT)))

        resp = client.post("/api/tools/httpx", json={"target": "example.com"})
        assert resp.status_code == 200
        body = resp.get_json()

        assert body["success"] is False
        assert body["error"], "AC-C8: error must be non-empty"
        assert body["return_code"] == 127
        assert "timed_out" not in body, "AC-C8: timed_out must be absent from unavailable envelope"
        assert "execution_time" not in body, "AC-C8: execution_time must be absent"

    def test_arjun_unavailable_end_to_end_envelope(self, client, monkeypatch):
        """
        AC-C8: Same end-to-end check for /api/tools/arjun.
        """
        monkeypatch.setattr(hs.tool_resolver, "is_available", lambda *a, **kw: False)
        monkeypatch.setattr(hs, "execute_command", MagicMock(return_value=dict(FAKE_SUCCESS_RESULT)))

        resp = client.post("/api/tools/arjun", json={"url": "http://example.com/api"})
        assert resp.status_code == 200
        body = resp.get_json()

        assert body["success"] is False
        assert body["error"]
        assert body["return_code"] == 127
        assert "timed_out" not in body
        assert "execution_time" not in body
