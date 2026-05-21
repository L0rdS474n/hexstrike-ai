#!/bin/sh
#
# setup-dev.sh — one-time developer setup for this repository.
#
# Activates the repo-tracked git hooks (.githooks/) so the pre-push guard
# against direct pushes to 'master' is enforced locally.
#
# Run once after cloning:
#     ./scripts/setup-dev.sh

set -e

repo_root="$(git rev-parse --show-toplevel)"
cd "$repo_root"

git config core.hooksPath .githooks
chmod +x .githooks/* 2>/dev/null || true

echo "OK  core.hooksPath set to .githooks"
echo "OK  pre-push guard against direct pushes to 'master' is active"
