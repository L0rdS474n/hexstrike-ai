# Binary-Invoking Route Handlers — Enumeration for PR-3 Gating

This document enumerates every route handler in `hexstrike_server.py` that invokes an
external binary via `execute_command()` or `execute_command_with_recovery()`.
Each row specifies the `ToolResolver` key to pass to `tool_resolver.is_available()`.

This enumeration is the authoritative input for PR-3 (tool-availability gating). It is a
documentation deliverable only — **zero behavior change** is introduced by the commit that
adds this file.

## Method

Every `@app.route("/api/tools/...")` handler body was parsed; a handler is classified as
*binary-invoking* if its body contains a call to `execute_command(` or
`execute_command_with_recovery(`. Tool names and `ToolResolver` keys were verified by
reading each handler's command-builder string. Line numbers are for the `@app.route(...)`
decorator and are valid on the `chore/binary-route-audit` branch (which is based on
`fix/mcp-contract-correctness`).

`ToolResolver` keys: when the resolved tool corresponds to a key present in
`ToolResolver._CANDIDATES` (`hexstrike_server.py` line 3507), that key is used and marked
`(_CANDIDATES)`. Three routes match a `_CANDIDATES` key: `gdb-peda`, `libc-database`,
`volatility3`. For all other handlers the tool is a standard PATH binary, so the
`ToolResolver` key is the binary name and `is_available()` resolves it via the generic
`shutil.which` PATH fallback.

## Handlers

| Route | Function | Line | Tool | ToolResolver key | Notes |
|-------|----------|------|------|-----------------|-------|
| `/api/tools/nmap` | `nmap` | 10618 | `nmap` | `nmap` | uses execute_command_with_recovery — gate required in PR-3 |
| `/api/tools/gobuster` | `gobuster` | 10668 | `gobuster` | `gobuster` | uses execute_command_with_recovery — gate required in PR-3 |
| `/api/tools/nuclei` | `nuclei` | 10720 | `nuclei` | `nuclei` | uses execute_command_with_recovery — gate required in PR-3 |
| `/api/tools/prowler` | `prowler` | 10780 | `prowler` | `prowler` | — |
| `/api/tools/trivy` | `trivy` | 10824 | `trivy` | `trivy` | — |
| `/api/tools/scout-suite` | `scout_suite` | 10872 | `scout` | `scout` | — |
| `/api/tools/cloudmapper` | `cloudmapper` | 10912 | `cloudmapper` | `cloudmapper` | — |
| `/api/tools/pacu` | `pacu` | 10945 | `pacu` | `pacu` | — |
| `/api/tools/kube-hunter` | `kube_hunter` | 10997 | `kube-hunter` | `kube-hunter` | — |
| `/api/tools/kube-bench` | `kube_bench` | 11041 | `kube-bench` | `kube-bench` | — |
| `/api/tools/docker-bench-security` | `docker_bench_security` | 11077 | `docker-bench-security` | `docker-bench-security` | — |
| `/api/tools/clair` | `clair` | 11110 | `clairctl` | `clairctl` | — |
| `/api/tools/falco` | `falco` | 11144 | `falco` | `falco` | — |
| `/api/tools/checkov` | `checkov` | 11177 | `checkov` | `checkov` | — |
| `/api/tools/terrascan` | `terrascan` | 11214 | `terrascan` | `terrascan` | — |
| `/api/tools/dirb` | `dirb` | 11248 | `dirb` | `dirb` | — |
| `/api/tools/nikto` | `nikto` | 11278 | `nikto` | `nikto` | — |
| `/api/tools/sqlmap` | `sqlmap` | 11316 | `sqlmap` | `sqlmap` | — |
| `/api/tools/metasploit` | `metasploit` | 11349 | `msfconsole` | `msfconsole` | — |
| `/api/tools/hydra` | `hydra` | 11393 | `hydra` | `hydra` | — |
| `/api/tools/john` | `john` | 11445 | `john` | `john` | — |
| `/api/tools/wpscan` | `wpscan` | 11484 | `wpscan` | `wpscan` | — |
| `/api/tools/enum4linux` | `enum4linux` | 11513 | `enum4linux` | `enum4linux` | — |
| `/api/tools/ffuf` | `ffuf` | 11539 | `ffuf` | `ffuf` | — |
| `/api/tools/netexec` | `netexec` | 11582 | `nxc` | `nxc` | — |
| `/api/tools/amass` | `amass` | 11628 | `amass` | `amass` | — |
| `/api/tools/hashcat` | `hashcat` | 11663 | `hashcat` | `hashcat` | — |
| `/api/tools/subfinder` | `subfinder` | 11707 | `subfinder` | `subfinder` | — |
| `/api/tools/smbmap` | `smbmap` | 11744 | `smbmap` | `smbmap` | — |
| `/api/tools/rustscan` | `rustscan` | 11789 | `rustscan` | `rustscan` | — |
| `/api/tools/masscan` | `masscan` | 11825 | `masscan` | `masscan` | root-required (superset with existing os.geteuid() check) |
| `/api/tools/nmap-advanced` | `nmap_advanced` | 11879 | `nmap` | `nmap` | — |
| `/api/tools/autorecon` | `autorecon` | 11934 | `autorecon` | `autorecon` | — |
| `/api/tools/enum4linux-ng` | `enum4linux_ng` | 11970 | `enum4linux-ng` | `enum4linux-ng` | — |
| `/api/tools/rpcclient` | `rpcclient` | 12025 | `rpcclient` | `rpcclient` | — |
| `/api/tools/nbtscan` | `nbtscan` | 12069 | `nbtscan` | `nbtscan` | — |
| `/api/tools/arp-scan` | `arp_scan` | 12101 | `arp-scan` | `arp-scan` | root-required (superset with existing os.geteuid() check) |
| `/api/tools/responder` | `responder` | 12147 | `responder` | `responder` | root-required (superset with existing os.geteuid() check) |
| `/api/tools/volatility` | `volatility` | 12198 | `volatility` | `volatility` | — |
| `/api/tools/msfvenom` | `msfvenom` | 12240 | `msfvenom` | `msfvenom` | — |
| `/api/tools/gdb` | `gdb` | 12289 | `gdb` | `gdb` | — |
| `/api/tools/radare2` | `radare2` | 12338 | `r2` | `r2` | — |
| `/api/tools/binwalk` | `binwalk` | 12381 | `binwalk` | `binwalk` | — |
| `/api/tools/ropgadget` | `ropgadget` | 12416 | `ROPgadget` | `ROPgadget` | — |
| `/api/tools/checksec` | `checksec` | 12449 | `checksec` | `checksec` | — |
| `/api/tools/xxd` | `xxd` | 12474 | `xxd` | `xxd` | — |
| `/api/tools/strings` | `strings` | 12510 | `strings` | `strings` | — |
| `/api/tools/objdump` | `objdump` | 12542 | `objdump` | `objdump` | — |
| `/api/tools/ghidra` | `ghidra` | 12583 | `analyzeHeadless` | `analyzeHeadless` | — |
| `/api/tools/pwntools` | `pwntools` | 12623 | `python3` | `python3` | runs a generated Python script that imports the pwntools library; gate verifies `python3` only |
| `/api/tools/one-gadget` | `one_gadget` | 12698 | `one_gadget` | `one_gadget` | — |
| `/api/tools/libc-database` | `libc_database` | 12724 | `libc-database` | `libc-database` (_CANDIDATES) | — |
| `/api/tools/gdb-peda` | `gdb_peda` | 12765 | `gdb` | `gdb-peda` (_CANDIDATES) | resolver key `gdb-peda` covers gdb + the PEDA source path |
| `/api/tools/angr` | `angr` | 12827 | `python3` | `python3` | runs a generated Python script that imports the angr library; gate verifies `python3` only |
| `/api/tools/ropper` | `ropper` | 12918 | `ropper` | `ropper` | — |
| `/api/tools/pwninit` | `pwninit` | 12965 | `pwninit` | `pwninit` | — |
| `/api/tools/feroxbuster` | `feroxbuster` | 13006 | `feroxbuster` | `feroxbuster` | — |
| `/api/tools/dotdotpwn` | `dotdotpwn` | 13037 | `dotdotpwn` | `dotdotpwn` | — |
| `/api/tools/xsser` | `xsser` | 13069 | `xsser` | `xsser` | — |
| `/api/tools/wfuzz` | `wfuzz` | 13102 | `wfuzz` | `wfuzz` | — |
| `/api/tools/dirsearch` | `dirsearch` | 13136 | `dirsearch` | `dirsearch` | — |
| `/api/tools/katana` | `katana` | 13168 | `katana` | `katana` | — |
| `/api/tools/gau` | `gau` | 13206 | `gau` | `gau` | — |
| `/api/tools/waybackurls` | `waybackurls` | 13243 | `waybackurls` | `waybackurls` | — |
| `/api/tools/arjun` | `arjun` | 13276 | `arjun` | `arjun` | — |
| `/api/tools/paramspider` | `paramspider` | 13315 | `paramspider` | `paramspider` | — |
| `/api/tools/x8` | `x8` | 13349 | `x8` | `x8` | — |
| `/api/tools/jaeles` | `jaeles` | 13384 | `jaeles` | `jaeles` | — |
| `/api/tools/dalfox` | `dalfox` | 13419 | `dalfox` | `dalfox` | — |
| `/api/tools/httpx` | `httpx` | 13464 | `httpx` | `httpx` | — |
| `/api/tools/anew` | `anew` | 13521 | `anew` | `anew` | — |
| `/api/tools/qsreplace` | `qsreplace` | 13550 | `qsreplace` | `qsreplace` | — |
| `/api/tools/uro` | `uro` | 13576 | `uro` | `uro` | — |
| `/api/tools/zap` | `zap` | 14654 | `zaproxy` | `zaproxy` | — |
| `/api/tools/wafw00f` | `wafw00f` | 14704 | `wafw00f` | `wafw00f` | — |
| `/api/tools/fierce` | `fierce` | 14733 | `fierce` | `fierce` | — |
| `/api/tools/dnsenum` | `dnsenum` | 14766 | `dnsenum` | `dnsenum` | — |
| `/api/tools/api_fuzzer` | `api_fuzzer` | 15177 | `curl`, `ffuf` | `curl` (and `ffuf` on the discovery path) | SPEC DISCREPANCY — see section below; handler calls `execute_command()` at lines 15201 and 15219 |
| `/api/tools/graphql_scanner` | `graphql_scanner` | 15234 | `curl` | `curl` | SPEC DISCREPANCY — see section below; handler calls `execute_command()` at lines 15279, 15293, 15307 |
| `/api/tools/jwt_analyzer` | `jwt_analyzer` | 15341 | `curl` | `curl` | SPEC DISCREPANCY — see section below; handler calls `execute_command()` at line 15437 (only on the `target_url` path) |
| `/api/tools/api_schema_analyzer` | `api_schema_analyzer` | 15459 | `curl` | `curl` | SPEC DISCREPANCY — see section below; handler calls `execute_command()` at line 15477 |
| `/api/tools/volatility3` | `volatility3` | 15571 | `vol.py` | `volatility3` (_CANDIDATES) | resolver key `volatility3` covers `vol3` / `vol` / `vol.py` candidates |
| `/api/tools/foremost` | `foremost` | 15611 | `foremost` | `foremost` | — |
| `/api/tools/steghide` | `steghide` | 15651 | `steghide` | `steghide` | — |
| `/api/tools/exiftool` | `exiftool` | 15700 | `exiftool` | `exiftool` | — |
| `/api/tools/hashpump` | `hashpump` | 15739 | `hashpump` | `hashpump` | — |
| `/api/tools/hakrawler` | `hakrawler` | 15775 | `hakrawler` | `hakrawler` | — |

## Handlers Using `execute_command_with_recovery()`

Three handlers invoke their binary via `execute_command_with_recovery()` rather than the
plain `execute_command()`:

| Route | Function | Line | Tool |
|-------|----------|------|------|
| `/api/tools/nmap` | `nmap` | 10618 | `nmap` |
| `/api/tools/gobuster` | `gobuster` | 10668 | `gobuster` |
| `/api/tools/nuclei` | `nuclei` | 10720 | `nuclei` |

These three still require the PR-3 availability gate. The gate must be placed in the
handler body before the `execute_command_with_recovery()` call so the recovery machinery
is not engaged for a binary that is simply not installed.

## Root-Required Handlers (Existing `os.geteuid()` Pre-flight)

Three handlers already perform an `os.geteuid() != 0` root pre-flight check in their
handler body and return `return_code: 1` (permission denied) when not run as root:

| Route | Function | Line | `os.geteuid()` check line |
|-------|----------|------|---------------------------|
| `/api/tools/masscan` | `masscan` | 11825 | 11843 |
| `/api/tools/arp-scan` | `arp_scan` | 12101 | 12117 |
| `/api/tools/responder` | `responder` | 12147 | 12164 |

These are a **root-required superset**: the PR-3 availability gate (`return_code: 127`,
binary absent) is *additional to* and independent of the existing root pre-flight
(`return_code: 1`, permission denied). Per ADR-001 constraint C2, the existing root
pre-flight envelopes are **not** changed by PR-3. A request for one of these tools may
therefore receive `127` (tool not installed) or `1` (installed but lacking root); the two
verdicts are distinct and both are correct.

## Excluded — Pure-Python Routes (No Binary Invocation)

The following `/api/tools/...` routes contain **no** call to `execute_command()`,
`execute_command_with_recovery()`, the `subprocess` module, `Popen`, or a shell-spawn
call. They run entirely in-process and are **excluded** from PR-3 gating
(`pure-Python excluded`):

| Route | Function | Line |
|-------|----------|------|
| `/api/tools/http-framework` | `http_framework_endpoint` | 14375 |
| `/api/tools/browser-agent` | `browser_agent_endpoint` | 14471 |
| `/api/tools/burpsuite-alternative` | `burpsuite_alternative` | 14560 |

These three are the only genuinely pure-Python `/api/tools/...` routes in
`hexstrike_server.py`.

## Spec Discrepancy — `api_fuzzer`, `graphql_scanner`, `jwt_analyzer`, `api_schema_analyzer`

The PR-2 task specification instructs that the following four routes be treated as
pure-Python and **excluded** from this enumeration:

- `/api/tools/jwt_analyzer`
- `/api/tools/api_fuzzer`
- `/api/tools/graphql_scanner`
- `/api/tools/api_schema_analyzer`

Direct inspection of `hexstrike_server.py` contradicts that classification. **All four
handlers invoke `execute_command()` with an external binary:**

| Route | `execute_command()` call site(s) | Binary invoked |
|-------|----------------------------------|----------------|
| `/api/tools/api_fuzzer` | line 15201, line 15219 | `curl` (endpoint testing), `ffuf` (endpoint discovery) |
| `/api/tools/graphql_scanner` | line 15279, line 15293, line 15307 | `curl` |
| `/api/tools/jwt_analyzer` | line 15437 | `curl` (only on the `target_url` code path) |
| `/api/tools/api_schema_analyzer` | line 15477 | `curl` |

Because these four routes do invoke external binaries, they have been **included** in the
Handlers table above and flagged with "SPEC DISCREPANCY". Encoding them as pure-Python
exclusions would produce a gating document that is factually wrong and would cause PR-3 to
skip the availability gate for routes that actually shell out to `curl` and `ffuf`.

`jwt_analyzer` is a partial case: its JWT decode/analysis logic is pure-Python, and the
`curl` call only executes when the optional `target_url` parameter is supplied. The gate
in PR-3 should be placed on the `target_url` code path so the pure-Python analysis still
works when `target_url` is omitted.

Resolution is deferred to the dispatcher / Planner. The factual finding is recorded here
so PR-3 has accurate input regardless of how the spec text is reconciled.

## Total

**87** binary-invoking route handlers in `hexstrike_server.py` (out of 90 `/api/tools/...`
routes total; the remaining 3 — `http-framework`, `browser-agent`, `burpsuite-alternative`
— are pure-Python and excluded).

- 3 of the 87 use `execute_command_with_recovery()` (nmap, gobuster, nuclei).
- 3 of the 87 have an existing `os.geteuid()` root pre-flight (masscan, arp-scan,
  responder).
- 3 of the 87 resolve via a `ToolResolver._CANDIDATES` key (libc-database, gdb-peda,
  volatility3); the other 84 resolve via the generic PATH fallback on the binary name.
- 4 of the 87 (api_fuzzer, graphql_scanner, jwt_analyzer, api_schema_analyzer) are listed
  as pure-Python by the PR-2 spec but in fact invoke `curl`/`ffuf` — see the Spec
  Discrepancy section.
