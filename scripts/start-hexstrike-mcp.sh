#!/bin/sh
#
# start-hexstrike-mcp.sh — start HexStrike AI MCP (repo installation).
#
# Contract: mirrors pwnb0x-suite's start-hexstrike-mcp.sh exactly for
# PATH normalisation, pgrep-gated backend autostart, log/PID handling,
# and API URL — but points at repo files and uses the hexstrike conda env.

set -e

# ── Repo root (scripts/ lives one level below) ───────────────────────────────
REPO_ROOT="$(dirname "$(realpath "$0")")/.."
HEXSTRIKE_MCP="$REPO_ROOT/hexstrike_mcp.py"
HEXSTRIKE_SERVER="$REPO_ROOT/hexstrike_server.py"
API_URL="http://127.0.0.1:8888"

[ -f "$HEXSTRIKE_MCP" ]    || { echo "x start-hexstrike-mcp.sh: $HEXSTRIKE_MCP not found" >&2; exit 1; }
[ -f "$HEXSTRIKE_SERVER" ] || { echo "x start-hexstrike-mcp.sh: $HEXSTRIKE_SERVER not found" >&2; exit 1; }

# ── Normalise PATH (identical to pwnb0x-suite contract) ──────────────────────
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$HOME/go/bin:$HOME/.local/share/gem/ruby/3.3.0/bin:/usr/local/sbin:/usr/sbin:/sbin:/usr/local/bin:/usr/bin:/bin:$PATH"

# ── Locate conda base and hexstrike env Python ───────────────────────────────
if command -v conda >/dev/null 2>&1; then
    CONDA_BASE="$(conda info --base 2>/dev/null)"
else
    for _d in "$HOME/miniforge3" "$HOME/miniconda3" "$HOME/anaconda3" "$HOME/mambaforge" "/opt/conda"; do
        if [ -d "$_d/envs/hexstrike" ]; then
            CONDA_BASE="$_d"
            break
        fi
    done
fi

if [ -z "$CONDA_BASE" ]; then
    echo "x start-hexstrike-mcp.sh: conda not found." >&2
    echo "  Install conda/miniforge3 then run:" >&2
    echo "  conda env create -f $REPO_ROOT/environment.yml" >&2
    exit 1
fi

PYTHON="$CONDA_BASE/envs/hexstrike/bin/python3"
if [ ! -x "$PYTHON" ]; then
    echo "x start-hexstrike-mcp.sh: hexstrike conda env missing." >&2
    echo "  Create it with:  conda env create -f $REPO_ROOT/environment.yml" >&2
    exit 1
fi

# ── Start backend if not already running ─────────────────────────────────────
if ! pgrep -f "python3 .*hexstrike_server\.py" >/dev/null 2>&1; then
    mkdir -p "${HOME}/.pwnb0x"
    touch "${HOME}/.pwnb0x/hexstrike-api.log"
    chmod 600 "${HOME}/.pwnb0x/hexstrike-api.log"
    nohup "$PYTHON" "$HEXSTRIKE_SERVER" >> "${HOME}/.pwnb0x/hexstrike-api.log" 2>&1 &
    echo $! > "${HOME}/.pwnb0x/hexstrike-server.pid"
    chmod 600 "${HOME}/.pwnb0x/hexstrike-server.pid"
    disown
    sleep 2
fi

# ── Launch MCP client (replaces this process) ────────────────────────────────
exec "$PYTHON" "$HEXSTRIKE_MCP" --server "$API_URL"
