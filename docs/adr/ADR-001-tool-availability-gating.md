# ADR-001: Tool Availability Gating for Binary-Invoking Route Handlers

## Status

Accepted

## Context

`hexstrike_server.py` exposes roughly 90 HTTP route handlers that invoke an external
binary (nmap, gobuster, httpx, sqlmap, nuclei, and many more) by building a shell
command string and passing it to `execute_command()` or `execute_command_with_recovery()`.

None of these handlers check whether the underlying binary actually exists on the host
before invoking it. When a tool is missing, the command runs through the shell, the shell
emits `command not found`, and the handler returns an envelope whose `return_code` is the
shell's exit status (commonly `127`) but whose `error`/`stderr` content is inconsistent
and not machine-distinguishable from a tool that ran and failed for an unrelated reason.

`ToolResolver` (defined at `hexstrike_server.py` line 3493, instantiated as the
`tool_resolver` singleton) already resolves tool command strings to concrete paths,
probes candidate locations, and exposes `is_available(tool_name)`. It is currently used
by command-resolution logic but is **not** consulted inside the route handlers.

## Decision

Add an inline availability gate to the body of every binary-invoking route handler.
The gate is placed **after input validation** (so malformed requests still return `400`)
and **before** the call to `execute_command()` / `execute_command_with_recovery()`.

The gate uses `tool_resolver.is_available()` exclusively as the availability oracle.
When the tool is unavailable, the handler returns the canonical envelope produced by
`tool_unavailable_response()` — HTTP status `200`, `return_code` `127`.

`tool_unavailable_response()` is introduced in PR-1 (this change set) and is placed
immediately after the `tool_resolver` singleton. It returns a `(body_dict, status_code)`
tuple with exactly seven keys: `success`, `error`, `stdout`, `stderr`, `return_code`,
`partial_results`, `timestamp`. Flask auto-serialises a dict returned from a route handler
into a JSON response, so the tuple is equivalent to an explicit `jsonify()` at the HTTP
boundary while remaining a plain, context-free dict that callers and tests can inspect
without an active Flask application context.

## Envelope Taxonomy

A single numeric `return_code` field disambiguates the three failure classes:

| `return_code` | Meaning                          | Source                                            |
|---------------|----------------------------------|---------------------------------------------------|
| `127`         | Tool binary missing              | This gate (`tool_unavailable_response()`)         |
| `1`           | Permission denied                | Existing root pre-flight (masscan, arp-scan, responder) |
| `-1`          | Executor internal exception      | `EnhancedCommandExecutor.execute()` exception path |

`127` is the POSIX "command not found" status, which makes the "tool missing" verdict
self-describing and consistent with what a shell would have reported anyway — only now it
is emitted deterministically before the shell is ever invoked.

## Why Inline-Body, Not a Decorator

- **Consistency with the existing pattern.** Privileged handlers already perform an
  inline `os.geteuid()` check in the handler body. An inline availability gate matches
  that established convention rather than introducing a second, divergent mechanism.
- **The tool name must be supplied explicitly at each call site regardless.** A decorator
  would still require the tool key as an argument, so it would not remove the per-handler
  annotation burden; it would only relocate it.
- **Pure-Python routes have no binary to gate.** Routes such as `/api/tools/jwt_analyzer`,
  `/api/tools/api_fuzzer`, `/api/tools/graphql_scanner`, and `/api/tools/api_schema_analyzer`
  execute in-process and must be excluded. A decorator applied uniformly would either gate
  them incorrectly or require URL-table introspection to tell binary routes from
  pure-Python routes; the inline approach sidesteps that entirely.

## Accepted Inconsistency

The existing root pre-flight checks return HTTP `403` with `return_code` `1`, whereas the
unavailable-tool envelope returns HTTP `200` with `return_code` `127`. This inconsistency
is accepted and deliberate: the two conditions are semantically different — *permission
denied* (the binary exists, the caller lacks privilege) versus *binary absent* (the tool
is not installed at all). HTTP `200` is required for the unavailable case because
`HexStrikeClient.safe_post()` calls `raise_for_status()`; a non-2xx status would raise on
the client side and mask the structured envelope payload. The root pre-flight envelopes
are **not** changed by this work (constraint C2).

## Assumption A1

The `_UNAVAILABLE_` verdict cached by `ToolResolver` for the process lifetime is acceptable.
A tool installed *after* the server process started will not be picked up until restart.
Mid-run tool installation is out of scope.

## Known Deferred Concern

Approximately 372 unquoted f-string interpolations exist in the command builders across
`hexstrike_server.py` (pre-existing). Systematic remediation with `shlex.quote()` is
tracked separately as **ADR-004**. The `ports` field added to the `/api/tools/httpx`
handler in PR-1 is an explicit exception to the deferral: it is `shlex.quote()`-wrapped
at the point of introduction so this change set does not add to the unquoted-interpolation
backlog.

## Consequences

- Every binary-invoking route handler currently in `hexstrike_server.py` must include the
  availability gate (rolled out in PR-3, enumerated in `docs/binary-routes.md` by PR-2).
- Every **future** binary-invoking route handler added to `hexstrike_server.py` must
  include the same gate pattern. This is enforced by code review against this ADR.
- Callers receive a deterministic, machine-distinguishable signal (`return_code` `127`)
  for the "tool not installed" case instead of relying on shell error text.
- Pure-Python routes are explicitly out of scope and are not gated.
